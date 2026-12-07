"""Bounded public-playlist scan with verified recording identities."""

import re
from collections import OrderedDict
from copy import deepcopy
import threading
import time
from urllib.parse import urlsplit

from backend.exceptions import SongNotFoundException


def _normal(value):
    return " ".join(value.split()).casefold() if isinstance(value, str) else ""


def _identity(track):
    value = track.get("isrc")
    isrc = (
        value.strip().upper().replace("-", "")
        if isinstance(value, str)
        else ""
    )
    if re.fullmatch(r"[A-Z]{2}[A-Z0-9]{3}[0-9]{7}", isrc):
        return "isrc:" + isrc
    return f"deezer:{track['id']}"


class DeezerPlaylistLookup:
    def __init__(
        self, deezer, *, max_playlists=3, max_pages=2, max_peers=20
    ):
        for value, upper in [
            (max_playlists, 10), (max_pages, 3), (max_peers, 80)
        ]:
            if (
                isinstance(value, bool)
                or not isinstance(value, int)
                or not 1 <= value <= upper
            ):
                raise ValueError("Playlist scan limits are out of range")

        self.deezer = deezer
        self.max_playlists = max_playlists
        self.max_pages = max_pages
        self.max_peers = max_peers
        self._cache = OrderedDict()
        self._cache_lock = threading.Lock()

    def get_peers(self, source):
        return {_identity(track) for track in self.get_tracks(source)}

    def get_tracks(self, source):
        key = (source.id, source.title, source.artist, source.external_url)
        with self._cache_lock:
            cached = self._cache.get(key)
            if cached is not None and time.monotonic() < cached[0]:
                self._cache.move_to_end(key)
                return deepcopy(cached[1])

            tracks = self._scan_tracks(source)
            self._cache[key] = (time.monotonic() + 900, deepcopy(tracks))
            self._cache.move_to_end(key)
            while len(self._cache) > 128:
                self._cache.popitem(last=False)
            return tracks

    def _scan_tracks(self, source):
        try:
            playlists = self.deezer.search_playlists(
                source.title, self.max_playlists
            )
        except SongNotFoundException:
            return []

        details = {}
        peers = {}
        checked = 0
        source_track_id = (
            urlsplit(source.external_url).path.rstrip("/").split("/")[-1]
        )

        def lookup(raw):
            identifier = str(raw.get("id", ""))
            if (
                not identifier.isascii()
                or not identifier.isdigit()
                or int(identifier) < 1
            ):
                return None

            if identifier not in details:
                try:
                    details[identifier] = self.deezer.get_track(identifier)
                except SongNotFoundException:
                    details[identifier] = None

            return details[identifier]

        for playlist in playlists[:self.max_playlists]:
            playlist_id = str(playlist.get("id", ""))
            if (
                not playlist_id.isascii()
                or not playlist_id.isdigit()
                or int(playlist_id) < 1
            ):
                continue

            tracks = []
            try:
                for page_number in range(self.max_pages):
                    page = self.deezer.get_playlist_tracks(
                        playlist_id, index=page_number * 100, limit=100
                    )
                    tracks.extend(page["data"][:100])
                    if not page.get("next"):
                        break
            except SongNotFoundException:
                continue

            reference = None
            source_checks = 0

            for raw in tracks:
                artist = raw.get("artist")
                same_names = (
                    isinstance(artist, dict)
                    and _normal(raw.get("title")) == _normal(source.title)
                    and _normal(artist.get("name")) == _normal(source.artist)
                )
                if str(raw.get("id")) != source_track_id and not same_names:
                    continue

                source_checks += 1
                detail = lookup(raw)
                if detail is not None and _identity(detail) == source.id:
                    reference = str(raw["id"])
                    break
                if source_checks >= 3:
                    break

            if reference is None:
                continue

            for raw in tracks:
                if str(raw.get("id")) == reference:
                    continue
                if checked >= self.max_peers:
                    return list(peers.values())

                checked += 1
                detail = lookup(raw)
                if detail is not None and _identity(detail) != source.id:
                    peers.setdefault(_identity(detail), detail)

        return list(peers.values())
