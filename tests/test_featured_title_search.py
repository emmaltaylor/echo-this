from unittest.mock import Mock

import pytest

from backend.exceptions import SongNotFoundException
from backend.providers.metadata_matcher import MetadataCatalogMatcher

TITLE = "Cinderella (feat. Ty Dolla $ign)"
META = {
    "title": TITLE,
    "artist": "Mac Miller",
    "duration_ms": 480223,
}
TRACK = {
    "id": 1,
    "title": TITLE,
    "artist": {"name": "Mac Miller"},
    "duration": 480,
    "isrc": "USWB11601437",
    "title_version": "",
}


def setup_matcher():
    api = Mock()
    api.search_tracks.return_value = [TRACK]
    api.get_track.return_value = TRACK
    return api, MetadataCatalogMatcher(api)


def test_search_omits_credit_but_acceptance_checks_full_title():
    api, matcher = setup_matcher()
    assert matcher.match(META, require_duration=True) == TRACK
    api.search_tracks.assert_called_once_with(
        "Cinderella", "Mac Miller", limit=10
    )


def test_wrong_featured_credit_is_rejected():
    api, matcher = setup_matcher()
    api.get_track.return_value = {
        **TRACK, "title": "Cinderella (feat. Someone Else)"
    }
    with pytest.raises(SongNotFoundException):
        matcher.match(META, require_duration=True)


def test_featured_search_still_rejects_conflicting_recordings():
    api, matcher = setup_matcher()
    second = {**TRACK, "id": 2, "isrc": "USWB11601446"}
    api.search_tracks.return_value = [TRACK, second]
    api.get_track.side_effect = [TRACK, second]
    with pytest.raises(SongNotFoundException, match="Several recordings"):
        matcher.match(META, require_duration=True)


def test_featured_search_still_checks_duration():
    api, matcher = setup_matcher()
    api.get_track.return_value = {**TRACK, "duration": 400}
    with pytest.raises(SongNotFoundException):
        matcher.match(META, require_duration=True)


def test_shortened_version_is_preserved_in_search():
    api, matcher = setup_matcher()
    api.search_tracks.return_value = []
    title = "Thriller (Official Video - Shortened Version)"
    with pytest.raises(SongNotFoundException):
        matcher.match({"title": title, "artist": "Michael Jackson"})
    api.search_tracks.assert_called_once_with(
        title, "Michael Jackson", limit=10
    )


def test_live_version_before_featured_credit_is_preserved():
    api, matcher = setup_matcher()
    api.search_tracks.return_value = []
    with pytest.raises(SongNotFoundException):
        matcher.match({
            **META,
            "title": "Cinderella (Live) (feat. Ty Dolla $ign)",
        })
    api.search_tracks.assert_called_once_with(
        "Cinderella (Live)", "Mac Miller", limit=10
    )
