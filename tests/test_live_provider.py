from unittest.mock import Mock

import pytest

from backend.exceptions import ExternalServiceException
from backend.models import Song
from backend.providers.live import LiveMusicProvider

SOURCE = Song(
    "isrc:SOURCE", "Billie Jean", "Michael Jackson", bpm=117.1
)
RELATED = {
    "name": "Beat It",
    "artist": {"name": "Michael Jackson"},
}
TRACK = {
    "id": 42,
    "title": "Beat It",
    "artist": {"name": "Michael Jackson"},
    "bpm": 138.0,
}
SONG = Song(
    "isrc:CANDIDATE", "Beat It", "Michael Jackson", bpm=138.0
)


def setup_provider():
    resolver, deezer, lastfm = Mock(), Mock(), Mock()
    resolver.resolve.return_value = SOURCE
    resolver.supports.side_effect = lambda url: url.startswith("https://www.deezer.com/track/")
    resolver.to_song.return_value = SONG
    deezer.search_tracks.return_value = [TRACK]
    deezer.get_track.return_value = TRACK
    lastfm.get_similar.return_value = [RELATED]
    return (
        LiveMusicProvider(resolver, deezer, lastfm),
        resolver, deezer, lastfm,
    )


def test_resolves_source_and_enriches_candidates():
    provider, resolver, deezer, lastfm = setup_provider()
    assert provider.resolve_song(
        "https://www.deezer.com/track/1"
    ) == SOURCE
    assert provider.find_candidates(SOURCE) == [SONG]
    lastfm.get_similar.assert_called_once_with(
        "Billie Jean", "Michael Jackson", 20
    )
    resolver.to_song.assert_called_once_with(TRACK)


@pytest.mark.parametrize("url, expected", [
    ("https://www.deezer.com/track/4603408", True),
    ("https://youtu.be/abcdefghijk", False),
    ("https://example.com/track/1", False),
    ("bad link", False),
])
def test_supported_link_scope(url, expected):
    provider, resolver, deezer, lastfm = setup_provider()
    assert provider.supports(url) is expected


def test_excludes_source_and_duplicate_recordings():
    provider, resolver, deezer, lastfm = setup_provider()
    lastfm.get_similar.return_value = [RELATED, RELATED, RELATED]
    resolver.to_song.side_effect = [SOURCE, SONG, SONG]
    assert provider.find_candidates(SOURCE) == [SONG]


def test_rejects_wrong_artist():
    provider, resolver, deezer, lastfm = setup_provider()
    deezer.search_tracks.return_value = [
        {**TRACK, "artist": {"name": "Cover Artist"}}
    ]
    assert provider.find_candidates(SOURCE) == []
    deezer.get_track.assert_not_called()


def test_rejects_different_version_title():
    provider, resolver, deezer, lastfm = setup_provider()
    deezer.search_tracks.return_value = [
        {**TRACK, "title": "Beat It (Live)"}
    ]
    assert provider.find_candidates(SOURCE) == []


def test_empty_related_results():
    provider, resolver, deezer, lastfm = setup_provider()
    lastfm.get_similar.return_value = []
    assert provider.find_candidates(SOURCE) == []


def test_partial_candidate_failure_keeps_other_songs():
    provider, resolver, deezer, lastfm = setup_provider()
    lastfm.get_similar.return_value = [RELATED, RELATED]
    deezer.search_tracks.side_effect = [
        ExternalServiceException(), [TRACK]
    ]
    assert provider.find_candidates(SOURCE) == [SONG]


def test_total_metadata_failure_is_reported():
    provider, resolver, deezer, lastfm = setup_provider()
    deezer.search_tracks.side_effect = ExternalServiceException()
    with pytest.raises(ExternalServiceException):
        provider.find_candidates(SOURCE)


def test_does_not_invent_playlist_membership():
    provider, resolver, deezer, lastfm = setup_provider()
    assert provider.get_playlist_peers(SOURCE) == set()


def test_playlist_membership_comes_from_lookup():
    provider, resolver, deezer, lastfm = setup_provider()
    provider.playlists = Mock()
    provider.playlists.get_peers.return_value = {SONG.id}
    assert provider.get_playlist_peers(SOURCE) == {SONG.id}
    provider.playlists.get_peers.assert_called_once_with(SOURCE)


def test_playlist_failure_propagates_for_service_warning():
    provider, resolver, deezer, lastfm = setup_provider()
    provider.playlists = Mock()
    provider.playlists.get_peers.side_effect = ExternalServiceException()
    with pytest.raises(ExternalServiceException):
        provider.get_playlist_peers(SOURCE)
