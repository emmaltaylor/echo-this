"""DemoProvider: a small in-memory catalog so the app runs end to end WITHOUT any real music API.

It exists for local development and for building the front end until the real provider
(Person A) is ready. Swap it out in backend/main.py. All songs and artists are fictional.
Demo links look like: https://demo.echothis.test/track/neon-skyline
"""

from __future__ import annotations

from backend.exceptions import UnsupportedServiceException, SongNotFoundException
from backend.models import Song
from backend.providers.base import MusicDataProvider

PREFIX = "https://demo.echothis.test/track/"


def _song(slug, title, artist, bpm=None, producers=()):
    return Song(slug, title, artist, bpm=bpm, producers=producers, external_url=PREFIX + slug)


DEMO_SONGS = [
    _song("neon-skyline", "Neon Skyline", "Lumen", 124, ("Mika Voss",)),
    _song("afterglow", "Afterglow", "Lumen", 122, ("Mika Voss",)),
    _song("paper-planes", "Paper Planes at Night", "Harbor & Pine", 90, ("Mika Voss",)),
    _song("static-bloom", "Static Bloom", "Kite Season", 128),
    _song("glass-harbor", "Glass Harbor", "Kite Season", 126, ("Jo Okafor",)),
    _song("slow-tide", "Slow Tide", "Harbor & Pine", 70, ("Jo Okafor",)),
    _song("copper-hills", "Copper Hills", "Marlow", 100, ("Jo Okafor", "Mika Voss")),
    _song("city-of-glass", "City of Glass", "Marlow", 85, ("Ren Takeda",)),
    _song("midnight-radio", "Midnight Radio", "Lumen", 118, ("Ren Takeda",)),
    _song("ember", "Ember", "Quiet Orchard", None, ()),
    _song("long-way-home", "Long Way Home", "Quiet Orchard", 60, ("Ren Takeda",)),
    _song("sunday-static", "Sunday Static", "Kite Season", 124, ()),
]

DEMO_PLAYLISTS = [
    ["neon-skyline", "glass-harbor", "slow-tide", "afterglow"],
    ["copper-hills", "city-of-glass", "midnight-radio", "slow-tide"],
    ["ember", "long-way-home", "slow-tide"],
]


class DemoProvider(MusicDataProvider):
    def __init__(self):
        self.songs = {s.id: s for s in DEMO_SONGS}
        self.playlists = [set(p) for p in DEMO_PLAYLISTS]

    def supports(self, url: str) -> bool:
        return url.startswith(PREFIX)

    def resolve_song(self, url: str) -> Song:
        if not self.supports(url):
            raise UnsupportedServiceException(f"unsupported url: {url}")
        song = self.songs.get(url[len(PREFIX):].strip("/"))
        if song is None:
            raise SongNotFoundException(f"no demo song for {url}")
        return song

    def find_candidates(self, source: Song) -> list[Song]:
        return [s for s in self.songs.values() if s.id != source.id]

    def get_playlist_peers(self, song: Song) -> set[str]:
        peers: set[str] = set()
        for playlist in self.playlists:
            if song.id in playlist:
                peers |= playlist - {song.id}
        return peers
