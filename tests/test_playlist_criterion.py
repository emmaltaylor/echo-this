from backend.models import MatchType, Song
from backend.criteria import PlaylistCriterion
from tests import sample_data as d
from tests.fakes import FakeProvider


def test_song_in_same_playlist_matches(playlist_criterion, source):
    for cand in (d.C_PLAYLIST, d.C_ALL):
        tag = playlist_criterion.evaluate(source, cand)
        assert tag is not None and tag.type == MatchType.PLAYLIST_MATCH


def test_song_only_in_other_playlists_does_not_match(playlist_criterion, source):
    assert playlist_criterion.evaluate(source, d.C_OTHER_PLAYLIST) is None


def test_song_in_no_playlist_does_not_match(playlist_criterion, source):
    assert playlist_criterion.evaluate(source, d.C_NO_DATA) is None


def test_no_playlist_data_means_cannot_evaluate(source):
    empty = FakeProvider([source, d.C_PLAYLIST], playlists=[])
    crit = PlaylistCriterion(empty)
    assert not crit.can_evaluate(source, d.C_PLAYLIST)
    assert crit.evaluate(source, d.C_PLAYLIST) is None


def test_can_evaluate_true_when_source_has_playlists(playlist_criterion, source):
    assert playlist_criterion.can_evaluate(source, d.C_NO_DATA)


def test_song_does_not_match_itself(playlist_criterion, source):
    assert playlist_criterion.evaluate(source, source) is None


def test_matching_is_by_shared_playlist_membership():
    a, b, c = (Song(i, i.upper(), "x") for i in "abc")
    prov = FakeProvider([a, b, c], playlists=[["a", "b"], ["b", "c"]])
    crit = PlaylistCriterion(prov)
    assert crit.evaluate(a, b) is not None
    assert crit.evaluate(a, c) is None  # c shares a playlist with b, not with a
