from unittest.mock import Mock

import pytest

from backend.exceptions import ExternalServiceException
from backend.models import Song
from backend.providers.cached import CachedMusicProvider

SOURCE = Song("source", "Source", "Artist")
CANDIDATE = Song("candidate", "Candidate", "Artist")


def setup_cache(**kwargs):
    raw = Mock()
    raw.resolve_song.return_value = SOURCE
    raw.find_candidates.return_value = [CANDIDATE]
    raw.get_playlist_peers.return_value = {"peer"}
    return raw, CachedMusicProvider(raw, **kwargs)


def test_repeated_song_lookup_is_cached():
    raw, cache = setup_cache()
    assert cache.resolve_song("https://example.test/song") == SOURCE
    assert cache.resolve_song("https://example.test/song") == SOURCE
    raw.resolve_song.assert_called_once()


def test_empty_results_are_cached():
    raw, cache = setup_cache()
    raw.find_candidates.return_value = []
    assert cache.find_candidates(SOURCE) == []
    assert cache.find_candidates(SOURCE) == []
    raw.find_candidates.assert_called_once()


def test_candidate_list_cannot_mutate_cache():
    raw, cache = setup_cache()
    cache.find_candidates(SOURCE).clear()
    assert cache.find_candidates(SOURCE) == [CANDIDATE]
    raw.find_candidates.assert_called_once()


def test_playlist_set_cannot_mutate_cache():
    raw, cache = setup_cache()
    cache.get_playlist_peers(SOURCE).clear()
    assert cache.get_playlist_peers(SOURCE) == {"peer"}
    raw.get_playlist_peers.assert_called_once()


def test_expired_results_are_retrieved_again():
    now = [0]
    raw, cache = setup_cache(ttl=10, clock=lambda: now[0])
    cache.find_candidates(SOURCE)
    now[0] = 10
    cache.find_candidates(SOURCE)
    assert raw.find_candidates.call_count == 2


def test_cache_has_bounded_capacity():
    raw, cache = setup_cache(max_entries=1)
    cache.resolve_song("https://example.test/one")
    cache.resolve_song("https://example.test/two")
    cache.resolve_song("https://example.test/one")
    assert raw.resolve_song.call_count == 3


def test_failures_are_not_cached():
    raw, cache = setup_cache()
    raw.find_candidates.side_effect = [
        ExternalServiceException(), [CANDIDATE]
    ]
    with pytest.raises(ExternalServiceException):
        cache.find_candidates(SOURCE)
    assert cache.find_candidates(SOURCE) == [CANDIDATE]
    assert raw.find_candidates.call_count == 2


def test_different_sources_have_separate_entries():
    raw, cache = setup_cache()
    cache.find_candidates(SOURCE)
    cache.find_candidates(CANDIDATE)
    assert raw.find_candidates.call_count == 2


def test_unavailable_producers_have_short_cache_lifetime():
    now = [0]
    raw, cache = setup_cache(ttl=900, clock=lambda: now[0])
    cache.resolve_song("https://example.test/song")
    now[0] = 14
    cache.resolve_song("https://example.test/song")
    assert raw.resolve_song.call_count == 1
    now[0] = 15
    cache.resolve_song("https://example.test/song")
    assert raw.resolve_song.call_count == 2
