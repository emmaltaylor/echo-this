from unittest.mock import Mock

import pytest

from backend.exceptions import (
    ExternalServiceException,
    SongNotFoundException,
    UnsupportedServiceException,
)
from backend.models import Song
from backend.providers.cross_resolver import CrossServiceSongResolver

URL = "https://open.spotify.com/track/5ChkMS8OtdzJeqyybCc9R5"
TRACK = {"id": 4603408, "isrc": "USSM19902991", "bpm": 117.1}
SONG = Song(
    "isrc:USSM19902991", "Billie Jean", "Michael Jackson", bpm=117.1
)


def setup_resolver():
    base, deezer, spotify = Mock(), Mock(), Mock()
    spotify.get_metadata.return_value = {
        "title": "Billie Jean",
        "artist": "Michael Jackson",
        "isrc": "USSM19902991",
        "source_url": URL,
    }
    deezer.search_tracks.return_value = [{"id": 4603408}]
    deezer.get_track.return_value = TRACK
    base.to_song.return_value = SONG
    return (
        CrossServiceSongResolver(base, deezer, spotify),
        base, deezer, spotify,
    )


def test_matches_recording_by_isrc_and_preserves_spotify_link():
    resolver, base, deezer, spotify = setup_resolver()
    song = resolver.resolve(URL)
    assert song.id == "isrc:USSM19902991"
    assert song.external_url == URL
    assert song.bpm == 117.1
    base.to_song.assert_called_once_with(TRACK)


def test_wrong_isrc_is_rejected():
    resolver, base, deezer, spotify = setup_resolver()
    deezer.get_track.return_value = {
        **TRACK, "isrc": "USAAA0000001"
    }
    with pytest.raises(SongNotFoundException):
        resolver.resolve(URL)
    base.to_song.assert_not_called()


def test_missing_spotify_isrc_does_not_guess():
    resolver, base, deezer, spotify = setup_resolver()
    spotify.get_metadata.return_value["isrc"] = None
    with pytest.raises(SongNotFoundException):
        resolver.resolve(URL)
    deezer.search_tracks.assert_not_called()


def test_empty_catalog_search():
    resolver, base, deezer, spotify = setup_resolver()
    deezer.search_tracks.return_value = []
    with pytest.raises(SongNotFoundException):
        resolver.resolve(URL)


@pytest.mark.parametrize("url, expected", [
    (URL, True),
    ("https://www.deezer.com/track/4603408", True),
    ("https://music.apple.com/us/song/example/123", False),
    ("https://example.com/track/123", False),
])
def test_supported_services(url, expected):
    resolver, base, deezer, spotify = setup_resolver()
    assert resolver.supports(url) is expected


def test_deezer_links_keep_existing_resolution():
    resolver, base, deezer, spotify = setup_resolver()
    base.resolve.return_value = SONG
    assert resolver.resolve(
        "https://www.deezer.com/track/4603408"
    ) == SONG
    spotify.get_metadata.assert_not_called()


def test_prefers_available_bpm_for_same_recording():
    resolver, base, deezer, spotify = setup_resolver()
    deezer.search_tracks.return_value = [{"id": 1}, {"id": 2}]
    deezer.get_track.side_effect = [
        {**TRACK, "id": 1, "bpm": None},
        {**TRACK, "id": 2},
    ]
    resolver.resolve(URL)
    base.to_song.assert_called_once_with({**TRACK, "id": 2})


def test_duplicate_catalog_ids_are_not_retrieved_twice():
    resolver, base, deezer, spotify = setup_resolver()
    deezer.search_tracks.return_value = [{"id": 1}, {"id": 1}]
    deezer.get_track.return_value = {
        **TRACK, "id": 1, "bpm": None
    }
    resolver.resolve(URL)
    deezer.get_track.assert_called_once_with("1")


def test_catalog_outage_is_reported():
    resolver, base, deezer, spotify = setup_resolver()
    deezer.get_track.side_effect = ExternalServiceException()
    with pytest.raises(ExternalServiceException):
        resolver.resolve(URL)


def test_spotify_is_optional_when_credentials_are_not_configured():
    resolver = CrossServiceSongResolver(Mock(), Mock())
    assert resolver.supports(URL) is False
    with pytest.raises(UnsupportedServiceException):
        resolver.resolve(URL)
