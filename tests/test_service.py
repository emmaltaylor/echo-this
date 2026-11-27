import pytest

from backend.criteria import BpmCriterion, PlaylistCriterion, ProducerCriterion
from backend.exceptions import ExternalServiceException, InvalidUrlException, SongNotFoundException
from backend.models import MatchType as M, Song
from backend.service import RecommendationService
from tests import sample_data as d
from tests.fakes import FakeProvider

URL = "https://music.example.test/track/s0"
MISSING = "https://music.example.test/track/missing"


def titles(result):
    return [r.song.title for r in result.items]


def make_service(provider):
    return RecommendationService(provider, [ProducerCriterion(), BpmCriterion(), PlaylistCriterion(provider)])


# ---- the main pipeline ----
def test_ranked_by_tag_count_then_alphabetical(service):
    result = service.recommend(URL)
    assert result.source == d.SOURCE
    assert titles(result) == ["Juniper", "Amber Lights", "Blue Hour", "Daybreak", "Evergreen", "Harbor Lights"]
    assert result.items[0].match_count() == 3
    assert result.warnings == []


def test_songs_with_no_match_are_not_recommended(service):
    ids = {r.song.id for r in service.recommend(URL).items}
    assert not ids & {"c_other", "c_bpm_126", "c_bpm_114", "c_other_pl", "c_nodata"}


def test_each_item_carries_its_tags(service):
    by_id = {r.song.id: r for r in service.recommend(URL).items}
    assert by_id["c_all"].match_types() == {M.PRODUCER_MATCH, M.BPM_MATCH, M.PLAYLIST_MATCH}
    assert by_id["c_playlist"].match_types() == {M.PLAYLIST_MATCH}
    assert by_id["c_bpm_125"].match_types() == {M.BPM_MATCH}


def test_source_song_is_never_recommended_even_if_provider_returns_it(provider):
    class Leaky(FakeProvider):
        def find_candidates(self, source):
            return [source, *super().find_candidates(source)]

    leaky = Leaky([d.SOURCE, *d.ALL_CANDIDATES], playlists=d.PLAYLISTS, urls=d.URLS)
    result = make_service(leaky).recommend(URL)
    assert d.SOURCE.id not in {r.song.id for r in result.items}


def test_duplicate_candidates_appear_once():
    class Dupes(FakeProvider):
        def find_candidates(self, source):
            found = super().find_candidates(source)
            return found + found

    prov = Dupes([d.SOURCE, *d.ALL_CANDIDATES], playlists=d.PLAYLISTS, urls=d.URLS)
    ids = [r.song.id for r in make_service(prov).recommend(URL).items]
    assert len(ids) == len(set(ids)) == 6


# ---- filtering ----
def test_filter_single_type(service):
    assert titles(service.recommend(URL, selected_types={M.PLAYLIST_MATCH})) == ["Juniper", "Harbor Lights"]


def test_filter_multiple_types_is_and(service):
    assert titles(service.recommend(URL, selected_types={M.BPM_MATCH, M.PRODUCER_MATCH})) == ["Juniper"]


def test_filter_with_no_matches_returns_empty_result_without_error(provider):
    only_producer = FakeProvider([d.SOURCE, d.C_PRODUCER], urls=d.URLS)
    result = make_service(only_producer).recommend(URL, selected_types={M.BPM_MATCH})
    assert result.is_empty()


def test_clearing_filters_returns_full_list(service):
    full = titles(service.recommend(URL))
    assert titles(service.recommend(URL, selected_types=set())) == full
    assert titles(service.recommend(URL, selected_types=None)) == full


# ---- result settings ----
@pytest.fixture
def big_service():
    songs = [Song(f"c{i:03d}", f"Track {i:03d}", "x", bpm=120) for i in range(100)]
    prov = FakeProvider([d.SOURCE, *songs], urls=d.URLS)
    return RecommendationService(prov, [BpmCriterion()])


