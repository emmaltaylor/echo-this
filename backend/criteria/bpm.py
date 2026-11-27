from __future__ import annotations

from backend.criteria.base import MatchCriterion
from backend.models import MatchTag, MatchType, Song

DEFAULT_TOLERANCE_BPM = 5


class BpmCriterion(MatchCriterion):
    """Match when the tempos are within +/- ``tolerance_bpm`` (inclusive). Team decision: 5."""

    def __init__(self, tolerance_bpm: int = DEFAULT_TOLERANCE_BPM):
        if tolerance_bpm < 0:
            raise ValueError("tolerance_bpm must not be negative")
        self.tolerance_bpm = tolerance_bpm

    @property
    def type(self) -> MatchType:
        return MatchType.BPM_MATCH

    def can_evaluate(self, source: Song, candidate: Song) -> bool:
        return source.has_bpm() and candidate.has_bpm()

    def evaluate(self, source: Song, candidate: Song) -> MatchTag | None:
        if source.id == candidate.id or not self.can_evaluate(source, candidate):
            return None
        if abs(source.bpm - candidate.bpm) > self.tolerance_bpm:
            return None
        return MatchTag(self.type, f"{candidate.bpm} BPM vs {source.bpm} BPM")
