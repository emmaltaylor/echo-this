"""Extra unit tests for edge cases in the recommendation service."""

import pytest

from backend.criteria import BpmCriterion, PlaylistCriterion, ProducerCriterion
from backend.criteria.base import MatchCriterion
from backend.exceptions import ExternalServiceException, InvalidUrlException
from backend.filtering import RecommendationFilter
from backend.models import MatchTag, MatchType as M, Song
from backend.ranking import Ranker
from backend.service import RecommendationService
from tests import sample_data as d
from tests.fakes import FakeProvider

URL = "https://music.example.test/track/s0"


class FlakyCriterion(MatchCriterion):
    """Tags every song as a playlist match, then starts failing after ``ok_calls`` evaluations."""

    def __init__(self, ok_calls):
        self.ok_calls, self.calls = ok_calls, 0

    @property
    def type(self):
        return M.PLAYLIST_MATCH

    def can_evaluate(self, source, candidate):
        return True

    def evaluate(self, source, candidate):
        self.calls += 1
        if self.calls > self.ok_calls:
            raise ExternalServiceException("went down mid-way")
        return MatchTag(self.type, "flaky")


class CrashingCriterion(FlakyCriterion):
    def evaluate(self, source, candidate):
        raise RuntimeError("programming error")


def provider_with(*songs):
    return FakeProvider([d.SOURCE, *songs], urls=d.URLS)


def test_criterion_failing_midway_leaves_no_partial_tags():
    songs = [Song(f"a{i}", f"A{i}", "x", bpm=120) for i in range(3)] + \
            [Song(f"b{i}", f"B{i}", "x", bpm=200) for i in range(3)]
    flaky = FlakyCriterion(ok_calls=2)
    result = RecommendationService(provider_with(*songs), [BpmCriterion(), flaky]).recommend(URL)
    assert all(M.PLAYLIST_MATCH not in r.match_types() for r in result.items)  # consistent: none, not "some"
    assert [r.song.id for r in result.items] == ["a0", "a1", "a2"]            # only BPM matches remain
    assert any("Playlist Match is unavailable" in w for w in result.warnings)


def test_failed_criterion_is_not_called_again_after_failing():
    songs = [Song(f"s{i}", f"S{i}", "x", bpm=120) for i in range(10)]
    flaky = FlakyCriterion(ok_calls=1)
    RecommendationService(provider_with(*songs), [BpmCriterion(), flaky]).recommend(URL)
    assert flaky.calls == 2  # 1 success + the 1 failure, then skipped


def test_non_external_errors_are_not_swallowed():
    songs = [Song("a", "A", "x", bpm=120)]
    with pytest.raises(RuntimeError):
        RecommendationService(provider_with(*songs), [CrashingCriterion(0)]).recommend(URL)


def test_warnings_follow_criteria_order_and_appear_once():
    src = Song("s0", "S", "x")  # no bpm, no producers
    prov = FakeProvider([src, Song("a", "A", "x"), Song("b", "B", "x")], urls=d.URLS)
    result = RecommendationService(prov, [BpmCriterion(), ProducerCriterion()]).recommend(URL)
    assert len(result.warnings) == 2
    assert result.warnings[0].startswith("BPM Match") and result.warnings[1].startswith("Producer Match")


def test_all_criteria_unavailable_gives_empty_result_with_three_warnings():
    src = Song("s0", "S", "x")
    prov = FakeProvider([src, Song("a", "A", "x", bpm=120, producers=("P",))], urls=d.URLS)
    result = RecommendationService(prov, [ProducerCriterion(), BpmCriterion(), PlaylistCriterion(prov)]).recommend(URL)
    assert result.is_empty() and len(result.warnings) == 3


def test_service_called_directly_with_non_string_url(service):
    for bad in (None, 5, ["x"]):
        with pytest.raises(InvalidUrlException):
            service.recommend(bad)


def test_custom_ranker_is_used(provider):
    by_artist_desc = Ranker(tie_breaker=lambda s: "".join(chr(0x10FFFF - ord(c)) for c in s.artist.casefold()))
    svc = RecommendationService(provider, [BpmCriterion()], ranker=by_artist_desc)
    artists = [r.song.artist for r in svc.recommend(URL).items]
    assert artists == sorted(artists, reverse=True)


def test_custom_filter_is_used(provider):
    class NothingFilter(RecommendationFilter):
        def apply(self, recs, selected=None):
            return []

    svc = RecommendationService(provider, [BpmCriterion()], recommendation_filter=NothingFilter())
    assert svc.recommend(URL).is_empty()


def test_service_is_reusable_and_gives_identical_results(service):
    first = service.recommend(URL)
    second = service.recommend(URL)
    assert [r.song.id for r in first.items] == [r.song.id for r in second.items]


def test_provider_candidate_order_does_not_change_result():
    songs = [d.SOURCE, *d.ALL_CANDIDATES]

    def run(order):
        prov = FakeProvider(order, playlists=d.PLAYLISTS, urls=d.URLS)
        svc = RecommendationService(prov, [ProducerCriterion(), BpmCriterion(), PlaylistCriterion(prov)])
        return [r.song.id for r in svc.recommend(URL).items]

    assert run(songs) == run(list(reversed(songs)))


@pytest.mark.parametrize("tolerance,expected_ids", [(0, set()), (5, {"a"})])
def test_bpm_tolerance_zero_requires_exact_tempo(tolerance, expected_ids):
    prov = provider_with(Song("a", "A", "x", bpm=125), )
    ids = {r.song.id for r in RecommendationService(prov, [BpmCriterion(tolerance)]).recommend(URL).items}
    assert ids == expected_ids


# ---- malformed vs unsupported links (JSON contract: INVALID_URL vs UNSUPPORTED_SERVICE) ----
from backend.exceptions import UnsupportedServiceException  # noqa: E402


@pytest.mark.parametrize("bad", ["hello", "example.com", "ftp://music.example.test/x", "javascript:alert(1)", "https://", "http://[bad"])
def test_malformed_links_are_invalid_not_unsupported(service, bad):
    with pytest.raises(InvalidUrlException) as info:
        service.recommend(bad)
    assert not isinstance(info.value, UnsupportedServiceException)


def test_wellformed_link_from_unknown_service_is_unsupported(service):
    with pytest.raises(UnsupportedServiceException):
        service.recommend("https://open.spotify.com/track/abc")


def test_unsupported_is_still_an_invalid_url_for_older_callers():
    assert issubclass(UnsupportedServiceException, InvalidUrlException)


def test_custom_validator_may_raise_unsupported(provider):
    from backend.criteria import BpmCriterion as B

    class V:
        def validate(self, url):
            raise UnsupportedServiceException("no")

    with pytest.raises(UnsupportedServiceException):
        RecommendationService(provider, [B()], validator=V()).recommend(URL)
