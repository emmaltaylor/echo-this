from unittest.mock import Mock

import pytest

from backend.exceptions import SongNotFoundException
from backend.models import Song
from backend.providers.youtube_song import resolve_youtube_song

META = {"title": "Smooth Criminal", "artist": "Michael Jackson"}


def make_resolver(label, artist="Michael Jackson"):
    track = {
        "id": 42,
        "title": f"Smooth Criminal ({label})",
        "title_version": f"({label})",
        "artist": {"name": artist},
        "isrc": "USSM11204989",
    }
    resolver = Mock()
    resolver._resolve_metadata.side_effect = SongNotFoundException()
    resolver.deezer.search_tracks.return_value = [track]
    resolver.deezer.get_track.return_value = track
    resolver.to_song.return_value = Song(
        "isrc:USSM11204989", track["title"], artist,
        external_url="https://www.deezer.com/track/42",
    )
    return resolver


@pytest.mark.parametrize("label", [
    "2012 Remaster", "Radio Edit", "Remastered Radio Edit",
])
def test_supported_versions_can_be_labeled_references(label):
    resolver = make_resolver(label)
    song = resolve_youtube_song(resolver, META)
    assert song.title == f"Smooth Criminal ({label})"
    assert "exact video recording was not verified" in song.identification_note
    assert song.title in song.identification_note


@pytest.mark.parametrize("label", [
    "Live", "Remix", "Immortal Version", "Acoustic",
])
def test_special_versions_remain_excluded(label):
    resolver = make_resolver(label)
    with pytest.raises(SongNotFoundException):
        resolve_youtube_song(resolver, META)
    resolver.to_song.assert_not_called()


def test_cover_artist_cannot_be_reference():
    resolver = make_resolver("2012 Remaster", artist="Cover Artist")
    with pytest.raises(SongNotFoundException):
        resolve_youtube_song(resolver, META)


def test_plain_exact_title_ambiguity_is_preserved():
    resolver = make_resolver("2012 Remaster")
    track = resolver.deezer.get_track.return_value
    track["title"] = META["title"]
    track["title_version"] = ""
    with pytest.raises(SongNotFoundException):
        resolve_youtube_song(resolver, META)
