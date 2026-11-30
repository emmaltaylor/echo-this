from unittest.mock import Mock

import pytest

from backend.exceptions import ExternalServiceException, SongNotFoundException
from backend.providers.metadata_matcher import MetadataCatalogMatcher

META = {
    "title": "Billie Jean",
    "artist": "Michael Jackson",
    "duration_ms": 293802,
}
TRACK = {
    "id": 1,
    "title": "Billie Jean",
    "artist": {"name": "Michael Jackson"},
    "duration": 293,
    "isrc": "USSM19902991",
    "bpm": 117.1,
}


def setup_matcher(records=None):
    records = [TRACK] if records is None else records
    api = Mock()
    api.search_tracks.return_value = records
    by_id = {str(record["id"]): record for record in records}
    api.get_track.side_effect = lambda identifier: by_id[identifier]
    return api, MetadataCatalogMatcher(api)


def test_single_recording_match():
    api, matcher = setup_matcher()
    assert matcher.match(META, require_duration=True) == TRACK


def test_album_aliases_with_same_isrc_are_one_group():
    api, matcher = setup_matcher([
        {**TRACK, "bpm": None},
        {**TRACK, "id": 2},
    ])
    assert matcher.match(META)["id"] == 2


def test_conflicting_isrcs_are_rejected_even_with_close_durations():
    api, matcher = setup_matcher([
        TRACK,
        {**TRACK, "id": 2, "isrc": "USSM18200001", "duration": 294},
    ])
    with pytest.raises(SongNotFoundException, match="Several recordings"):
        matcher.match(META, require_duration=True)


@pytest.mark.parametrize("record", [
    {**TRACK, "title": "Billie Jean (Live)"},
    {**TRACK, "artist": {"name": "Cover Artist"}},
    {**TRACK, "title_version": "(Remix)"},
])
def test_wrong_artist_or_version_is_not_matched(record):
    api, matcher = setup_matcher([record])
    with pytest.raises(SongNotFoundException):
        matcher.match(META)


def test_duration_mismatch_is_rejected():
    api, matcher = setup_matcher([{**TRACK, "duration": 550}])
    with pytest.raises(SongNotFoundException):
        matcher.match(META, require_duration=True)


def test_required_duration_must_be_available():
    api, matcher = setup_matcher()
    with pytest.raises(SongNotFoundException):
        matcher.match({**META, "duration_ms": None}, require_duration=True)
    api.search_tracks.assert_not_called()


def test_failed_checks_do_not_create_false_confidence():
    api, matcher = setup_matcher([TRACK, {**TRACK, "id": 2}])
    api.get_track.side_effect = [TRACK, ExternalServiceException()]
    with pytest.raises(ExternalServiceException):
        matcher.match(META)


def test_duplicate_ids_are_fetched_once():
    api, matcher = setup_matcher([TRACK, TRACK])
    matcher.match(META)
    api.get_track.assert_called_once_with("1")


def test_missing_isrc_prevents_identity_check():
    api, matcher = setup_matcher([{**TRACK, "isrc": None}])
    with pytest.raises(ExternalServiceException):
        matcher.match(META)


def test_youtube_metadata_without_duration_can_be_checked():
    api, matcher = setup_matcher()
    assert matcher.match({
        "title": META["title"],
        "artist": META["artist"],
    }) == TRACK
