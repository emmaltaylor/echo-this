"""Filtering (class diagram: RecommendationFilter; SRS FR-16 to FR-19)."""

from __future__ import annotations

from typing import Iterable

from backend.models import MatchType, Recommendation


class RecommendationFilter:
    """Keeps recommendations that satisfy EVERY selected match type (AND, FR-18).

    No selected types means no filter: everything is returned (FR-19).
    The input list is never modified and the original order is preserved.
    """

    def apply(self, recs: list[Recommendation], selected: Iterable[MatchType] | None = None) -> list[Recommendation]:
        wanted = frozenset(selected or ())
        if not wanted:
            return list(recs)
        return [r for r in recs if r.has_all(wanted)]
