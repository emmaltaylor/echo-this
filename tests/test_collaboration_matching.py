from unittest.mock import Mock

import pytest

from backend.exceptions import SongNotFoundException
from backend.models import Song
from backend.providers.cross_resolver import CrossServiceSongResolver
from backend.providers.metadata_matcher import MetadataCatalogMatcher

META = {
    "title": "Die With A Smile",
    "artist": "Lady Gaga, Bruno Mars",
    "source_url": "https://www.youtube.com/watch?v=kPa7bsKwL-c",
}
TRACK = {
    "id": 1,
    "title": "Die With A Smile",
    "artist": {"name": "Lady Gaga"},
    "isrc": "USUM72409273",
    "bpm": None,
    "contributors": [
        {"name": "Lady Gaga", "role": "Main"},
        {"name": "Bruno Mars", "role": "Main"},
    ],
}


def make_deezer(track):
    api = Mock()
    api.search_tracks.return_value = [
        {key: value for key, value in track.items() if key != "contributors"}
    ]
    api.get_track.return_value = track
    return api


def test_collaboration_checks_detailed_performer_credits():
    matcher = MetadataCatalogMatcher(make_deezer(TRACK))
    assert matcher.match(META) == TRACK


@pytest.mark.parametrize("credits", [
    None,
    [],
    [{"name": "Bruno Mars", "role": "Producer"}],
])
def test_unverified_collaborator_is_rejected(credits):
    track = {**TRACK, "contributors": credits}
    with pytest.raises(SongNotFoundException):
        MetadataCatalogMatcher(make_deezer(track)).match(META)


def test_comma_inside_single_artist_name_still_matches_exactly():
    track = {
        **TRACK,
        "artist": {"name": "Earth, Wind & Fire"},
        "contributors": None,
    }
    metadata = {**META, "artist": "Earth, Wind & Fire"}
    assert MetadataCatalogMatcher(make_deezer(track)).match(metadata) == track


def test_resolved_song_uses_catalog_artist_for_downstream_lookups():
    base = Mock()
    base.to_song.return_value = Song(
        id="isrc:USUM72409273",
        title=META["title"],
        artist="Lady Gaga",
        external_url="https://www.deezer.com/track/1",
    )
    youtube = Mock()
    youtube.get_metadata.return_value = META

    resolver = CrossServiceSongResolver(
        base, make_deezer(TRACK), youtube=youtube
    )
    song = resolver.resolve(META["source_url"])

    assert song.artist == "Lady Gaga"
    assert song.external_url == META["source_url"]
    assert song.identification_note
