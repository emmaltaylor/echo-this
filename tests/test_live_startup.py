import httpx
import pytest
from fastapi.testclient import TestClient

from backend.live_main import RequestThrottle, create_live_app


@pytest.fixture
def env_file(tmp_path, monkeypatch):
    for name in [
        "SPOTIFY_CLIENT_ID", "SPOTIFY_CLIENT_SECRET", "LASTFM_API_KEY", "ECHO_MAX_CANDIDATES", "MUSICBRAINZ_USER_AGENT",
        "HTTP_PROXY", "HTTPS_PROXY", "ALL_PROXY",
        "http_proxy", "https_proxy", "all_proxy",
    ]:
        monkeypatch.delenv(name, raising=False)
    path = tmp_path / ".env"
    path.write_text("LASTFM_API_KEY=test-only-key\n")
    return path


def test_live_startup_without_lastfm_key(env_file):
    env_file.write_text("")
    app = create_live_app(env_file)
    with TestClient(app) as client:
        assert client.get("/api/health").status_code == 200
    assert app.state.music_http.is_closed


def test_startup_config_and_shutdown_without_api_calls(env_file, monkeypatch):
    def unexpected(*args, **kwargs):
        pytest.fail("Startup must not call music APIs")

    with monkeypatch.context() as startup:
        startup.setattr(httpx.Client, "send", unexpected)
        app = create_live_app(env_file)

    def reject_external(request):
        pytest.fail("Local routes must not call music APIs")

    app.state.music_http.event_hooks["request"].append(reject_external)
    with TestClient(app) as client:
        assert client.get("/api/health").json() == {"status": "ok"}
        assert client.get("/").status_code == 200
        assert "test-only-key" not in client.get("/api/config").text

    assert app.state.music_http.is_closed


@pytest.mark.parametrize("value", ["0", "81", "bad"])
def test_invalid_candidate_limit(env_file, value):
    env_file.write_text(
        f"LASTFM_API_KEY=test-only-key\nECHO_MAX_CANDIDATES={value}\n"
    )
    with pytest.raises(RuntimeError, match="ECHO_MAX_CANDIDATES"):
        create_live_app(env_file)


def test_throttle_spaces_same_host_requests():
    now = [0.0]

    def sleep(delay):
        now[0] += delay

    throttle = RequestThrottle(clock=lambda: now[0], sleep=sleep)
    request = httpx.Request("GET", "https://api.deezer.com/track/1")
    throttle(request)
    throttle(request)
    assert now[0] == pytest.approx(0.25)


def test_throttle_tracks_hosts_separately():
    now = [0.0]

    def sleep(delay):
        now[0] += delay

    throttle = RequestThrottle(clock=lambda: now[0], sleep=sleep)
    musicbrainz = httpx.Request(
        "GET", "https://musicbrainz.org/ws/2/isrc/example"
    )
    throttle(musicbrainz)
    throttle(httpx.Request("GET", "https://api.deezer.com/track/1"))
    assert now[0] == 0
    throttle(musicbrainz)
    assert now[0] == pytest.approx(1.1)


@pytest.mark.parametrize("url,code", [
    (
        "https://music.apple.com/us/album/die-with-a-smile-single/1762656724",
        "INVALID_URL",
    ),
    (
        "https://open.spotify.com/album/0123456789ABCDEFGHIJKL",
        "INVALID_URL",
    ),
    (
        "https://www.youtube.com/playlist?list=example",
        "INVALID_URL",
    ),
    (
        "https://example.com/track/1",
        "UNSUPPORTED_SERVICE",
    ),
])
def test_live_validation_preserves_specific_errors_without_network(
    env_file, url, code
):
    app = create_live_app(env_file)

    def reject_external(request):
        pytest.fail("Rejected links must not call music APIs")

    app.state.music_http.event_hooks["request"].append(reject_external)

    with TestClient(app) as client:
        response = client.post(
            "/api/recommendations", json={"song_url": url}
        )

    assert response.status_code == 400
    assert response.json()["error"]["code"] == code

    if code == "INVALID_URL":
        assert "song link" in response.json()["error"]["message"]

    assert app.state.music_http.is_closed
