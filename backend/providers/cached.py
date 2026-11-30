"""Bounded, expiring cache around a MusicDataProvider."""

from collections import OrderedDict
from copy import deepcopy
import math
import threading
import time

from backend.providers.base import MusicDataProvider


class CachedMusicProvider(MusicDataProvider):
    def __init__(
        self, provider, *, ttl=900, max_entries=256, clock=time.monotonic
    ):
        if (
            isinstance(ttl, bool)
            or not isinstance(ttl, (int, float))
            or not math.isfinite(ttl)
            or ttl <= 0
        ):
            raise ValueError("ttl must be a positive finite number")

        if (
            isinstance(max_entries, bool)
            or not isinstance(max_entries, int)
            or max_entries < 1
        ):
            raise ValueError("max_entries must be a positive integer")

        self.provider = provider
        self.ttl = ttl
        self.max_entries = max_entries
        self.clock = clock
        self._entries = OrderedDict()
        self._lock = threading.Lock()

    def _get(self, key, load):
        with self._lock:
            cached = self._entries.get(key)
            if cached is not None:
                expires, value = cached
                if self.clock() < expires:
                    self._entries.move_to_end(key)
                    return deepcopy(value)
                del self._entries[key]

            value = load()
            self._entries[key] = (
                self.clock() + self._result_ttl(value), deepcopy(value)
            )
            while len(self._entries) > self.max_entries:
                self._entries.popitem(last=False)

            return deepcopy(value)

    def supports(self, url):
        return self.provider.supports(url)

    def resolve_song(self, url):
        return self._get(
            ("song", url.strip()),
            lambda: self.provider.resolve_song(url),
        )

    def find_candidates(self, source):
        return self._get(
            ("candidates", source.id),
            lambda: self.provider.find_candidates(source),
        )

    def get_playlist_peers(self, song):
        return self._get(
            ("peers", song.id),
            lambda: self.provider.get_playlist_peers(song),
        )

    def _result_ttl(self, value):
        from backend.models import Song

        songs = value if isinstance(value, list) else [value]
        if any(
            isinstance(song, Song) and not song.producers
            for song in songs
        ):
            return min(self.ttl, 15)
        return self.ttl
