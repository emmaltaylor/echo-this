from unittest.mock import Mock

import httpx
import pytest
from fastapi.testclient import TestClient

from backend.exceptions import ExternalServiceException
from backend.providers.artist_candidates import DeezerArtistCandidates
from backend.providers.deezer import DeezerClient
from backend.live_main import create_live_app

SOURCE = {
    "id": 1, "title": "7 Summers",
    "artist": {"id": 7, "name": "Morgan Wallen"},
}
PEER = {
    "id": 2, "title": "Another Song",
    "artist": {"id": 7, "name": "Morgan Wallen"},
}


def test_artist_top_calls_fixed_endpoint_and_honors_limit():
    def reply(request):
        assert str(request.url) == "https://api.deezer.com/artist/7/top?limit=1"
        return httpx.Response(200, json={"data": [SOURCE, PEER]})

    with httpx.Client(transport=httpx.MockTransport(reply)) as http:
        assert DeezerClient(http).get_artist_top(7, limit=1) == [SOURCE]


@pytest.mark.parametrize("data", [None, ["bad"]])
def test_artist_top_rejects_malformed_results(data):
    with httpx.Client(transport=httpx.MockTransport(
        lambda request: httpx.Response(200, json={"data": data})
    )) as http:
        with pytest.raises(ExternalServiceException):
            DeezerClient(http).get_artist_top(7)


@pytest.mark.parametrize("identifier", ["bad", 0, "7/other"])
def test_artist_top_rejects_bad_ids(identifier):
    with pytest.raises(ValueError):
        DeezerClient(Mock()).get_artist_top(identifier)


def setup_candidates():
    api = Mock(spec=DeezerClient)
    api.search_tracks.return_value = [SOURCE]
    api.get_artist_top.return_value = [SOURCE, PEER, PEER]
    return api, DeezerArtistCandidates(api)


def test_candidates_exclude_source_and_duplicates():
    api, candidates = setup_candidates()
    assert candidates.get_similar("7 Summers", "Morgan Wallen", 20) == [
        {"name": "Another Song", "artist": {"name": "Morgan Wallen"}}
    ]
    api.get_artist_top.assert_called_once_with("7", limit=20)


def test_artist_identity_is_not_guessed_from_wrong_search_results():
    api, candidates = setup_candidates()
    api.search_tracks.return_value = [{
        **SOURCE, "artist": {"id": 8, "name": "Cover Artist"}
    }]
    assert candidates.get_similar("7 Summers", "Morgan Wallen") == []
    api.get_artist_top.assert_not_called()


def test_conflicting_artist_ids_are_rejected():
    api, candidates = setup_candidates()
    api.search_tracks.return_value = [
        SOURCE, {**SOURCE, "artist": {"id": 8, "name": "Morgan Wallen"}}
    ]
    with pytest.raises(ExternalServiceException):
        candidates.get_similar("7 Summers", "Morgan Wallen")


def test_missing_artist_id_is_reported():
    api, candidates = setup_candidates()
    api.search_tracks.return_value = [{
        **SOURCE, "artist": {"name": "Morgan Wallen"}
    }]
    with pytest.raises(ExternalServiceException):
        candidates.get_similar("7 Summers", "Morgan Wallen")


@pytest.mark.parametrize("limit", [0, 81, True])
def test_candidate_limit_is_bounded(limit):
    api, candidates = setup_candidates()
    with pytest.raises(ValueError):
        candidates.get_similar("7 Summers", "Morgan Wallen", limit)
    api.search_tracks.assert_not_called()


def test_candidate_service_failure_propagates():
    api, candidates = setup_candidates()
    api.get_artist_top.side_effect = ExternalServiceException()
    with pytest.raises(ExternalServiceException):
        candidates.get_similar("7 Summers", "Morgan Wallen")


def test_live_youtube_recommendations_without_lastfm(tmp_path, monkeypatch):
    for name in (
        "LASTFM_API_KEY", "SPOTIFY_CLIENT_ID",
        "SPOTIFY_CLIENT_SECRET", "ECHO_MAX_CANDIDATES",
    ):
        monkeypatch.delenv(name, raising=False)

    for name in (
        "HTTP_PROXY", "HTTPS_PROXY", "ALL_PROXY",
        "http_proxy", "https_proxy", "all_proxy",
    ):
        monkeypatch.delenv(name, raising=False)

    config = tmp_path / ".env"
    config.write_text("")
    requested_hosts = []
    source = {**SOURCE, "isrc": "QZ22S1800133", "bpm": 100}
    peer = {**PEER, "bpm": 104}

    def reply(request):
        requested_hosts.append(request.url.host)
        assert request.url.host != "ws.audioscrobbler.com"
        path = request.url.path

        if request.url.host == "www.youtube.com":
            return httpx.Response(200, json={
                "title": "Morgan Wallen - 7 Summers (Official Video)"
            })
        if request.url.host == "musicbrainz.org":
            return httpx.Response(200, json={"recordings": []})

        assert request.url.host == "api.deezer.com"

        if path == "/search":
            data = (
                [peer] if 'track:"Another Song"' in request.url.params["q"]
                else [source]
            )
            return httpx.Response(200, json={"data": data})
        if path == "/track/1":
            return httpx.Response(200, json=source)
        if path == "/track/2":
            return httpx.Response(200, json=peer)
        if path == "/artist/7/top":
            return httpx.Response(200, json={"data": [source, peer, peer]})
        if path == "/search/playlist":
            return httpx.Response(200, json={"data": []})

        pytest.fail(f"Unexpected endpoint: {path}")

    app = create_live_app(config)
    app.state.music_http._transport.close()
    app.state.music_http._transport = httpx.MockTransport(reply)

    with TestClient(app) as client:
        response = client.post("/api/recommendations", json={
            "song_url": "https://www.youtube.com/watch?v=ZsEjZKNzt9E"
        })

    assert response.status_code == 200
    items = response.json()["recommendations"]
    assert len(items) == 1
    assert items[0]["song"]["title"] == "Another Song"
    assert items[0]["match_tags"] == ["bpm"]
    assert "ws.audioscrobbler.com" not in requested_hosts
    assert app.state.music_http.is_closed
