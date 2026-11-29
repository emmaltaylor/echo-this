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
