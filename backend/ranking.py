"""Ranking (class diagram: Ranker; SRS FR-14, FR-15)."""

from __future__ import annotations

from typing import Callable

from backend.models import Recommendation, Song


def _title_key(song: Song) -> str:
    return song.title.casefold()


class Ranker:
    """Orders recommendations: more match types first, ties in alphabetical order by title.

    ``tie_breaker`` is a key function over Song and can be replaced. Artist and
    id are always appended after it so the order is fully deterministic.
    """

    def __init__(self, tie_breaker: Callable[[Song], str] = _title_key):
        self.tie_breaker = tie_breaker

    def rank(self, recs: list[Recommendation]) -> list[Recommendation]:
        return sorted(
            recs,
            key=lambda r: (-r.match_count(), self.tie_breaker(r.song), r.song.artist.casefold(), r.song.id),
        )
