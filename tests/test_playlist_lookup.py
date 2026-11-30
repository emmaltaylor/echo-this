from unittest.mock import Mock

import pytest

from backend.exceptions import ExternalServiceException, SongNotFoundException
from backend.models import Song
from backend.providers.playlists import DeezerPlaylistLookup

SOURCE = Song(
    "isrc:USSM19902991", "Billie Jean", "Michael Jackson",
    external_url="https://www.deezer.com/track/4603408",
)
REFERENCE = {
    "id": 831313, "title": "Billie Jean",
    "artist": {"name": "Michael Jackson"},
}
PEER = {
    "id": 42, "title": "Thriller",
    "artist": {"name": "Michael Jackson"},
}


def setup_lookup(**kwargs):
    api = Mock()
    api.search_playlists.return_value = [{"id": 123}]
    api.get_playlist_tracks.return_value = {"data": [REFERENCE, PEER]}
    records = {
        "831313": {**REFERENCE, "isrc": "USSM19902991"},
        "42": {**PEER, "isrc": "USAAA0000001"},
        "43": {**PEER, "id": 43, "isrc": "USAAA0000001"},
    }
    api.get_track.side_effect = lambda identifier: records[str(identifier)]
    return api, DeezerPlaylistLookup(api, **kwargs)


def test_verifies_source_across_album_ids():
    api, lookup = setup_lookup()
    assert lookup.get_peers(SOURCE) == {"isrc:USAAA0000001"}
    api.get_track.assert_any_call("831313")


def test_playlist_name_alone_does_not_prove_membership():
    api, lookup = setup_lookup()
    api.get_playlist_tracks.return_value = {"data": [PEER]}
    assert lookup.get_peers(SOURCE) == set()
    api.get_track.assert_not_called()


def test_same_names_with_different_isrc_do_not_prove_membership():
    api, lookup = setup_lookup()
    api.get_track.side_effect = lambda identifier: {
        **REFERENCE, "isrc": "USBBB0000001"
    }
    assert lookup.get_peers(SOURCE) == set()


def test_peer_recordings_are_deduplicated_by_isrc():
    api, lookup = setup_lookup()
    api.get_playlist_tracks.return_value = {
        "data": [REFERENCE, PEER, {**PEER, "id": 43}]
    }
    assert lookup.get_peers(SOURCE) == {"isrc:USAAA0000001"}


def test_reads_second_page_before_deciding_membership():
    api, lookup = setup_lookup()
    api.get_playlist_tracks.side_effect = [
        {"data": [PEER], "next": "unused-next-url"},
        {"data": [REFERENCE]},
    ]
    assert lookup.get_peers(SOURCE) == {"isrc:USAAA0000001"}
    assert [
        call.kwargs["index"]
        for call in api.get_playlist_tracks.call_args_list
    ] == [0, 100]


def test_page_scan_is_bounded():
    api, lookup = setup_lookup(max_pages=2)
    api.get_playlist_tracks.return_value = {
        "data": [PEER], "next": "more"
    }
    assert lookup.get_peers(SOURCE) == set()
    assert api.get_playlist_tracks.call_count == 2


def test_peer_detail_requests_are_bounded():
    api, lookup = setup_lookup(max_peers=1)
    api.get_playlist_tracks.return_value = {
        "data": [REFERENCE, PEER, {**PEER, "id": 43}]
    }
    assert lookup.get_peers(SOURCE) == {"isrc:USAAA0000001"}
    assert api.get_track.call_count == 2


def test_service_failures_propagate_for_warning_handling():
    api, lookup = setup_lookup()
    api.get_playlist_tracks.side_effect = ExternalServiceException()
    with pytest.raises(ExternalServiceException):
        lookup.get_peers(SOURCE)


def test_missing_peer_metadata_does_not_create_a_match():
    api, lookup = setup_lookup()

    def details(identifier):
        if identifier == "831313":
            return {**REFERENCE, "isrc": "USSM19902991"}
        raise SongNotFoundException()

    api.get_track.side_effect = details
    assert lookup.get_peers(SOURCE) == set()
