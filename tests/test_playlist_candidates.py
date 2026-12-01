from unittest.mock import Mock

import pytest

from backend.criteria.playlist import PlaylistCriterion
from backend.exceptions import ExternalServiceException
from backend.models import Song
from backend.providers.live import LiveMusicProvider
from backend.providers.playlists import DeezerPlaylistLookup
from backend.service import RecommendationService

SOURCE = Song("isrc:USAAA0000001", "Source", "Original Artist")
TRACK = {
    "id": 42,
    "title": "Peer",
    "artist": {"name": "Different Artist"},
    "isrc": "USAAA0000002",
    "bpm": None,
}
PEER = Song("isrc:USAAA0000002", "Peer", "Different Artist")


def setup_provider():
    api, resolver, candidates = Mock(), Mock(), Mock()
    reference = {
        "id": 1,
        "title": SOURCE.title,
        "artist": {"name": SOURCE.artist},
        "isrc": "USAAA0000001",
    }
    api.search_playlists.return_value = [{"id": 1}]
    api.get_playlist_tracks.return_value = {
        "data": [reference, TRACK, TRACK]
    }
    api.get_track.side_effect = (
        lambda identifier: {1: reference, 42: TRACK}[int(identifier)]
    )
    resolver.resolve.return_value = SOURCE
    resolver.to_song.return_value = PEER
    candidates.get_similar.return_value = []
    lookup = DeezerPlaylistLookup(api)
    provider = LiveMusicProvider(
        resolver, api, candidates, playlists=lookup
    )
    return provider, api, resolver, candidates, lookup


def test_other_artist_is_recommended_from_verified_playlist():
    provider, api, resolver, candidates, lookup = setup_provider()
    service = RecommendationService(provider, [PlaylistCriterion(provider)])
    result = service.recommend("https://www.deezer.com/track/1")

    assert [item.song for item in result.items] == [PEER]
    assert {tag.label for tag in result.items[0].tags} == {"Playlist Match"}
    api.search_playlists.assert_called_once()
    api.get_playlist_tracks.assert_called_once()
    assert api.get_track.call_count == 2
    resolver.to_song.assert_called_once_with(TRACK)


def test_playlist_candidates_survive_artist_service_failure():
    provider, api, resolver, candidates, lookup = setup_provider()
    candidates.get_similar.side_effect = ExternalServiceException()
    assert provider.find_candidates(SOURCE) == [PEER]


def test_unverified_playlist_cannot_supply_candidates():
    provider, api, resolver, candidates, lookup = setup_provider()
    api.get_playlist_tracks.return_value = {"data": [TRACK]}
    assert provider.find_candidates(SOURCE) == []
    resolver.to_song.assert_not_called()


def test_cached_playlist_tracks_are_defensive_copies():
    provider, api, resolver, candidates, lookup = setup_provider()
    tracks = lookup.get_tracks(SOURCE)
    tracks[0]["artist"]["name"] = "Changed"

    assert lookup.get_tracks(SOURCE)[0]["artist"]["name"] == "Different Artist"
    assert lookup.get_peers(SOURCE) == {PEER.id}
    api.search_playlists.assert_called_once()


def test_failed_playlist_scan_is_not_cached():
    provider, api, resolver, candidates, lookup = setup_provider()
    api.search_playlists.side_effect = [
        ExternalServiceException(), [{"id": 1}]
    ]
    with pytest.raises(ExternalServiceException):
        lookup.get_tracks(SOURCE)
    assert lookup.get_peers(SOURCE) == {PEER.id}


def test_duplicate_artist_and_playlist_candidate_is_enriched_once():
    provider, api, resolver, candidates, lookup = setup_provider()
    candidates.get_similar.return_value = [
        {"name": PEER.title, "artist": {"name": PEER.artist}}
    ]
    api.search_tracks.return_value = [TRACK]

    assert provider.find_candidates(SOURCE) == [PEER]
    resolver.to_song.assert_called_once()
