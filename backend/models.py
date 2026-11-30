"""Domain model for Echo This (see class diagram, 'Domain model' group)."""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum


class MatchType(str, Enum):
    """The supported reasons a song can be recommended (SRS 1.4)."""

    PRODUCER_MATCH = "PRODUCER_MATCH"
    BPM_MATCH = "BPM_MATCH"
    PLAYLIST_MATCH = "PLAYLIST_MATCH"

    @property
    def label(self) -> str:
        """Human-readable label shown on a match tag, e.g. 'Producer Match'."""
        return {
            MatchType.PRODUCER_MATCH: "Producer Match",
            MatchType.BPM_MATCH: "BPM Match",
            MatchType.PLAYLIST_MATCH: "Playlist Match",
        }[self]


@dataclass(frozen=True)
class Song:
    """A song submitted by the user or recommended by the app.

    ``bpm`` is None when unknown. Adapters must convert 'missing' values
    (such as a 0 from an API) to None, so a match is never claimed without
    data (SRS 6.1). ``producers`` is empty when producer data is unavailable.
    """

    id: str
    title: str
    artist: str
    bpm: float | None = None
    producers: tuple[str, ...] = ()
    external_url: str = ""

    def __post_init__(self):
        if not self.id:
            raise ValueError("Song.id must not be empty")
        if not self.title:
            raise ValueError("Song.title must not be empty")
        if self.bpm is not None and self.bpm <= 0:
            raise ValueError("Song.bpm must be positive, or None when unknown")
        # accept lists from callers but store an immutable tuple
        object.__setattr__(self, "producers", tuple(self.producers))

    def has_bpm(self) -> bool:
        return self.bpm is not None

    def has_producer_info(self) -> bool:
        return len(self.producers) > 0


@dataclass(frozen=True)
class MatchTag:
    """A label explaining why a song was recommended (e.g. 'Producer Match')."""

    type: MatchType
    explanation: str = ""

    @property
    def label(self) -> str:
        return self.type.label


@dataclass
class Recommendation:
    """A recommended song together with the match tags it earned."""

    song: Song
    tags: set[MatchTag] = field(default_factory=set)

    def add_tag(self, tag: MatchTag) -> None:
        self.tags.add(tag)

    def match_types(self) -> set[MatchType]:
        return {tag.type for tag in self.tags}

    def match_count(self) -> int:
        """Number of distinct match types satisfied (used for ranking, FR-14)."""
        return len(self.match_types())

    def has_all(self, selected: set[MatchType] | frozenset[MatchType]) -> bool:
        """True if this recommendation satisfies every selected type (AND filter, FR-18)."""
        return set(selected) <= self.match_types()


@dataclass
class RecommendationResult:
    """Everything returned for one submitted song."""

    source: Song
    items: list[Recommendation] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)

    def is_empty(self) -> bool:
        return len(self.items) == 0
