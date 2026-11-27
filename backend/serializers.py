"""Turn domain objects into the JSON the front end receives (see docs/API.md and the JSON contract).

Contract names: match tags are the lowercase words "producer", "bpm" and "playlist";
the song link is called "url"; unknown producers are null (not an empty list).
"""

from __future__ import annotations

from backend.models import MatchType, Recommendation, RecommendationResult, Song

# API name <-> MatchType (the order here is the display order of tags)
TAG_NAMES: dict[MatchType, str] = {
    MatchType.PRODUCER_MATCH: "producer",
    MatchType.BPM_MATCH: "bpm",
    MatchType.PLAYLIST_MATCH: "playlist",
}
TYPE_BY_NAME: dict[str, MatchType] = {name: mt for mt, name in TAG_NAMES.items()}


def song_to_dict(song: Song) -> dict:
    return {
        "id": song.id,
        "title": song.title,
        "artist": song.artist,
        "url": song.external_url,
        "bpm": song.bpm,
        "producers": list(song.producers) if song.producers else None,
    }


def recommendation_to_dict(rec: Recommendation) -> dict:
    types = rec.match_types()
    return {
        "song": song_to_dict(rec.song),
        "match_tags": [name for mt, name in TAG_NAMES.items() if mt in types],
    }


def empty_message(filters_applied: bool) -> str:
    if filters_applied:
        return "No songs matched all of the selected filters. Try removing a filter to see more results."
    return "We couldn't find any recommendations for this song."


def result_to_dict(result: RecommendationResult, match_types: list, limit: int) -> dict:
    return {
        "success": True,
        "submitted_song": song_to_dict(result.source),
        "recommendations": [recommendation_to_dict(r) for r in result.items],
        "warnings": list(result.warnings),
        # optional extras (the contract's required fields are above)
        "count": len(result.items),
        "message": empty_message(bool(match_types)) if result.is_empty() else None,
        "applied": {"filters": [TAG_NAMES[m] for m in match_types], "limit": limit},
    }
