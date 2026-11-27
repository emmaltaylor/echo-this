from __future__ import annotations

from backend.criteria.base import MatchCriterion
from backend.models import MatchTag, MatchType, Song


def _norm(name: str) -> str:
    return " ".join(name.split()).casefold()


class ProducerCriterion(MatchCriterion):
    """Match when the two songs share at least one producer (FR-9).

    Names are compared ignoring case and extra whitespace.
    """

    @property
    def type(self) -> MatchType:
        return MatchType.PRODUCER_MATCH

    def can_evaluate(self, source: Song, candidate: Song) -> bool:
        return source.has_producer_info() and candidate.has_producer_info()

    def evaluate(self, source: Song, candidate: Song) -> MatchTag | None:
        if source.id == candidate.id or not self.can_evaluate(source, candidate):
            return None
        wanted = {_norm(p) for p in source.producers}
        shared = [p for p in candidate.producers if _norm(p) in wanted]
        if not shared:
            return None
        return MatchTag(self.type, "Shared producer: " + ", ".join(shared))
