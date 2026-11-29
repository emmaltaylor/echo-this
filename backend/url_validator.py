"""Validate supported song-link formats without network requests."""

import re
from urllib.parse import parse_qs, urlsplit

from backend.exceptions import InvalidUrlException, UnsupportedServiceException


class UrlValidator:
    """Check link syntax; validation does not prove a song exists."""

    HOSTS = {
        "open.spotify.com", "youtube.com", "www.youtube.com",
        "music.youtube.com", "youtu.be", "music.apple.com",
        "deezer.com", "www.deezer.com",
    }

    def validate(self, url: str) -> None:
        if not isinstance(url, str) or not url.strip():
            raise InvalidUrlException()

        value = url.strip()
        if len(value) > 2048 or re.search(r"[\s\x00-\x1f\x7f\\]", value):
            raise InvalidUrlException()

        try:
            parts = urlsplit(value)
            host = parts.hostname
            port = parts.port
        except ValueError:
            raise InvalidUrlException() from None

        if (
            parts.scheme not in {"http", "https"}
            or not host
            or parts.username is not None
            or parts.password is not None
            or port is not None
            or parts.netloc.endswith(":")
        ):
            raise InvalidUrlException()

        if host not in self.HOSTS:
            raise UnsupportedServiceException()

        path = parts.path.rstrip("/")
        query = parse_qs(parts.query, keep_blank_values=True)
        valid = False

        if host == "open.spotify.com":
            valid = bool(re.fullmatch(
                r"/(?:intl-[a-z]{2}/)?track/[A-Za-z0-9]{22}", path
            ))

        elif host == "youtu.be":
            valid = bool(re.fullmatch(r"/[A-Za-z0-9_-]{11}", path))

        elif host in {"youtube.com", "www.youtube.com", "music.youtube.com"}:
            video = query.get("v", [])
            valid = (
                path == "/watch"
                and len(video) == 1
                and bool(re.fullmatch(r"[A-Za-z0-9_-]{11}", video[0]))
            )

        elif host in {"deezer.com", "www.deezer.com"}:
            valid = bool(re.fullmatch(
                r"/(?:[a-z]{2}/)?track/[1-9][0-9]*", path
            ))

        elif host == "music.apple.com":
            valid = bool(re.fullmatch(
                r"/[a-z]{2}/song/(?:[^/]+/)?[1-9][0-9]*", path
            ))
            if re.fullmatch(
                r"/[a-z]{2}/album/(?:[^/]+/)?[1-9][0-9]*", path
            ):
                track = query.get("i", [])
                valid = (
                    len(track) == 1
                    and bool(re.fullmatch(r"[1-9][0-9]*", track[0]))
                )

        if not valid:
            raise InvalidUrlException(
                user_message=(
                    "Please paste a song link, rather than an album, "
                    "artist, or playlist link."
                )
            )
