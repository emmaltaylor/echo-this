"""Spotify track metadata using application credentials."""

import math
import re
import threading
import time
from urllib.parse import urlsplit

import httpx

from backend.exceptions import (
    ExternalServiceException,
    SongNotFoundException,
    UnsupportedServiceException,
)
from backend.url_validator import UrlValidator


class SpotifyClient:
    def __init__(
        self, client, client_id, client_secret, *, clock=time.monotonic
    ):
        self.client = client
        self._client_id = client_id.strip()
        self._client_secret = client_secret.strip()
        self._clock = clock
        self._token = ""
        self._expires_at = 0
        self._lock = threading.Lock()

    def _access_token(self):
        with self._lock:
            if self._token and self._clock() < self._expires_at:
                return self._token

            if not self._client_id or not self._client_secret:
                raise ExternalServiceException(
                    "Spotify credentials are not configured"
                )

            try:
                response = self.client.post(
                    "https://accounts.spotify.com/api/token",
                    auth=(self._client_id, self._client_secret),
                    data={"grant_type": "client_credentials"},
                    timeout=20,
                )
                response.raise_for_status()
                payload = response.json()
            except (httpx.HTTPError, ValueError):
                raise ExternalServiceException(
                    "Spotify authentication failed"
                ) from None

            token = (
                payload.get("access_token")
                if isinstance(payload, dict) else None
            )
            lifetime = (
                payload.get("expires_in")
                if isinstance(payload, dict) else None
            )
            if (
                not isinstance(token, str)
                or not token.strip()
                or isinstance(lifetime, bool)
                or not isinstance(lifetime, (int, float))
                or not math.isfinite(lifetime)
                or lifetime <= 0
            ):
                raise ExternalServiceException(
                    "Unexpected Spotify token response"
                )

            self._token = token
            self._expires_at = self._clock() + max(0, lifetime - 30)
            return self._token

    def get_metadata(self, url):
        UrlValidator().validate(url)
        parts = urlsplit(url.strip())
        if parts.hostname != "open.spotify.com":
            raise UnsupportedServiceException()

        track_id = parts.path.rstrip("/").split("/")[-1]

        for attempt in range(2):
            token = self._access_token()
            try:
                response = self.client.get(
                    f"https://api.spotify.com/v1/tracks/{track_id}",
                    headers={"Authorization": f"Bearer {token}"},
                    params={"market": "US"},
                    timeout=20,
                )
                if response.status_code == 404:
                    raise SongNotFoundException()

                if response.status_code == 401 and attempt == 0:
                    with self._lock:
                        if self._token == token:
                            self._token = ""
                    continue

                response.raise_for_status()
                data = response.json()
            except (httpx.HTTPError, ValueError):
                raise ExternalServiceException(
                    "Spotify track lookup failed"
                ) from None
            break

        if not isinstance(data, dict) or data.get("id") != track_id:
            raise ExternalServiceException(
                "Unexpected Spotify track response"
            )

        title, artists = data.get("name"), data.get("artists")
        if (
            not isinstance(title, str)
            or not title.strip()
            or not isinstance(artists, list)
            or not artists
            or any(
                not isinstance(artist, dict)
                or not isinstance(artist.get("name"), str)
                or not artist["name"].strip()
                for artist in artists
            )
        ):
            raise ExternalServiceException(
                "Spotify track metadata is incomplete"
            )

        external = data.get("external_ids")
        isrc = external.get("isrc") if isinstance(external, dict) else None
        isrc = (
            isrc.upper().replace("-", "").strip()
            if isinstance(isrc, str) else ""
        )
        if not re.fullmatch(r"[A-Z]{2}[A-Z0-9]{3}[0-9]{7}", isrc):
            isrc = None

        duration = data.get("duration_ms")
        if (
            isinstance(duration, bool)
            or not isinstance(duration, (int, float))
            or not math.isfinite(duration)
            or duration <= 0
        ):
            duration = None

        return {
            "title": title.strip(),
            "artist": artists[0]["name"].strip(),
            "artists": [artist["name"].strip() for artist in artists],
            "isrc": isrc,
            "duration_ms": duration,
            "track_id": track_id,
            "source_url": f"https://open.spotify.com/track/{track_id}",
        }
