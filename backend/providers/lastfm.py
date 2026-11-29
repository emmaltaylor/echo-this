"""Last.fm related-track retrieval; matching is handled by the backend."""

import httpx

from backend.exceptions import ExternalServiceException


class LastFmClient:
    BASE_URL = "https://ws.audioscrobbler.com/2.0/"

    def __init__(self, client: httpx.Client, api_key: str):
        self.client = client
        self._api_key = api_key.strip() if isinstance(api_key, str) else ""

    def get_similar(self, title: str, artist: str, limit: int = 80) -> list[dict]:
        """Return candidate tracks, without assigning recommendation tags."""
        if (
            not isinstance(limit, int)
            or isinstance(limit, bool)
            or not 1 <= limit <= 80
        ):
            raise ValueError("limit must be an integer from 1 to 80")

        if not self._api_key:
            raise ExternalServiceException("Last.fm API key is not configured")

        if not isinstance(title, str) or not isinstance(artist, str):
            raise ValueError("title and artist must be strings")

        if not title.strip() or not artist.strip():
            return []

        try:
            response = self.client.get(
                self.BASE_URL,
                params={
                    "method": "track.getSimilar",
                    "artist": artist.strip(),
                    "track": title.strip(),
                    "api_key": self._api_key,
                    "format": "json",
                    "limit": limit,
                    "autocorrect": 1,
                },
                timeout=20,
            )
            response.raise_for_status()
            payload = response.json()
        except (httpx.HTTPError, ValueError):
            raise ExternalServiceException("Last.fm request failed") from None

        if not isinstance(payload, dict) or "error" in payload:
            raise ExternalServiceException("Last.fm returned an API error")

        similar = payload.get("similartracks")
        if not isinstance(similar, dict):
            raise ExternalServiceException("Unexpected Last.fm response")

        tracks = similar.get("track", [])
        if isinstance(tracks, dict):
            tracks = [tracks]

        if not isinstance(tracks, list):
            raise ExternalServiceException("Unexpected Last.fm track list")

        for track in tracks:
            if (
                not isinstance(track, dict)
                or not isinstance(track.get("name"), str)
                or not track["name"].strip()
                or not isinstance(track.get("artist"), dict)
                or not isinstance(track["artist"].get("name"), str)
                or not track["artist"]["name"].strip()
            ):
                raise ExternalServiceException(
                    "Last.fm candidate metadata is incomplete"
                )

        return tracks[:limit]
