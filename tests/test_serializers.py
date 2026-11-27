from backend.models import MatchTag, MatchType as M, Recommendation, RecommendationResult, Song
from backend.serializers import (TAG_NAMES, TYPE_BY_NAME, empty_message, recommendation_to_dict,
                                 result_to_dict, song_to_dict)

SONG = Song("1", "Café ♪", "Ångström", bpm=120, producers=["A", "B"], external_url="https://x.test/1")


def test_song_to_dict_uses_contract_field_names():
    assert song_to_dict(SONG) == {"id": "1", "title": "Café ♪", "artist": "Ångström", "bpm": 120,
                                  "producers": ["A", "B"], "url": "https://x.test/1"}


def test_unknown_values_serialize_as_null():
    d = song_to_dict(Song("2", "T", "A"))
    assert d["bpm"] is None and d["producers"] is None and d["url"] == ""


def test_tag_name_mapping_is_complete_and_reversible():
    assert TAG_NAMES == {M.PRODUCER_MATCH: "producer", M.BPM_MATCH: "bpm", M.PLAYLIST_MATCH: "playlist"}
    assert {v: k for k, v in TAG_NAMES.items()} == TYPE_BY_NAME


def test_recommendation_has_only_song_and_match_tags_in_stable_order():
    rec = Recommendation(SONG)
    for t in (M.PLAYLIST_MATCH, M.PRODUCER_MATCH, M.BPM_MATCH):
        rec.add_tag(MatchTag(t, "explanation is not sent to the front end"))
    out = recommendation_to_dict(rec)
    assert set(out) == {"song", "match_tags"}
    assert out["match_tags"] == ["producer", "bpm", "playlist"]


def test_empty_messages_differ_by_filter_state():
    assert "filter" in empty_message(True).lower()
    assert "filter" not in empty_message(False).lower()


def test_result_to_dict_with_items():
    rec = Recommendation(Song("2", "T", "A"), {MatchTag(M.BPM_MATCH)})
    out = result_to_dict(RecommendationResult(SONG, [rec], ["careful"]), [M.BPM_MATCH], 20)
    assert out["success"] is True and out["submitted_song"]["id"] == "1"
    assert out["recommendations"][0]["match_tags"] == ["bpm"]
    assert out["warnings"] == ["careful"] and out["message"] is None and out["count"] == 1
    assert out["applied"] == {"filters": ["bpm"], "limit": 20}


def test_result_to_dict_empty_is_still_a_success_with_a_message():
    out = result_to_dict(RecommendationResult(SONG), [], 20)
    assert out["success"] is True and out["recommendations"] == [] and out["message"]
