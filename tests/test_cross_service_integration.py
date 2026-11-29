from unittest.mock import Mock

import pytest
from fastapi.testclient import TestClient

from backend.app import create_app
from backend.providers.cached import CachedMusicProvider
from backend.providers.cross_resolver import CrossServiceSongResolver
from backend.providers.deezer import DeezerClient
from backend.providers.lastfm import LastFmClient
from backend.providers.live import LiveMusicProvider
from backend.providers.musicbrainz import MusicBrainzClient
from backend.providers.resolver import DeezerSongResolver
from backend.providers.spotify import SpotifyClient

SPOTIFY_URL = "https://open.spotify.com/track/5ChkMS8OtdzJeqyybCc9R5"
DEEZER_URL = "https://www.deezer.com/track/4603408"


@pytest.mark.parametrize("url", [SPOTIFY_URL, DEEZER_URL])
def test_real_resolver_provider_pipeline_through_endpoint(url):
    deezer = Mock(spec=DeezerClient)
    musicbrainz = Mock(spec=MusicBrainzClient)
    spotify = Mock(spec=SpotifyClient)
    lastfm = Mock(spec=LastFmClient)

    tracks = {
        "4603408": {
            "id": 4603408,
            "title": "Billie Jean",
            "artist": {"name": "Michael Jackson"},
            "isrc": "USSM19902991",
            "bpm": 117.1,
            "link": DEEZER_URL,
        },
        "42": {
            "id": 42,
            "title": "Thriller",
            "artist": {"name": "Michael Jackson"},
            "isrc": "USAAA0000001",
            "bpm": 118.0,
            "link": "https://www.deezer.com/track/42",
        },
    }

    deezer.get_track.side_effect = (
        lambda identifier: tracks[str(identifier)]
    )
    deezer.search_tracks.side_effect = (
        lambda title, artist, limit=10:
        [tracks["4603408"]] if title == "Billie Jean"
        else [tracks["42"]]
    )
    musicbrainz.get_producers.return_value = ("Quincy Jones",)
    spotify.get_metadata.return_value = {
        "title": "Billie Jean",
        "artist": "Michael Jackson",
        "isrc": "USSM19902991",
        "source_url": SPOTIFY_URL,
    }
    lastfm.get_similar.return_value = [
        {"name": "Thriller", "artist": {"name": "Michael Jackson"}}
    ]

    resolver = CrossServiceSongResolver(
        DeezerSongResolver(deezer, musicbrainz), deezer, spotify
    )
    provider = CachedMusicProvider(
        LiveMusicProvider(resolver, deezer, lastfm)
    )

    with TestClient(create_app(provider)) as client:
        response = client.post(
            "/api/recommendations", json={"song_url": url}
        )

    assert response.status_code == 200
    data = response.json()
    assert data["submitted_song"]["url"] == url
    assert len(data["recommendations"]) == 1
    recommendation = data["recommendations"][0]
    assert recommendation["song"]["title"] == "Thriller"
    assert set(recommendation["match_tags"]) == {"producer", "bpm"}
