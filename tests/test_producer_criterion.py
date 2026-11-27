from backend.models import MatchType, Song
from tests import sample_data as d


def test_shared_producer_matches(producer_criterion, source):
    tag = producer_criterion.evaluate(source, d.C_PRODUCER)
    assert tag is not None
    assert tag.type == MatchType.PRODUCER_MATCH
    assert "Pat Lee" in tag.explanation


def test_producer_names_ignore_case_and_spacing(producer_criterion, source):
    assert producer_criterion.evaluate(source, d.C_PRODUCER_CASE) is not None


def test_different_producer_does_not_match(producer_criterion, source):
    assert producer_criterion.evaluate(source, d.C_OTHER_PRODUCER) is None


def test_one_shared_producer_among_several_is_enough(producer_criterion):
    a = Song("a", "A", "x", producers=("P1", "P2"))
    b = Song("b", "B", "x", producers=("P3", "P2"))
    assert producer_criterion.evaluate(a, b) is not None


def test_missing_producer_data_never_matches(producer_criterion, source):
    assert not producer_criterion.can_evaluate(source, d.C_NO_DATA)
    assert producer_criterion.evaluate(source, d.C_NO_DATA) is None
    assert not producer_criterion.can_evaluate(d.C_NO_DATA, source)
    assert producer_criterion.evaluate(d.C_NO_DATA, source) is None


def test_song_does_not_match_itself(producer_criterion, source):
    assert producer_criterion.evaluate(source, source) is None


def test_type(producer_criterion):
    assert producer_criterion.type == MatchType.PRODUCER_MATCH
