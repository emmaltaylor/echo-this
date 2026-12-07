"""Deezer catalog client. Callers supply and manage the HTTP client."""

import math

import httpx

from backend.exceptions import ExternalServiceException, SongNotFoundException


class DeezerClient:
    BASE_URL = "https://api.deezer.com"

    def __init__(self, client: httpx.Client):
        self.client = client

    def _get(self, path: str, params=None) -> dict:
        try:
            response = self.client.get(
                self.BASE_URL + path, params=params, timeout=20
            )
            if response.status_code == 404:
                raise SongNotFoundException()
            response.raise_for_status()
            data = response.json()
        except (httpx.HTTPError, ValueError):
            raise ExternalServiceException("Deezer request failed") from None

        if not isinstance(data, dict):
            raise ExternalServiceException("Unexpected Deezer response")

        if "error" in data:
            error = data["error"]
            if isinstance(error, dict) and error.get("code") == 800:
                raise SongNotFoundException()
            raise ExternalServiceException("Deezer reported an API error")

        return data

    def get_track(self, track_id: str | int) -> dict:
        """Return track details with unavailable BPM represented as None."""
        identifier = str(track_id)
        if (
            not identifier.isascii()
            or not identifier.isdigit()
            or int(identifier) < 1
        ):
            raise SongNotFoundException()

        data = dict(self._get(f"/track/{int(identifier)}"))
        artist = data.get("artist")

        if (
            str(data.get("id")) != str(int(identifier))
            or not isinstance(data.get("title"), str)
            or not data["title"].strip()
            or not isinstance(artist, dict)
            or not isinstance(artist.get("name"), str)
            or not artist["name"].strip()
        ):
            raise ExternalServiceException("Deezer track metadata is incomplete")

        bpm = data.get("bpm")
        try:
            bpm = (
                float(bpm)
                if bpm is not None and not isinstance(bpm, bool)
                else None
            )
        except (TypeError, ValueError, OverflowError):
            bpm = None

        data["bpm"] = (
            bpm if bpm is not None and math.isfinite(bpm) and bpm > 0 else None
        )
        data["link"] = f"https://www.deezer.com/track/{int(identifier)}"
        return data

    def search_tracks(self, title: str, artist: str, limit: int = 10) -> list[dict]:
        """Return search candidates; callers must verify recording identity."""
        if (
            not isinstance(limit, int)
            or isinstance(limit, bool)
            or not 1 <= limit <= 100
        ):
            raise ValueError("limit must be an integer from 1 to 100")

        title = title.replace('"', ' ').strip()
        artist = artist.replace('"', ' ').strip()
        if not title or not artist:
            return []

        data = self._get("/search", {
            "q": f'artist:"{artist}" track:"{title}"',
            "limit": limit,
        })
        tracks = data.get("data")

        if (
            not isinstance(tracks, list)
            or any(not isinstance(track, dict) for track in tracks)
        ):
            raise ExternalServiceException("Unexpected Deezer search results")

        return tracks[:limit]

    def search_playlists(self, title: str, limit: int = 3) -> list[dict]:
        """Search playlist names; results do not prove song membership."""
        if (
            isinstance(limit, bool)
            or not isinstance(limit, int)
            or not 1 <= limit <= 10
        ):
            raise ValueError("playlist search limit must be from 1 to 10")

        if not isinstance(title, str) or not title.strip():
            return []

        payload = self._get(
            "/search/playlist", {"q": title.strip(), "limit": limit}
        )
        playlists = payload.get("data")
        if (
            not isinstance(playlists, list)
            or any(not isinstance(item, dict) for item in playlists)
        ):
            raise ExternalServiceException(
                "Unexpected Deezer playlist results"
            )
        return playlists[:limit]

    def get_playlist_tracks(self, playlist_id, *, index=0, limit=100) -> dict:
        """Read one track page. Callers must bound and verify their scan."""
        identifier = str(playlist_id)
        if (
            not identifier.isascii()
            or not identifier.isdigit()
            or int(identifier) < 1
        ):
            raise ValueError("playlist_id must be a positive integer")

        if isinstance(index, bool) or not isinstance(index, int) or index < 0:
            raise ValueError("index must be a nonnegative integer")

        if (
            isinstance(limit, bool)
            or not isinstance(limit, int)
            or not 1 <= limit <= 100
        ):
            raise ValueError("page limit must be from 1 to 100")

        payload = self._get(
            f"/playlist/{int(identifier)}/tracks",
            {"index": index, "limit": limit},
        )
        tracks = payload.get("data")
        if (
            not isinstance(tracks, list)
            or any(not isinstance(track, dict) for track in tracks)
        ):
            raise ExternalServiceException(
                "Unexpected Deezer playlist tracks"
            )
        return payload

    def get_artist_top(self, artist_id, *, limit=20):
        """Return a bounded artist-track pool for later match evaluation."""
        identifier = str(artist_id)
        if not identifier.isascii() or not identifier.isdigit() or int(identifier) < 1:
            raise ValueError("artist_id must be a positive integer")
        if isinstance(limit, bool) or not isinstance(limit, int) or not 1 <= limit <= 80:
            raise ValueError("limit must be an integer from 1 to 80")

        payload = self._get(
            f"/artist/{int(identifier)}/top", {"limit": limit}
        )
        tracks = payload.get("data")
        if not isinstance(tracks, list) or any(
            not isinstance(track, dict) for track in tracks
        ):
            raise ExternalServiceException("Unexpected Deezer artist tracks")
        return tracks[:limit]
