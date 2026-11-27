import pytest

from backend.exceptions import InvalidUrlException, SongNotFoundException
from backend.providers import MusicDataProvider
from backend.providers.demo import DEMO_SONGS, PREFIX, DemoProvider


@pytest.fixture
def demo():
    return DemoProvider()


def test_is_a_provider(demo):
    assert isinstance(demo, MusicDataProvider)


def test_supports_only_demo_links(demo):
    assert demo.supports(PREFIX + "neon-skyline")
    assert not demo.supports("https://open.spotify.com/track/abc")


def test_resolve_unsupported_raises_invalid_url(demo):
    with pytest.raises(InvalidUrlException):
        demo.resolve_song("https://open.spotify.com/track/abc")


def test_resolve_unknown_raises_not_found(demo):
    with pytest.raises(SongNotFoundException):
        demo.resolve_song(PREFIX + "nope")


def test_trailing_slash_is_accepted(demo):
    assert demo.resolve_song(PREFIX + "afterglow/").id == "afterglow"


def test_candidates_exclude_source_and_cover_the_rest(demo):
    src = demo.resolve_song(PREFIX + "neon-skyline")
    ids = {s.id for s in demo.find_candidates(src)}
    assert src.id not in ids and len(ids) == len(DEMO_SONGS) - 1


def test_playlist_peers(demo):
    ember = demo.resolve_song(PREFIX + "ember")
    assert demo.get_playlist_peers(ember) == {"long-way-home", "slow-tide"}


def test_song_in_no_playlist_has_no_peers(demo):
    assert demo.get_playlist_peers(demo.resolve_song(PREFIX + "static-bloom")) == set()


def test_catalog_has_unique_ids_and_links():
    assert len({s.id for s in DEMO_SONGS}) == len(DEMO_SONGS)
    assert all(s.external_url == PREFIX + s.id for s in DEMO_SONGS)
