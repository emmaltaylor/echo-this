import pytest

from backend.exceptions import ExternalServiceException, InvalidUrlException, SongNotFoundException
from backend.providers import MusicDataProvider
from tests import sample_data as d
from tests.fakes import FakeProvider

URL = "https://music.example.test/track/s0"


def test_is_a_music_data_provider(provider):
    assert isinstance(provider, MusicDataProvider)


def test_supports_and_resolve(provider):
    assert provider.supports(URL)
    assert not provider.supports("https://nope.test/x")
    assert provider.resolve_song(URL) == d.SOURCE


def test_resolve_unsupported_url_raises(provider):
    with pytest.raises(InvalidUrlException):
        provider.resolve_song("https://nope.test/x")


def test_resolve_unknown_song_raises(provider):
    with pytest.raises(SongNotFoundException):
        provider.resolve_song("https://music.example.test/track/missing")


def test_candidates_exclude_source(provider):
    ids = {s.id for s in provider.find_candidates(d.SOURCE)}
    assert d.SOURCE.id not in ids
    assert len(ids) == len(d.ALL_CANDIDATES)


def test_playlist_peers(provider):
    assert provider.get_playlist_peers(d.SOURCE) == {"c_playlist", "c_all"}
    assert provider.get_playlist_peers(d.C_NO_DATA) == set()


def test_outage_simulation():
    prov = FakeProvider([d.SOURCE], urls=d.URLS, fail=True)
    for call in (lambda: prov.resolve_song(URL), lambda: prov.find_candidates(d.SOURCE),
                 lambda: prov.get_playlist_peers(d.SOURCE)):
        with pytest.raises(ExternalServiceException):
            call()
