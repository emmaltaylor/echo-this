from unittest.mock import Mock

import pytest

from backend.exceptions import (
    ExternalServiceException,
    InvalidUrlException,
    UnsupportedServiceException,
)
from backend.providers.resolver import DeezerSongResolver


def track(track_id=4603408, isrc="USSM19902991"):
    return {
        "id": track_id,
        "title": "Billie Jean",
        "artist": {"name": "Michael Jackson"},
        "isrc": isrc,
        "bpm": 117.1,
        "link": f"https://www.deezer.com/track/{track_id}",
    }


def setup_resolver():
    deezer = Mock()
    deezer.get_track.return_value = track()
    musicbrainz = Mock()
    musicbrainz.get_producers.return_value = (
        "Michael Jackson", "Quincy Jones"
    )
    return DeezerSongResolver(deezer, musicbrainz), deezer, musicbrainz


def test_identifies_and_enriches_song():
    resolver, deezer, musicbrainz = setup_resolver()
    song = resolver.resolve(
        "https://www.deezer.com/en/track/4603408?utm_source=test"
    )

    deezer.get_track.assert_called_once_with("4603408")
    musicbrainz.get_producers.assert_called_once_with("USSM19902991")
    assert song.id == "isrc:USSM19902991"
    assert song.title == "Billie Jean"
    assert song.artist == "Michael Jackson"
    assert song.bpm == 117.1
    assert song.producers == ("Michael Jackson", "Quincy Jones")
    assert song.external_url == "https://www.deezer.com/track/4603408"


def test_same_recording_across_albums_has_same_identity():
    resolver, deezer, musicbrainz = setup_resolver()
    first = resolver.to_song(track(4603408))
    second = resolver.to_song(track(555641))

    assert first.id == second.id
    assert first.external_url != second.external_url


@pytest.mark.parametrize("isrc", [None, "", "bad"])
def test_missing_identifier_does_not_guess_producers(isrc):
    resolver, deezer, musicbrainz = setup_resolver()
    song = resolver.to_song(track(isrc=isrc))

    assert song.id == "deezer:4603408"
    assert song.producers == ()
    musicbrainz.get_producers.assert_not_called()


def test_producer_outage_preserves_song_and_bpm():
    resolver, deezer, musicbrainz = setup_resolver()
    musicbrainz.get_producers.side_effect = ExternalServiceException()
    song = resolver.resolve("https://www.deezer.com/track/4603408")

    assert song.producers == ()
    assert song.bpm == 117.1
    assert song.title == "Billie Jean"


@pytest.mark.parametrize("url", [
    "https://open.spotify.com/track/0123456789ABCDEFGHIJKL",
    "https://youtu.be/abcdefghijk",
    "https://music.apple.com/us/song/example/123",
])
def test_other_services_require_their_own_resolution(url):
    resolver, deezer, musicbrainz = setup_resolver()

    with pytest.raises(UnsupportedServiceException):
        resolver.resolve(url)
    deezer.get_track.assert_not_called()


def test_invalid_link_does_not_call_api():
    resolver, deezer, musicbrainz = setup_resolver()

    with pytest.raises(InvalidUrlException):
        resolver.resolve("not a link")
    deezer.get_track.assert_not_called()
