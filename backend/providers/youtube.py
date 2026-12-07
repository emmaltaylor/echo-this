"""Extract song metadata hints from supported YouTube video titles."""

import re
from urllib.parse import parse_qs, urlsplit

import httpx

from backend.exceptions import (
    ExternalServiceException,
    SongNotFoundException,
    UnsupportedServiceException,
)
from backend.url_validator import UrlValidator


class YouTubeClient:
    def __init__(self, client):
        self.client = client

    def get_metadata(self, url):
        """Extract artist/title hints; catalog identity is checked separately."""
        UrlValidator().validate(url)
        parts = urlsplit(url.strip())
        if parts.hostname not in {
            "youtube.com", "www.youtube.com",
            "music.youtube.com", "youtu.be",
        }:
            raise UnsupportedServiceException()

        video_id = (
            parts.path.strip("/")
            if parts.hostname == "youtu.be"
            else parse_qs(parts.query)["v"][0]
        )
        canonical = f"https://www.youtube.com/watch?v={video_id}"

        try:
            response = self.client.get(
                "https://www.youtube.com/oembed",
                params={"url": canonical, "format": "json"},
                timeout=20,
            )
            if response.status_code in {401, 403, 404}:
                raise SongNotFoundException()
            response.raise_for_status()
            payload = response.json()
        except (httpx.HTTPError, ValueError):
            raise ExternalServiceException(
                "YouTube metadata retrieval failed"
            ) from None

        if (
            not isinstance(payload, dict)
            or not isinstance(payload.get("title"), str)
        ):
            raise ExternalServiceException(
                "Unexpected YouTube metadata response"
            )

        pieces = re.split(
            r"\s+[-–—]\s+", payload["title"].strip(), maxsplit=1
        )
        if len(pieces) != 2 or not all(piece.strip() for piece in pieces):
            raise SongNotFoundException(
                user_message=(
                    "We could not identify the artist and song from "
                    "this video. Try a Spotify or Deezer song link."
                )
            )

        artist, title = (piece.strip() for piece in pieces)
        title = re.sub(
            r"\s*[\(\[](?:official(?: music)? video|official audio|v[ií]deo oficial|audio oficial|"
            r"lyric video|lyrics|visualizer)[\)\]]\s*$",
            "",
            title,
            flags=re.IGNORECASE,
        ).strip()
        if not title:
            raise SongNotFoundException()

        source_url = (
            f"https://music.youtube.com/watch?v={video_id}"
            if parts.hostname == "music.youtube.com"
            else canonical
        )
        return {
            "title": title,
            "artist": artist,
            "video_id": video_id,
            "source_url": source_url,
            "identification": "video-title",
        }
