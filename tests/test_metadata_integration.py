from unittest.mock import Mock

import pytest
from fastapi.testclient import TestClient

from backend.app import create_app
from backend.providers.apple import AppleMusicClient
from backend.providers.cached import CachedMusicProvider
from backend.providers.cross_resolver import CrossServiceSongResolver
from backend.providers.deezer import DeezerClient
from backend.providers.lastfm import LastFmClient
from backend.providers.live import LiveMusicProvider
from backend.providers.musicbrainz import MusicBrainzClient
from backend.providers.resolver import DeezerSongResolver
from backend.providers.youtube import YouTubeClient

APPLE_URL = "https://music.apple.com/us/album/billie-jean/269572838?i=269573364"
YOUTUBE_URL = "https://www.youtube.com/watch?v=Zi_XLOBDo_Y"
MUSIC_URL = "https://music.youtube.com/watch?v=Zi_XLOBDo_Y"

SOURCE = {
    "id": 1,
    "title": "Billie Jean",
    "artist": {"name": "Michael Jackson"},
    "duration": 293,
    "isrc": "USSM19902991",
    "bpm": 117.1,
    "link": "https://www.deezer.com/track/1",
}
PEER = {
    "id": 2,
    "title": "Thriller",
    "artist": {"name": "Michael Jackson"},
    "isrc": "USAAA0000001",
    "bpm": 118.0,
    "link": "https://www.deezer.com/track/2",
}


def make_provider(url, *, ambiguous=False):
    deezer = Mock(spec=DeezerClient)
    musicbrainz = Mock(spec=MusicBrainzClient)
    apple = Mock(spec=AppleMusicClient)
    youtube = Mock(spec=YouTubeClient)
    lastfm = Mock(spec=LastFmClient)

    records = [SOURCE]
    if ambiguous:
        records.append({**SOURCE, "id": 3, "isrc": "USSM18200001"})

    by_id = {str(track["id"]): track for track in [*records, PEER]}
    deezer.get_track.side_effect = lambda identifier: by_id[str(identifier)]
    deezer.search_tracks.side_effect = lambda title, artist, limit=10: (
        records if title == "Billie Jean" else [PEER]
    )

    metadata = {
        "title": "Billie Jean",
        "artist": "Michael Jackson",
        "duration_ms": 293802,
        "source_url": url,
    }
    apple.get_metadata.return_value = metadata
    youtube.get_metadata.return_value = {
        key: value for key, value in metadata.items()
        if key != "duration_ms"
    }

    musicbrainz.get_producers.return_value = ("Quincy Jones",)
    lastfm.get_similar.return_value = [
        {"name": "Thriller", "artist": {"name": "Michael Jackson"}}
    ]

    resolver = CrossServiceSongResolver(
        DeezerSongResolver(deezer, musicbrainz),
        deezer,
        apple=apple,
        youtube=youtube,
    )
    provider = CachedMusicProvider(
        LiveMusicProvider(resolver, deezer, lastfm)
    )
    return provider, lastfm


@pytest.mark.parametrize("url", [APPLE_URL, YOUTUBE_URL, MUSIC_URL])
def test_metadata_match_reaches_recommendations_and_shows_warning(url):
    provider, lastfm = make_provider(url)

    with TestClient(create_app(provider)) as client:
        response = client.post(
            "/api/recommendations", json={"song_url": url}
        )

    assert response.status_code == 200
    data = response.json()
    assert data["submitted_song"]["url"] == url
    assert data["submitted_song"]["bpm"] == 117.1
    assert any(
        "Matched by song metadata" in warning
        for warning in data["warnings"]
    )
    assert len(data["recommendations"]) == 1
    recommendation = data["recommendations"][0]
    assert recommendation["song"]["title"] == "Thriller"
    assert set(recommendation["match_tags"]) == {"producer", "bpm"}


@pytest.mark.parametrize("url", [APPLE_URL, YOUTUBE_URL])
def test_ambiguous_recording_returns_helpful_error(url):
    provider, lastfm = make_provider(url, ambiguous=True)

    with TestClient(create_app(provider)) as client:
        response = client.post(
            "/api/recommendations", json={"song_url": url}
        )

    assert response.status_code == 404
    error = response.json()["error"]
    assert error["code"] == "SONG_NOT_FOUND"
    assert "Several recordings" in error["message"]
    lastfm.get_similar.assert_not_called()
