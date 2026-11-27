from backend.models import MatchTag, MatchType as M, Recommendation, Song
from backend.ranking import Ranker


def rec(id_, title, *types, artist="x"):
    r = Recommendation(Song(id_, title, artist))
    for t in types:
        r.add_tag(MatchTag(t))
    return r


def test_more_tags_rank_higher():
    one, three, two = rec("1", "A", M.BPM_MATCH), rec("3", "Z", M.BPM_MATCH, M.PRODUCER_MATCH, M.PLAYLIST_MATCH), \
        rec("2", "M", M.BPM_MATCH, M.PRODUCER_MATCH)
    assert [r.song.id for r in Ranker().rank([one, three, two])] == ["3", "2", "1"]


def test_ties_are_alphabetical_by_title_ignoring_case():
    recs = [rec("1", "banana", M.BPM_MATCH), rec("2", "Apple", M.BPM_MATCH), rec("3", "cherry", M.BPM_MATCH)]
    assert [r.song.title for r in Ranker().rank(recs)] == ["Apple", "banana", "cherry"]


def test_same_title_falls_back_to_artist_then_id():
    recs = [rec("2", "Song", M.BPM_MATCH, artist="Zed"), rec("1", "Song", M.BPM_MATCH, artist="Amy"),
            rec("0", "Song", M.BPM_MATCH, artist="Amy")]
    assert [r.song.id for r in Ranker().rank(recs)] == ["0", "1", "2"]


def test_order_is_independent_of_input_order():
    recs = [rec(str(i), t, M.BPM_MATCH) for i, t in enumerate("dbace")]
    assert Ranker().rank(recs) == Ranker().rank(list(reversed(recs)))


def test_input_not_modified_and_empty_ok():
    recs = [rec("1", "b", M.BPM_MATCH), rec("2", "a", M.BPM_MATCH)]
    Ranker().rank(recs)
    assert [r.song.id for r in recs] == ["1", "2"]
    assert Ranker().rank([]) == []


def test_custom_tie_breaker():
    recs = [rec("1", "a", M.BPM_MATCH, artist="z"), rec("2", "b", M.BPM_MATCH, artist="a")]
    ranked = Ranker(tie_breaker=lambda s: s.artist).rank(recs)
    assert [r.song.id for r in ranked] == ["2", "1"]
