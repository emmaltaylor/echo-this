"""The recommendation service (class diagram: RecommendationService; SRS FR-3 to FR-15, FR-22).

Pipeline for one submitted link:
  validate -> identify song -> find candidates -> exclude source & duplicates
  -> evaluate every match criterion -> keep songs with at least one tag
  -> rank -> filter by selected match types -> limit to the result setting.
"""

from __future__ import annotations

from typing import Iterable
from urllib.parse import urlparse

from backend.criteria.base import MatchCriterion
from backend.exceptions import ExternalServiceException, InvalidUrlException, UnsupportedServiceException
from backend.filtering import RecommendationFilter
from backend.models import MatchType, Recommendation, RecommendationResult, Song
from backend.providers.base import MusicDataProvider
from backend.ranking import Ranker
from backend.settings import ResultSettings


class RecommendationService:
    """Orchestrates providers, match criteria, ranking, filtering and limits.

    ``validator`` is optional. If given, it must have ``validate(url)`` and raise
    InvalidUrlException (or UnsupportedServiceException for an unsupported service) (this is the UrlValidator owned by Person A).
    Without one, a link is accepted only if the provider's ``supports`` says so.
    """

    def __init__(
        self,
        provider: MusicDataProvider,
        criteria: list[MatchCriterion],
        ranker: Ranker | None = None,
        recommendation_filter: RecommendationFilter | None = None,
        validator=None,
    ):
        if not criteria:
            raise ValueError("at least one MatchCriterion is required")
        self.provider = provider
        self.criteria = list(criteria)
        self.ranker = ranker or Ranker()
        self.filter = recommendation_filter or RecommendationFilter()
        self.validator = validator

    # ---- public API ----
    def recommend(
        self,
        url: str,
        selected_types: Iterable[MatchType] | None = None,
        limit: int | None = None,
    ) -> RecommendationResult:
        """Return ranked, filtered, limited recommendations for the song at ``url``.

        Raises InvalidUrlException, SongNotFoundException or ExternalServiceException
        when the song cannot be identified or no candidates can be retrieved. A failure
        in a single match criterion does NOT raise: that criterion is skipped and a
        warning is added to the result (SRS 5.1, 6.1, 6.2).
        ValueError is raised for an invalid ``limit`` (see ResultSettings).
        """
        settings = ResultSettings.from_value(limit)
        url = self._validate(url)

        source = self.provider.resolve_song(url)
        candidates = self._unique_candidates(source, self.provider.find_candidates(source))

        recs, warnings = self._tag_candidates(source, candidates)
        note = getattr(source, "identification_note", "")
        if note and note not in warnings:
            warnings.append(note)
        recs = [r for r in recs if r.match_count() > 0]
        recs = self.ranker.rank(recs)
        recs = self.filter.apply(recs, selected_types)
        recs = settings.apply(recs)
        return RecommendationResult(source=source, items=recs, warnings=warnings)

    # ---- steps ----
    def _validate(self, url: str) -> str:
        """Check the link. Malformed -> InvalidUrlException; unsupported service -> UnsupportedServiceException."""
        if not isinstance(url, str) or not url.strip():
            raise InvalidUrlException("empty url")
        url = url.strip()
        try:
            parts = urlparse(url)
        except ValueError:
            raise InvalidUrlException(f"not a valid url: {url}") from None
        if parts.scheme not in ("http", "https") or not parts.netloc:
            raise InvalidUrlException(f"not a valid url: {url}")
        if self.validator is not None:
            self.validator.validate(url)  # raises InvalidUrlException / UnsupportedServiceException
        elif not self.provider.supports(url):
            raise UnsupportedServiceException(f"unsupported url: {url}")
        return url

    @staticmethod
    def _unique_candidates(source: Song, candidates: list[Song]) -> list[Song]:
        """Drop the submitted song itself (FR-10) and duplicate candidates."""
        seen = {source.id}
        unique = []
        for song in candidates:
            if song.id not in seen:
                seen.add(song.id)
                unique.append(song)
        return unique

    def _tag_candidates(self, source: Song, candidates: list[Song]):
        recs = [Recommendation(song) for song in candidates]
        active = list(self.criteria)
        evaluated: set[MatchType] = set()
        failed: set[MatchType] = set()

        for rec in recs:
            for crit in list(active):
                try:
                    if not crit.can_evaluate(source, rec.song):
                        continue
                    evaluated.add(crit.type)
                    tag = crit.evaluate(source, rec.song)
                except ExternalServiceException:
                    # skip this criterion from now on; never guess (SRS 6.1)
                    failed.add(crit.type)
                    active.remove(crit)
                    continue
                if tag is not None:
                    rec.add_tag(tag)

        if failed:  # keep labels consistent: no half-evaluated criterion
            for rec in recs:
                rec.tags = {t for t in rec.tags if t.type not in failed}

        warnings = []
        for crit in self.criteria:
            if crit.type in failed:
                warnings.append(f"{crit.type.label} is unavailable right now because the music data could not be retrieved.")
            elif candidates and crit.type not in evaluated:
                warnings.append(f"{crit.type.label} could not be checked because the required data was not available.")
        return recs, warnings
