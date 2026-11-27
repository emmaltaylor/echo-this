import pytest

from backend.criteria import BpmCriterion
from backend.models import MatchType, Song
from tests import sample_data as d


@pytest.mark.parametrize("candidate", [d.C_BPM_EXACT_PLUS, d.C_BPM_EXACT_MINUS, d.C_ALL])
def test_within_five_bpm_matches(bpm_criterion, source, candidate):
    tag = bpm_criterion.evaluate(source, candidate)
    assert tag is not None and tag.type == MatchType.BPM_MATCH


@pytest.mark.parametrize("candidate", [d.C_BPM_OVER, d.C_BPM_UNDER, d.C_PRODUCER])
def test_more_than_five_bpm_away_does_not_match(bpm_criterion, source, candidate):
    assert bpm_criterion.evaluate(source, candidate) is None


@pytest.mark.parametrize("bpm,expected", [(120, True), (115, True), (125, True), (114, False), (126, False)])
def test_boundaries_around_120(bpm_criterion, bpm, expected):
    src = Song("s", "S", "x", bpm=120)
    cand = Song("c", "C", "x", bpm=bpm)
    assert (bpm_criterion.evaluate(src, cand) is not None) is expected


def test_missing_bpm_never_matches(bpm_criterion, source):
    assert not bpm_criterion.can_evaluate(source, d.C_NO_DATA)
    assert bpm_criterion.evaluate(source, d.C_NO_DATA) is None
    assert bpm_criterion.evaluate(d.C_NO_DATA, source) is None


def test_default_tolerance_is_five():
    assert BpmCriterion().tolerance_bpm == 5


def test_tolerance_is_configurable_and_validated():
    assert BpmCriterion(10).evaluate(Song("s", "S", "x", bpm=100), Song("c", "C", "x", bpm=110)) is not None
    with pytest.raises(ValueError):
        BpmCriterion(-1)


def test_song_does_not_match_itself(bpm_criterion, source):
    assert bpm_criterion.evaluate(source, source) is None
