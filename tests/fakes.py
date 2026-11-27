"""A fake MusicDataProvider for tests: no network, no API keys, fully predictable."""

from __future__ import annotations

from backend.exceptions import ExternalServiceException, UnsupportedServiceException, SongNotFoundException
from backend.models import Song
from backend.providers import MusicDataProvider


class FakeProvider(MusicDataProvider):
    def __init__(self, songs: list[Song], playlists: list[list[str]] | None = None,
                 urls: dict[str, str] | None = None, fail: bool = False,
                 fail_on: set[str] | None = None):
        self.songs = {s.id: s for s in songs}
        self.playlists = [set(p) for p in (playlists or [])]
        self.urls = dict(urls or {})
        self.fail = fail  # True = every call fails (simulated outage, FR-22)
        self.fail_on = set(fail_on or ())  # or fail only these methods, e.g. {"get_playlist_peers"}

    def _check(self, method: str = ""):
        if self.fail or method in self.fail_on:
            raise ExternalServiceException("fake outage")

    def supports(self, url: str) -> bool:
        return url in self.urls

    def resolve_song(self, url: str) -> Song:
        self._check("resolve_song")
        if url not in self.urls:
            raise UnsupportedServiceException(f"unsupported url: {url}")
        song = self.songs.get(self.urls[url])
        if song is None:
            raise SongNotFoundException(f"no song for {url}")
        return song

    def find_candidates(self, source: Song) -> list[Song]:
        self._check("find_candidates")
        return [s for s in self.songs.values() if s.id != source.id]

    def get_playlist_peers(self, song: Song) -> set[str]:
        self._check("get_playlist_peers")
        peers: set[str] = set()
        for playlist in self.playlists:
            if song.id in playlist:
                peers |= playlist - {song.id}
        return peers
