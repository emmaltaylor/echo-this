"""Conservative metadata matching within a bounded catalog search."""

from dataclasses import dataclass
import math
import re

from backend.exceptions import ExternalServiceException, SongNotFoundException
from backend.models import Song


@dataclass(frozen=True)
class MetadataMatchedSong(Song):
    identification_note: str = (
        "Matched by song metadata. For a more precise recording match, "
        "use a Spotify or Deezer link."
    )


def _normal(value):
    return " ".join(value.split()).casefold() if isinstance(value, str) else ""


def _duration(value):
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    return value if math.isfinite(value) and value > 0 else None



def _artist_matches(track, artist):
    primary = track.get("artist")
    primary = _normal(primary.get("name")) if isinstance(primary, dict) else ""
    if primary and primary == _normal(artist):
        return True

    expected = {_normal(name) for name in re.split(r"\s*,\s*|\s+&\s+", artist)}
    if len(expected) < 2 or "" in expected or primary not in expected:
        return False

    contributors = track.get("contributors")
    if not isinstance(contributors, list):
        return False

    performers = {primary}
    for credit in contributors:
        if (
            isinstance(credit, dict)
            and _normal(credit.get("role")) in {"main", "featured"}
        ):
            performers.add(_normal(credit.get("name")))

    return expected <= performers


class MetadataCatalogMatcher:
    def __init__(self, deezer):
        self.deezer = deezer

    def match(self, metadata, *, require_duration=False):
        target_duration = _duration(metadata.get("duration_ms"))
        if require_duration and target_duration is None:
            raise SongNotFoundException(
                user_message=(
                    "We could not verify this song's version. "
                    "Try a Spotify or Deezer link."
                )
            )

        title, artist = metadata["title"], metadata["artist"]
        # Simplify discovery only; full titles remain mandatory below.
        search_title = re.sub(
            r"\s*[\(\[](?:(?:feat|ft)\.?|featuring)\s+[^)\]]+[\)\]]\s*$",
            "", title, flags=re.IGNORECASE,
        ).strip() or title
        candidates = self.deezer.search_tracks(search_title, artist, limit=10)
        groups, seen = {}, set()
        incomplete = False

        def names_match(track):
            credit = track.get("artist")
            return (
                _normal(track.get("title")) == _normal(title)
                and isinstance(credit, dict)
                and _artist_matches(track, artist)
            )

        for candidate in candidates[:10]:
            if _normal(candidate.get("title")) != _normal(title):
                continue

            identifier = str(candidate.get("id", ""))
            if identifier in seen:
                continue
            if (
                not identifier.isascii()
                or not identifier.isdigit()
                or int(identifier) < 1
            ):
                incomplete = True
                continue
            seen.add(identifier)

            try:
                track = self.deezer.get_track(identifier)
            except (ExternalServiceException, SongNotFoundException):
                incomplete = True
                continue

            if not names_match(track):
                continue

            version = track.get("title_version")
            if (
                isinstance(version, str)
                and version.strip()
                and _normal(version) not in _normal(title)
            ):
                continue

            if target_duration is not None:
                seconds = _duration(track.get("duration"))
                if seconds is None:
                    incomplete = True
                    continue
                if abs(seconds * 1000 - target_duration) > 3000:
                    continue

            value = track.get("isrc")
            isrc = (
                value.strip().upper().replace("-", "")
                if isinstance(value, str)
                else ""
            )
            if not re.fullmatch(r"[A-Z]{2}[A-Z0-9]{3}[0-9]{7}", isrc):
                incomplete = True
                continue

            if isrc not in groups or (
                groups[isrc].get("bpm") is None
                and track.get("bpm") is not None
            ):
                groups[isrc] = track

        if len(groups) > 1:
            raise SongNotFoundException(
                user_message=(
                    "Several recordings match this link. Please use a Spotify "
                    "or Deezer song link to identify the exact version."
                )
            )
        if incomplete:
            raise ExternalServiceException(
                "Some recording metadata could not be checked"
            )
        if not groups:
            raise SongNotFoundException(
                user_message=(
                    "We could not confidently match this recording. "
                    "Try a Spotify or Deezer link."
                )
            )

        return next(iter(groups.values()))
