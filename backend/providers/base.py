"""The music data provider interface (class diagram: <<interface>> MusicDataProvider).

All external music-service access goes through this interface, so a service can
be swapped without touching the rest of the app (SRS 6.4). Implementations must
raise the exceptions from ``backend.exceptions`` rather than leaking library errors.
"""

from __future__ import annotations

from abc import ABC, abstractmethod

from backend.models import Song


class MusicDataProvider(ABC):
    @abstractmethod
    def supports(self, url: str) -> bool:
        """True if this provider can handle the given song URL."""

    @abstractmethod
    def resolve_song(self, url: str) -> Song:
        """Identify the song behind a URL (FR-4).

        Raises InvalidUrlException, SongNotFoundException or ExternalServiceException.
        """

    @abstractmethod
    def find_candidates(self, source: Song) -> list[Song]:
        """Return songs possibly related to ``source`` (FR-7).

        Raises ExternalServiceException if retrieval fails.
        """

    @abstractmethod
    def get_playlist_peers(self, song: Song) -> set[str]:
        """Return ids of songs that appear in the same playlist(s) as ``song``.

        Returns an empty set when no playlist data is available.
        """
