"""Producer credits from an unambiguous ISRC-linked recording."""

import re
import threading
import time
from uuid import UUID

import httpx

from backend.exceptions import ExternalServiceException


class MusicBrainzClient:
    BASE_URL = "https://musicbrainz.org/ws/2"
    USER_AGENT = "EchoThis/0.1 (https://github.com/emmaltaylor/echo-this)"

    def __init__(self, client: httpx.Client, *, clock=time.monotonic, sleep=time.sleep):
        self.client = client
        self._clock = clock
        self._sleep = sleep
        self._last_request = None
        self._lock = threading.Lock()

    def _get(self, path: str, params: dict) -> dict | None:
        with self._lock:
            if self._clock() < getattr(self, "_unavailable_until", 0):
                raise ExternalServiceException(
                    "MusicBrainz is temporarily unavailable"
                )

            for attempt in range(3):
                if self._last_request is not None:
                    delay = 1.1 - (self._clock() - self._last_request)
                    if delay > 0:
                        self._sleep(delay)

                self._last_request = self._clock()
                try:
                    response = self.client.get(
                        self.BASE_URL + path,
                        params=params,
                        headers={"User-Agent": self.USER_AGENT},
                        timeout=20,
                    )
                except httpx.HTTPError:
                    if attempt == 2:
                        self._unavailable_until = self._clock() + 30
                        raise ExternalServiceException(
                            "MusicBrainz request failed after retries"
                        ) from None
                    self._sleep(2 ** attempt)
                    continue

                if response.status_code == 404:
                    return None

                if response.status_code in {429, 500, 502, 503, 504}:
                    delay = self._retry_delay(response, attempt)
                    if attempt == 2 or delay > 5:
                        self._unavailable_until = (
                            self._clock() + max(30, delay)
                        )
                        raise ExternalServiceException(
                            "MusicBrainz is temporarily unavailable "
                            f"(HTTP {response.status_code})"
                        )
                    self._sleep(delay)
                    continue

                try:
                    response.raise_for_status()
                    payload = response.json()
                except (httpx.HTTPError, ValueError):
                    raise ExternalServiceException(
                        "MusicBrainz returned an invalid response"
                    ) from None

                if not isinstance(payload, dict):
                    raise ExternalServiceException(
                        "Unexpected MusicBrainz response"
                    )
                return payload

    @staticmethod
    def _retry_delay(response, attempt):
        from datetime import datetime, timezone
        from email.utils import parsedate_to_datetime
        import math

        header = response.headers.get("Retry-After")
        if header is None:
            return float(2 ** attempt)

        try:
            delay = float(header)
        except ValueError:
            try:
                date = parsedate_to_datetime(header)
                if date.tzinfo is None:
                    date = date.replace(tzinfo=timezone.utc)
                delay = (
                    date - datetime.now(timezone.utc)
                ).total_seconds()
            except (ValueError, TypeError, OverflowError):
                return 60.0

        return max(0.0, delay) if math.isfinite(delay) else 60.0

    def get_producers(self, isrc: str | None) -> tuple[str, ...]:
        """Return verified producer names, or an empty tuple if unavailable."""
        if not isinstance(isrc, str):
            return ()

        identifier = isrc.replace("-", "").strip().upper()
        if not re.fullmatch(r"[A-Z]{2}[A-Z0-9]{3}[0-9]{7}", identifier):
            return ()

        payload = self._get(f"/isrc/{identifier}", {"fmt": "json"})
        if payload is None:
            return ()

        recordings = payload.get("recordings")
        if not isinstance(recordings, list):
            raise ExternalServiceException(
                "Unexpected MusicBrainz recording list"
            )
        if len(recordings) != 1:
            return ()

        try:
            recording_id = str(UUID(recordings[0]["id"]))
        except (ValueError, TypeError, KeyError, AttributeError):
            raise ExternalServiceException(
                "Invalid MusicBrainz recording identifier"
            ) from None

        details = self._get(
            f"/recording/{recording_id}",
            {"inc": "artist-rels", "fmt": "json"},
        )
        if details is None:
            return ()

        relations = details.get("relations", [])
        if not isinstance(relations, list):
            raise ExternalServiceException("Unexpected MusicBrainz credits")

        names = {}
        for relation in relations:
            if (
                not isinstance(relation, dict)
                or relation.get("type") != "producer"
            ):
                continue

            artist = relation.get("artist")
            name = artist.get("name") if isinstance(artist, dict) else None
            if isinstance(name, str) and name.strip():
                name = " ".join(name.split())
                names.setdefault(name.casefold(), name)

        return tuple(sorted(names.values(), key=str.casefold))
