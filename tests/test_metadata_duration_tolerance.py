from unittest.mock import Mock

import pytest

from backend.exceptions import SongNotFoundException
from backend.providers.metadata_matcher import MetadataCatalogMatcher

META = {
    "title": "Brooklyn Baby",
    "artist": "Lana Del Rey",
    "duration_ms": 351640,
}
TRACK = {
    "id": 79363291,
    "title": "Brooklyn Baby",
    "artist": {"name": "Lana Del Rey"},
    "duration": 349,
    "title_version": "",
    "isrc": "GBUM71402169",
}


def setup_matcher(tracks):
    api = Mock()
    api.search_tracks.return_value = tracks
    api.get_track.side_effect = lambda identifier: next(
        track for track in tracks
        if str(track["id"]) == str(identifier)
    )
    return MetadataCatalogMatcher(api)


def test_brooklyn_baby_aliases_with_2640ms_difference():
    aliases = [
        TRACK,
        {**TRACK, "id": 79285937},
        {**TRACK, "id": 79363443},
    ]
    result = setup_matcher(aliases).match(META, require_duration=True)
    assert result["isrc"] == TRACK["isrc"]


@pytest.mark.parametrize("difference", [-3000, 3000])
def test_three_second_boundary_is_accepted(difference):
    metadata = {
        **META,
        "duration_ms": TRACK["duration"] * 1000 + difference,
    }
    assert setup_matcher([TRACK]).match(
        metadata, require_duration=True
    ) == TRACK


@pytest.mark.parametrize("difference", [-3001, 3001])
def test_beyond_three_seconds_is_rejected(difference):
    metadata = {
        **META,
        "duration_ms": TRACK["duration"] * 1000 + difference,
    }
    with pytest.raises(SongNotFoundException):
        setup_matcher([TRACK]).match(metadata, require_duration=True)


def test_close_durations_do_not_resolve_conflicting_isrcs():
    other = {**TRACK, "id": 2, "isrc": "GBUM71402170"}
    with pytest.raises(SongNotFoundException, match="Several recordings"):
        setup_matcher([TRACK, other]).match(META, require_duration=True)
