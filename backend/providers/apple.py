"""Identify Apple Music song links using Apple's ID-based catalog lookup."""

import math
from urllib.parse import parse_qs, urlsplit

import httpx

from backend.exceptions import (
    ExternalServiceException,
    SongNotFoundException,
    UnsupportedServiceException,
)
from backend.url_validator import UrlValidator


class AppleMusicClient:
    def __init__(self, client: httpx.Client):
        self.client = client

    def get_metadata(self, url: str) -> dict:
        """Return Apple metadata; cross-catalog matching is a separate step."""
        UrlValidator().validate(url)
        parts = urlsplit(url.strip())
        if parts.hostname != "music.apple.com":
            raise UnsupportedServiceException()

        segments = parts.path.rstrip("/").split("/")
        track_id = (
            parse_qs(parts.query)["i"][0]
            if "/album/" in parts.path
            else segments[-1]
        )

        try:
            response = self.client.get(
                "https://itunes.apple.com/lookup",
                params={"id": track_id, "country": segments[1]},
                timeout=20,
            )
            if response.status_code == 404:
                raise SongNotFoundException()
            response.raise_for_status()
            payload = response.json()
        except (httpx.HTTPError, ValueError):
            raise ExternalServiceException(
                "Apple catalog lookup failed"
            ) from None

        if (
            not isinstance(payload, dict)
            or not isinstance(payload.get("results"), list)
        ):
            raise ExternalServiceException(
                "Unexpected Apple catalog response"
            )

        matches = [
            item for item in payload["results"]
            if isinstance(item, dict)
            and item.get("kind") == "song"
            and str(item.get("trackId")) == track_id
        ]
        if len(matches) != 1:
            raise SongNotFoundException()

        item = matches[0]
        title = item.get("trackName")
        artist = item.get("artistName")
        if (
            not isinstance(title, str)
            or not title.strip()
            or not isinstance(artist, str)
            or not artist.strip()
        ):
            raise ExternalServiceException(
                "Apple song metadata is incomplete"
            )

        duration = item.get("trackTimeMillis")
        if (
            isinstance(duration, bool)
            or not isinstance(duration, (int, float))
            or not math.isfinite(duration)
            or duration <= 0
        ):
            duration = None

        return {
            "title": title.strip(),
            "artist": artist.strip(),
            "track_id": track_id,
            "duration_ms": duration,
            "source_url": url.strip(),
        }
