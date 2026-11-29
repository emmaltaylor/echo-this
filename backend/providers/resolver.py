"""Convert verified Deezer metadata into the backend's Song model."""

import re
from urllib.parse import urlsplit

from backend.exceptions import ExternalServiceException, UnsupportedServiceException
from backend.models import Song
from backend.providers.deezer import DeezerClient
from backend.providers.musicbrainz import MusicBrainzClient
from backend.url_validator import UrlValidator


class DeezerSongResolver:
    def __init__(self, deezer: DeezerClient, musicbrainz: MusicBrainzClient):
        self.deezer = deezer
        self.musicbrainz = musicbrainz
        self.validator = UrlValidator()

    def supports(self, url: str) -> bool:
        from backend.exceptions import InvalidUrlException

        try:
            self.validator.validate(url)
            return urlsplit(url.strip()).hostname in {
                "deezer.com", "www.deezer.com"
            }
        except InvalidUrlException:
            return False

    def resolve(self, url: str) -> Song:
        """Identify a Deezer track URL. Other services need separate resolvers."""
        self.validator.validate(url)
        parts = urlsplit(url.strip())

        if parts.hostname not in {"deezer.com", "www.deezer.com"}:
            raise UnsupportedServiceException()

        track_id = parts.path.rstrip("/").split("/")[-1]
        return self.to_song(self.deezer.get_track(track_id))

    def to_song(self, track: dict) -> Song:
        """Convert a track-detail response already checked by DeezerClient."""
        raw_isrc = track.get("isrc")
        isrc = (
            raw_isrc.strip().upper().replace("-", "")
            if isinstance(raw_isrc, str)
            else ""
        )
        if not re.fullmatch(r"[A-Z]{2}[A-Z0-9]{3}[0-9]{7}", isrc):
            isrc = ""

        producers = ()
        if isrc:
            try:
                producers = self.musicbrainz.get_producers(isrc)
            except ExternalServiceException:
                producers = ()

        return Song(
            id=f"isrc:{isrc}" if isrc else f"deezer:{track['id']}",
            title=track["title"],
            artist=track["artist"]["name"],
            bpm=track.get("bpm"),
            producers=producers,
            external_url=track["link"],
        )
