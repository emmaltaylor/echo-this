"""Resolve Spotify links through a verified cross-catalog ISRC match."""

from backend.providers.youtube_song import resolve_youtube_song

from dataclasses import replace
import re
from urllib.parse import urlsplit

from backend.exceptions import (
    ExternalServiceException,
    InvalidUrlException,
    SongNotFoundException,
    UnsupportedServiceException,
)
from backend.url_validator import UrlValidator
from backend.providers.metadata_matcher import MetadataCatalogMatcher, MetadataMatchedSong


def _isrc(value):
    value = (
        value.strip().upper().replace("-", "")
        if isinstance(value, str) else ""
    )
    return (
        value
        if re.fullmatch(r"[A-Z]{2}[A-Z0-9]{3}[0-9]{7}", value)
        else None
    )


class CrossServiceSongResolver:
    def __init__(self, deezer_resolver, deezer, spotify=None, apple=None, youtube=None):
        self.deezer_resolver = deezer_resolver
        self.deezer = deezer
        self.spotify = spotify
        self.apple = apple
        self.youtube = youtube
        self.validator = UrlValidator()

    def supports(self, url):
        try:
            self.validator.validate(url)
            host = urlsplit(url.strip()).hostname
            return host in {"deezer.com", "www.deezer.com"} or (
                host == "open.spotify.com" and self.spotify is not None
            ) or (
                host == "music.apple.com" and self.apple is not None
            ) or (
                host in {"youtube.com", "www.youtube.com", "music.youtube.com", "youtu.be"}
                and self.youtube is not None
            )
        except InvalidUrlException:
            return False

    def resolve(self, url):
        self.validator.validate(url)
        host = urlsplit(url.strip()).hostname

        if host in {"deezer.com", "www.deezer.com"}:
            return self.deezer_resolver.resolve(url)

        if host == "music.apple.com" and self.apple is not None:
            return self._resolve_metadata(
                self.apple.get_metadata(url), require_duration=True
            )
        if (
            host in {"youtube.com", "www.youtube.com", "music.youtube.com", "youtu.be"}
            and self.youtube is not None
        ):
            return resolve_youtube_song(self, self.youtube.get_metadata(url))
        if host != "open.spotify.com" or self.spotify is None:
            raise UnsupportedServiceException()

        metadata = self.spotify.get_metadata(url)
        expected = _isrc(metadata.get("isrc"))
        if expected is None:
            raise SongNotFoundException(
                user_message=(
                    "We could not verify this Spotify recording's "
                    "identifier. Please try another song link."
                )
            )

        candidates = self.deezer.search_tracks(
            metadata["title"], metadata["artist"], limit=10
        )
        selected = None
        seen = set()
        failed = False

        for candidate in candidates[:10]:
            identifier = str(candidate.get("id", ""))
            if (
                identifier in seen
                or not identifier.isascii()
                or not identifier.isdigit()
                or int(identifier) < 1
            ):
                continue
            seen.add(identifier)

            try:
                track = self.deezer.get_track(identifier)
            except SongNotFoundException:
                continue
            except ExternalServiceException:
                failed = True
                continue

            if _isrc(track.get("isrc")) != expected:
                continue

            if selected is None:
                selected = track
            if track.get("bpm") is not None:
                selected = track
                break

        if selected is None:
            if failed:
                raise ExternalServiceException(
                    "Cross-catalog metadata could not be retrieved"
                )
            raise SongNotFoundException(
                user_message=(
                    "We identified the Spotify song but could not "
                    "verify its recording in our music catalog."
                )
            )

        song = self.deezer_resolver.to_song(selected)
        return replace(
            song,
            title=metadata["title"],
            artist=metadata["artist"],
            external_url=metadata["source_url"],
        )

    def to_song(self, track):
        """Enrich Deezer candidate metadata using the shared resolver."""
        return self.deezer_resolver.to_song(track)

    def _resolve_metadata(self, metadata, *, require_duration=False):
        track = MetadataCatalogMatcher(self.deezer).match(
            metadata, require_duration=require_duration
        )
        song = self.to_song(track)
        return MetadataMatchedSong(
            id=song.id,
            title=metadata["title"],
            artist=song.artist,
            bpm=song.bpm,
            producers=song.producers,
            external_url=metadata["source_url"],
        )
