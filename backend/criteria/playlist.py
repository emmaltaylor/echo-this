from __future__ import annotations

from backend.criteria.base import MatchCriterion
from backend.models import MatchTag, MatchType, Song
from backend.providers.base import MusicDataProvider


class PlaylistCriterion(MatchCriterion):
    """Match when the candidate appears in a playlist that also contains the source song.

    Playlist data comes from the provider (``get_playlist_peers``). With no
    playlist data for the source song, this criterion cannot be evaluated.
    """

    def __init__(self, provider: MusicDataProvider):
        self.provider = provider

    @property
    def type(self) -> MatchType:
        return MatchType.PLAYLIST_MATCH

    def can_evaluate(self, source: Song, candidate: Song) -> bool:
        return len(self.provider.get_playlist_peers(source)) > 0

    def evaluate(self, source: Song, candidate: Song) -> MatchTag | None:
        if source.id == candidate.id:
            return None
        peers = self.provider.get_playlist_peers(source)
        if candidate.id not in peers:
            return None
        return MatchTag(self.type, f"Appears in the same playlist as \u201c{source.title}\u201d")