def test_default_limit_is_20(big_service):
    assert len(big_service.recommend(URL).items) == 20


def test_custom_limit(big_service):
    assert len(big_service.recommend(URL, limit=5).items) == 5
    assert len(big_service.recommend(URL, limit=80).items) == 80


def test_limit_above_80_is_capped(big_service):
    assert len(big_service.recommend(URL, limit=500).items) == 80


@pytest.mark.parametrize("bad", [0, -1, 1.5, "20"])
def test_invalid_limit_raises(big_service, bad):
    with pytest.raises(ValueError):
        big_service.recommend(URL, limit=bad)


def test_limit_keeps_the_best_ranked_items(service):
    assert titles(service.recommend(URL, limit=2)) == ["Juniper", "Amber Lights"]


def test_limit_applies_after_filtering(service):
    assert titles(service.recommend(URL, selected_types={M.BPM_MATCH}, limit=2)) == ["Juniper", "Daybreak"]


# ---- errors ----
@pytest.mark.parametrize("bad", ["", "   ", "https://nope.test/x"])
def test_invalid_or_unsupported_url(service, bad):
    with pytest.raises(InvalidUrlException):
        service.recommend(bad)


def test_unknown_song(service):
    with pytest.raises(SongNotFoundException):
        service.recommend(MISSING)


@pytest.mark.parametrize("method", ["resolve_song", "find_candidates"])
def test_outage_while_identifying_or_finding_candidates_raises(method):
    prov = FakeProvider([d.SOURCE, *d.ALL_CANDIDATES], urls=d.URLS, fail_on={method})
    with pytest.raises(ExternalServiceException):
        make_service(prov).recommend(URL)


def test_whitespace_around_url_is_ignored(service):
    assert service.recommend("  " + URL + "\n").source == d.SOURCE


# ---- partial data / failures become warnings, never false matches ----
def test_playlist_outage_skips_that_criterion_with_a_warning():
    prov = FakeProvider([d.SOURCE, *d.ALL_CANDIDATES], playlists=d.PLAYLISTS, urls=d.URLS,
                        fail_on={"get_playlist_peers"})
    result = make_service(prov).recommend(URL)
    assert any("Playlist Match" in w for w in result.warnings)
    assert all(M.PLAYLIST_MATCH not in r.match_types() for r in result.items)
    assert "Harbor Lights" not in titles(result)  # was only a playlist match
    assert "Juniper" in titles(result)  # still matched by producer and BPM


def test_missing_source_bpm_warns_and_bpm_never_matches():
    src = Song("s0", "Midnight Drive", "The Echoes", producers=("Pat Lee",))
    prov = FakeProvider([src, *d.ALL_CANDIDATES], urls=d.URLS)
    result = make_service(prov).recommend(URL)
    assert any("BPM Match" in w for w in result.warnings)
    assert all(M.BPM_MATCH not in r.match_types() for r in result.items)
    assert titles(result) == ["Amber Lights", "Blue Hour", "Juniper"]  # producer matches only


def test_no_candidates_gives_empty_result_without_warnings():
    prov = FakeProvider([d.SOURCE], urls=d.URLS)
    result = make_service(prov).recommend(URL)
    assert result.is_empty() and result.warnings == []


# ---- construction and validator hook ----
def test_requires_at_least_one_criterion(provider):
    with pytest.raises(ValueError):
        RecommendationService(provider, [])


def test_custom_validator_is_used_instead_of_provider_supports(provider):
    calls = []

    class V:
        def validate(self, url):
            calls.append(url)

    svc = RecommendationService(provider, [BpmCriterion()], validator=V())
    svc.recommend(URL)
    assert calls == [URL]


def test_custom_validator_can_reject(provider):
    class V:
        def validate(self, url):
            raise InvalidUrlException("nope")

    with pytest.raises(InvalidUrlException):
        RecommendationService(provider, [BpmCriterion()], validator=V()).recommend(URL)
