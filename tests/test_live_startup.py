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


def test_missing_key_is_clear(env_file):
    env_file.write_text("LASTFM_API_KEY=\n")
    with pytest.raises(RuntimeError, match="LASTFM_API_KEY"):
        create_live_app(env_file)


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
