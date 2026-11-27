"""The MatchCriterion interface (class diagram: <<interface>> MatchCriterion).

Each criterion decides whether a candidate song matches the submitted song for
one reason. Adding a new match type means adding a new subclass (SRS 6.4).

Contract: ``evaluate`` returns a MatchTag only when the data needed for the
match exists AND supports it, otherwise None. It never guesses (SRS 6.1).
"""

from __future__ import annotations

from abc import ABC, abstractmethod

from backend.models import MatchTag, MatchType, Song


class MatchCriterion(ABC):
    @property
    @abstractmethod
    def type(self) -> MatchType:
        """The match type this criterion produces."""

    @abstractmethod
    def can_evaluate(self, source: Song, candidate: Song) -> bool:
        """True if the data needed for this criterion exists for both songs."""

    @abstractmethod
    def evaluate(self, source: Song, candidate: Song) -> MatchTag | None:
        """Return a MatchTag if the candidate matches the source, else None."""
