import pytest

from backend.exceptions import (
    EchoThisException,
    ExternalServiceException,
    InvalidUrlException,
    SongNotFoundException,
)
from backend.models import MatchTag, MatchType, Recommendation, RecommendationResult, Song
from backend.providers import MusicDataProvider


def make_song(**kw):
    base = dict(id="1", title="Song", artist="Artist")
    base.update(kw)
    return Song(**base)


# ---- Song ----
def test_song_defaults_mean_no_data():
    s = make_song()
    assert not s.has_bpm()
    assert not s.has_producer_info()


def test_song_with_data():
    s = make_song(bpm=120, producers=["Pat"])
    assert s.has_bpm() and s.has_producer_info()
    assert s.producers == ("Pat",)  # stored immutably


@pytest.mark.parametrize("bad", [0, -5])
def test_song_rejects_non_positive_bpm(bad):
    with pytest.raises(ValueError):
        make_song(bpm=bad)


def test_song_requires_id_and_title():
    with pytest.raises(ValueError):
        make_song(id="")
    with pytest.raises(ValueError):
        make_song(title="")


# ---- MatchType / MatchTag ----
def test_match_type_labels():
    assert MatchType.PRODUCER_MATCH.label == "Producer Match"
    assert MatchType.BPM_MATCH.label == "BPM Match"
    assert MatchType.PLAYLIST_MATCH.label == "Playlist Match"


def test_match_tag_label_and_hashable():
    t = MatchTag(MatchType.BPM_MATCH, "122 vs 120 BPM")
    assert t.label == "BPM Match"
    assert len({t, MatchTag(MatchType.BPM_MATCH, "122 vs 120 BPM")}) == 1


# ---- Recommendation ----
def test_match_count_counts_distinct_types():
    r = Recommendation(make_song())
    assert r.match_count() == 0
    r.add_tag(MatchTag(MatchType.BPM_MATCH, "a"))
    r.add_tag(MatchTag(MatchType.BPM_MATCH, "b"))  # same type, different text
    assert r.match_count() == 1
    r.add_tag(MatchTag(MatchType.PRODUCER_MATCH))
    assert r.match_count() == 2


def test_has_all_is_and_logic():
    r = Recommendation(make_song())
    r.add_tag(MatchTag(MatchType.BPM_MATCH))
    r.add_tag(MatchTag(MatchType.PRODUCER_MATCH))
    assert r.has_all({MatchType.BPM_MATCH})
    assert r.has_all({MatchType.BPM_MATCH, MatchType.PRODUCER_MATCH})
    assert not r.has_all({MatchType.BPM_MATCH, MatchType.PLAYLIST_MATCH})
    assert r.has_all(set())  # no filter selected -> everything passes


def test_recommendations_do_not_share_tag_sets():
    a, b = Recommendation(make_song()), Recommendation(make_song(id="2"))
    a.add_tag(MatchTag(MatchType.BPM_MATCH))
    assert b.match_count() == 0


# ---- RecommendationResult ----
def test_result_is_empty():
    res = RecommendationResult(source=make_song())
    assert res.is_empty()
    res.items.append(Recommendation(make_song(id="2")))
    assert not res.is_empty()
    assert res.warnings == []


# ---- Exceptions ----
def test_base_exception_is_abstract():
    with pytest.raises(TypeError):
        EchoThisException()


@pytest.mark.parametrize("cls", [InvalidUrlException, SongNotFoundException, ExternalServiceException])
def test_subclasses_have_friendly_messages(cls):
    e = cls()
    assert isinstance(e, EchoThisException)
    assert e.user_message and str(e) == e.user_message


def test_custom_messages():
    e = InvalidUrlException("raw detail", user_message="Bad link")
    assert str(e) == "raw detail" and e.user_message == "Bad link"


# ---- Provider interface ----
def test_provider_cannot_be_instantiated():
    with pytest.raises(TypeError):
        MusicDataProvider()


def test_provider_subclass_must_implement_everything():
    class Partial(MusicDataProvider):
        def supports(self, url):
            return True

    with pytest.raises(TypeError):
        Partial()
