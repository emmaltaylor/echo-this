from backend.filtering import RecommendationFilter
from backend.models import MatchTag, MatchType as M, Recommendation, Song


def rec(id_, *types):
    r = Recommendation(Song(id_, id_, "x"))
    for t in types:
        r.add_tag(MatchTag(t))
    return r


RECS = [rec("bpm", M.BPM_MATCH), rec("prod", M.PRODUCER_MATCH),
        rec("both", M.BPM_MATCH, M.PRODUCER_MATCH), rec("all", M.BPM_MATCH, M.PRODUCER_MATCH, M.PLAYLIST_MATCH)]


def ids(recs):
    return [r.song.id for r in recs]


def test_single_filter():
    assert ids(RecommendationFilter().apply(RECS, {M.BPM_MATCH})) == ["bpm", "both", "all"]


def test_multiple_filters_use_and_logic():
    assert ids(RecommendationFilter().apply(RECS, {M.BPM_MATCH, M.PRODUCER_MATCH})) == ["both", "all"]
    assert ids(RecommendationFilter().apply(RECS, {M.PLAYLIST_MATCH, M.BPM_MATCH})) == ["all"]


def test_no_filters_returns_everything_in_order():
    for empty in (None, set(), []):
        assert ids(RecommendationFilter().apply(RECS, empty)) == ["bpm", "prod", "both", "all"]


def test_no_results_is_an_empty_list_not_an_error():
    only_bpm = [rec("bpm", M.BPM_MATCH)]
    assert RecommendationFilter().apply(only_bpm, {M.PLAYLIST_MATCH}) == []


def test_input_list_not_modified():
    before = list(RECS)
    RecommendationFilter().apply(RECS, {M.PLAYLIST_MATCH})
    assert RECS == before


def test_accepts_list_of_types():
    assert ids(RecommendationFilter().apply(RECS, [M.PLAYLIST_MATCH])) == ["all"]
