"""Song-level YouTube fallback with explicitly labeled catalog references."""

import re

from backend.exceptions import SongNotFoundException
from backend.providers.metadata_matcher import (
    MetadataMatchedSong, _artist_matches, _normal,
)

_EDIT = re.compile(
    r"\s*[\(\[]official(?: music)? video\s*[-–—]\s*"
    r"(?:shortened version|short version|video edit)[\)\]]\s*$",
    re.IGNORECASE,
)
_VERSION = re.compile(
    r"\b(?:live|remix|acoustic|instrumental|karaoke|cover|sped|slowed|"
    r"nightcore|remaster(?:ed)?|edit|version|en vivo)\b",
    re.IGNORECASE,
)
_LABEL = (
    r"(?:\d{4}\s+remaster(?:ed)?|"
    r"remaster(?:ed)?(?:\s+radio edit)?|radio edit)"
)
_SUFFIX = re.compile(
    r"\s*[\(\[]" + _LABEL + r"[\)\]]\s*$", re.IGNORECASE
)
_ALLOWED_VERSION = re.compile(_LABEL, re.IGNORECASE)


def _reference_title(value):
    return _SUFFIX.sub("", value).strip() if isinstance(value, str) else ""


def resolve_youtube_song(resolver, metadata):
    try:
        return resolver._resolve_metadata(metadata)
    except SongNotFoundException as error:
        strict_failure = error

    original_title = metadata["title"]
    video_edit = _EDIT.search(original_title) is not None
    title = _EDIT.sub("", original_title).strip()
    if not title or _VERSION.search(title):
        raise strict_failure

    candidates = resolver.deezer.search_tracks(
        title, metadata["artist"], limit=10
    )
    references, seen = [], set()
    exact_title_found = False

    for candidate in candidates[:10]:
        if _normal(_reference_title(candidate.get("title"))) != _normal(title):
            continue
        identifier = str(candidate.get("id", ""))
        if (
            identifier in seen
            or not identifier.isascii()
            or not identifier.isdigit()
            or int(identifier) < 1
        ):
            continue
        seen.add(identifier)

        try:
            track = resolver.deezer.get_track(identifier)
        except SongNotFoundException:
            continue

        if not _artist_matches(track, metadata["artist"]):
            continue
        if _normal(track.get("title")) == _normal(title):
            exact_title_found = True
        if _normal(_reference_title(track.get("title"))) != _normal(title):
            continue

        version = track.get("title_version")
        if version is not None and not isinstance(version, str):
            continue
        if version and version.strip():
            if not _ALLOWED_VERSION.fullmatch(
                version.strip().strip("()[] ")
            ):
                continue

        isrc = track.get("isrc")
        isrc = (
            isrc.strip().upper().replace("-", "")
            if isinstance(isrc, str) else ""
        )
        if not re.fullmatch(r"[A-Z]{2}[A-Z0-9]{3}[0-9]{7}", isrc):
            continue

        radio_edit = (
            "radio edit" in _normal(track.get("title"))
            or "radio edit" in _normal(version)
        )
        references.append((radio_edit, int(identifier), track))

    # Preserve ordinary exact-title ambiguity and strict-match failures.
    if not video_edit and exact_title_found:
        raise strict_failure
    if not references:
        raise strict_failure

    # Prefer a remaster over a radio edit, then choose a stable catalog ID.
    track = min(references, key=lambda item: item[:2])[2]
    song = resolver.to_song(track)
    return MetadataMatchedSong(
        id=song.id,
        title=song.title,
        artist=song.artist,
        bpm=song.bpm,
        producers=song.producers,
        external_url=song.external_url,
        identification_note=(
            f'YouTube song-level match for "{original_title}". '
            "The exact video recording was not verified. "
            f'Catalog reference: "{song.title}" by {song.artist}. '
            "Song details, BPM, producer credits, playlist matches, "
            "and recommendations use a catalog reference recording. "
            "Use a Spotify or Deezer link for a more precise recording match."
        ),
    )
