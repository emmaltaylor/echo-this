from unittest.mock import Mock

import pytest

from backend.exceptions import ExternalServiceException, SongNotFoundException
from backend.models import Song
from backend.providers.youtube_song import resolve_youtube_song

META = {
    "title": "Thriller (Official Video - Shortened Version)",
    "artist": "Michael Jackson",
    "source_url": "https://youtu.be/4V90AmXnguw",
}
TRACK = {
    "id": 42,
    "title": "Thriller",
    "artist": {"name": "Michael Jackson"},
    "isrc": "USAAA0000001",
    "title_version": "",
}
REFERENCE = Song(
    "isrc:USAAA0000001", "Thriller", "Michael Jackson",
    bpm=118, producers=("Producer",),
    external_url="https://www.deezer.com/track/42",
)


def setup_resolver():
    resolver = Mock()
    resolver._resolve_metadata.side_effect = SongNotFoundException()
    resolver.deezer.search_tracks.return_value = [TRACK]
    resolver.deezer.get_track.return_value = TRACK
    resolver.to_song.return_value = REFERENCE
    return resolver


def test_short_video_uses_explicitly_labeled_catalog_reference():
    resolver = setup_resolver()
    song = resolve_youtube_song(resolver, META)
    assert song.id == REFERENCE.id
    assert song.title == "Thriller"
    assert song.external_url == REFERENCE.external_url
    assert song.bpm == 118
    assert "exact video recording was not verified" in song.identification_note
    assert "catalog reference recording" in song.identification_note
    resolver.deezer.search_tracks.assert_called_once_with(
        "Thriller", "Michael Jackson", limit=10
    )


def test_exact_match_is_preferred():
    resolver = setup_resolver()
    resolver._resolve_metadata.side_effect = None
    resolver._resolve_metadata.return_value = REFERENCE
    assert resolve_youtube_song(resolver, META) == REFERENCE
    resolver.deezer.search_tracks.assert_not_called()


def test_outage_does_not_trigger_fallback():
    resolver = setup_resolver()
    resolver._resolve_metadata.side_effect = ExternalServiceException()
    with pytest.raises(ExternalServiceException):
        resolve_youtube_song(resolver, META)
    resolver.deezer.search_tracks.assert_not_called()


@pytest.mark.parametrize(
    "version", ["Live", "Remix", "Acoustic", "Cover", "Sped Up"]
)
def test_performance_versions_are_not_discarded(version):
    resolver = setup_resolver()
    with pytest.raises(SongNotFoundException):
        resolve_youtube_song(
            resolver, {**META, "title": f"Thriller ({version})"}
        )
    resolver.deezer.search_tracks.assert_not_called()


def test_wrong_artist_is_rejected():
    resolver = setup_resolver()
    resolver.deezer.get_track.return_value = {
        **TRACK, "artist": {"name": "Cover Artist"}
    }
    with pytest.raises(SongNotFoundException):
        resolve_youtube_song(resolver, META)


def test_different_isrcs_use_reference_without_identity_claim():
    resolver = setup_resolver()
    other = {**TRACK, "id": 99, "isrc": "USAAA0000002"}
    resolver.deezer.search_tracks.return_value = [other, TRACK]
    resolver.deezer.get_track.side_effect = (
        lambda identifier: {42: TRACK, 99: other}[int(identifier)]
    )
    song = resolve_youtube_song(resolver, META)
    resolver.to_song.assert_called_once_with(TRACK)
    assert "song-level match" in song.identification_note


def test_catalog_live_version_is_not_plain_song_reference():
    resolver = setup_resolver()
    resolver.deezer.get_track.return_value = {
        **TRACK, "title_version": "(Live)"
    }
    with pytest.raises(SongNotFoundException):
        resolve_youtube_song(resolver, META)


def test_youtube_route_uses_fallback():
    from backend.providers.cross_resolver import CrossServiceSongResolver

    resolver = CrossServiceSongResolver(Mock(), Mock(), youtube=Mock())
    resolver.youtube.get_metadata.return_value = META
    resolver._resolve_metadata = Mock(side_effect=SongNotFoundException())
    resolver.deezer.search_tracks.return_value = [TRACK]
    resolver.deezer.get_track.return_value = TRACK
    resolver.deezer_resolver.to_song.return_value = REFERENCE
    song = resolver.resolve(META["source_url"])
    assert "song-level match" in song.identification_note


def test_apple_route_still_rejects_ambiguity():
    from backend.providers.cross_resolver import CrossServiceSongResolver

    resolver = CrossServiceSongResolver(Mock(), Mock(), apple=Mock())
    resolver.apple.get_metadata.return_value = META
    resolver._resolve_metadata = Mock(side_effect=SongNotFoundException())
    with pytest.raises(SongNotFoundException):
        resolver.resolve("https://music.apple.com/us/album/song/1?i=2")
    resolver.deezer.search_tracks.assert_not_called()
