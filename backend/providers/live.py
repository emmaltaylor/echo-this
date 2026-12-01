"""Live provider: Deezer links, Last.fm candidates, MusicBrainz credits."""

from urllib.parse import urlsplit

from backend.exceptions import (
    ExternalServiceException,
    InvalidUrlException,
    SongNotFoundException,
)
from backend.providers.playlists import _identity
from backend.models import Song
from backend.providers.base import MusicDataProvider
from backend.url_validator import UrlValidator


def _normal(value: str) -> str:
    return " ".join(value.split()).casefold() if isinstance(value, str) else ""


class LiveMusicProvider(MusicDataProvider):
    def __init__(self, resolver, deezer, lastfm, max_candidates=20, playlists=None):
        if (
            isinstance(max_candidates, bool)
            or not isinstance(max_candidates, int)
            or not 1 <= max_candidates <= 80
        ):
            raise ValueError("max_candidates must be between 1 and 80")

        self.resolver = resolver
        self.deezer = deezer
        self.lastfm = lastfm
        self.playlists = playlists
        self.max_candidates = max_candidates
        self.validator = UrlValidator()

    def supports(self, url: str) -> bool:
        try:
            self.validator.validate(url)
            return bool(self.resolver.supports(url))
        except InvalidUrlException:
            return False

    def resolve_song(self, url: str) -> Song:
        return self.resolver.resolve(url)

    def find_candidates(self, source: Song) -> list[Song]:
        discovery_failed = False
        try:
            related = self.lastfm.get_similar(
                source.title, source.artist, self.max_candidates
            )
        except ExternalServiceException:
            related = []
            discovery_failed = True
        songs = []
        seen = {source.id}
        failures = int(discovery_failed)

        for candidate in related[:self.max_candidates]:
            title = candidate["name"]
            artist = candidate["artist"]["name"]

            try:
                matches = self.deezer.search_tracks(title, artist, limit=5)
                match = next((
                    track for track in matches
                    if _normal(track.get("title", "")) == _normal(title)
                    and isinstance(track.get("artist"), dict)
                    and _normal(track["artist"].get("name", "")) == _normal(artist)
                ), None)

                if match is None or not match.get("id"):
                    continue

                track = self.deezer.get_track(match["id"])
                if (
                    _normal(track["title"]) != _normal(title)
                    or _normal(track["artist"]["name"]) != _normal(artist)
                ):
                    continue

                song = self.resolver.to_song(track)
            except (ExternalServiceException, SongNotFoundException):
                failures += 1
                continue

            if song.id not in seen:
                seen.add(song.id)
                songs.append(song)

        if self.playlists is not None:
            try:
                tracks = self.playlists.get_tracks(source)
            except (ExternalServiceException, SongNotFoundException):
                tracks = []

            # Prefer other artists when the playlist contribution is limited.
            tracks = sorted(
                tracks,
                key=lambda track: (
                    _normal(track["artist"]["name"]) == _normal(source.artist)
                ),
            )
            for track in tracks[:self.max_candidates]:
                if _identity(track) in seen:
                    continue
                try:
                    song = self.resolver.to_song(track)
                except (ExternalServiceException, SongNotFoundException):
                    continue
                if song.id not in seen:
                    seen.add(song.id)
                    songs.append(song)

        if failures and not songs:
            raise ExternalServiceException(
                "Candidate metadata could not be retrieved"
            )
        return songs

    def get_playlist_peers(self, song: Song) -> set[str]:
        """Return verified identities from the configured playlist lookup."""
        return (
            self.playlists.get_peers(song)
            if self.playlists is not None
            else set()
        )
