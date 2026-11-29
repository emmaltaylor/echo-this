import httpx
import pytest

from backend.exceptions import (
    ExternalServiceException,
    SongNotFoundException,
    UnsupportedServiceException,
)
from backend.providers.spotify import SpotifyClient

ID = "5ChkMS8OtdzJeqyybCc9R5"
URL = "https://open.spotify.com/track/" + ID
SECRET = "test-only-secret"
TOKEN = "test-only-token"
TRACK = {
    "id": ID,
    "name": "Billie Jean",
    "artists": [{"name": "Michael Jackson"}],
    "external_ids": {"isrc": "USSM19902991"},
    "duration_ms": 293826,
}


def token_response():
    return httpx.Response(200, json={
        "access_token": TOKEN, "expires_in": 3600,
    })


@pytest.mark.parametrize("url", [
    URL,
    "https://open.spotify.com/intl-en/track/" + ID,
])
def test_track_metadata(url):
    def respond(request):
        if request.method == "POST":
            assert request.url.host == "accounts.spotify.com"
            assert b"grant_type=client_credentials" in request.content
            return token_response()
        assert request.headers["Authorization"] == "Bearer " + TOKEN
        return httpx.Response(200, json=TRACK)

    with httpx.Client(transport=httpx.MockTransport(respond)) as http:
        metadata = SpotifyClient(http, "test-id", SECRET).get_metadata(url)

    assert metadata["artist"] == "Michael Jackson"
    assert metadata["isrc"] == "USSM19902991"


def test_reuses_token_until_expiry():
    calls = []
    now = [0]

    def respond(request):
        calls.append(request.method)
        return (
            token_response() if request.method == "POST"
            else httpx.Response(200, json=TRACK)
        )

    with httpx.Client(transport=httpx.MockTransport(respond)) as http:
        client = SpotifyClient(
            http, "test-id", SECRET, clock=lambda: now[0]
        )
        client.get_metadata(URL)
        client.get_metadata(URL)

    assert calls.count("POST") == 1


def test_expired_token_is_replaced():
    calls = []
    now = [0]

    def respond(request):
        calls.append(request.method)
        return (
            token_response() if request.method == "POST"
            else httpx.Response(200, json=TRACK)
        )

    with httpx.Client(transport=httpx.MockTransport(respond)) as http:
        client = SpotifyClient(
            http, "test-id", SECRET, clock=lambda: now[0]
        )
        client.get_metadata(URL)
        now[0] = 3600
        client.get_metadata(URL)

    assert calls.count("POST") == 2


def test_401_refreshes_once():
    calls = []

    def respond(request):
        calls.append(request.method)
        if request.method == "POST":
            return token_response()
        if calls.count("GET") == 1:
            return httpx.Response(401)
        return httpx.Response(200, json=TRACK)

    with httpx.Client(transport=httpx.MockTransport(respond)) as http:
        metadata = SpotifyClient(http, "test-id", SECRET).get_metadata(URL)
        assert metadata["isrc"] == "USSM19902991"

    assert calls == ["POST", "GET", "POST", "GET"]


def test_persistent_401_stops_after_one_refresh():
    calls = []

    def respond(request):
        calls.append(request.method)
        return (
            token_response() if request.method == "POST"
            else httpx.Response(401)
        )

    with httpx.Client(transport=httpx.MockTransport(respond)) as http:
        with pytest.raises(ExternalServiceException):
            SpotifyClient(http, "test-id", SECRET).get_metadata(URL)

    assert calls == ["POST", "GET", "POST", "GET"]


@pytest.mark.parametrize("status", [400, 401])
def test_auth_failure_does_not_expose_secret(status):
    with httpx.Client(transport=httpx.MockTransport(
        lambda request: httpx.Response(status)
    )) as http:
        with pytest.raises(ExternalServiceException) as error:
            SpotifyClient(http, "test-id", SECRET).get_metadata(URL)
        assert SECRET not in str(error.value)


@pytest.mark.parametrize("status", [403, 429, 503])
def test_track_failure_does_not_expose_token(status):
    def respond(request):
        return (
            token_response() if request.method == "POST"
            else httpx.Response(status)
        )

    with httpx.Client(transport=httpx.MockTransport(respond)) as http:
        with pytest.raises(ExternalServiceException) as error:
            SpotifyClient(http, "test-id", SECRET).get_metadata(URL)
        assert TOKEN not in str(error.value)


def test_track_not_found():
    def respond(request):
        return (
            token_response() if request.method == "POST"
            else httpx.Response(404)
        )

    with httpx.Client(transport=httpx.MockTransport(respond)) as http:
        with pytest.raises(SongNotFoundException):
            SpotifyClient(http, "test-id", SECRET).get_metadata(URL)


def test_invalid_token_response():
    with httpx.Client(transport=httpx.MockTransport(
        lambda request: httpx.Response(200, json={})
    )) as http:
        with pytest.raises(ExternalServiceException):
            SpotifyClient(http, "test-id", SECRET).get_metadata(URL)


def test_wrong_track_id_is_rejected():
    def respond(request):
        return (
            token_response() if request.method == "POST"
            else httpx.Response(200, json={**TRACK, "id": "other"})
        )

    with httpx.Client(transport=httpx.MockTransport(respond)) as http:
        with pytest.raises(ExternalServiceException):
            SpotifyClient(http, "test-id", SECRET).get_metadata(URL)


def test_missing_isrc_remains_unavailable():
    def respond(request):
        return (
            token_response() if request.method == "POST"
            else httpx.Response(200, json={**TRACK, "external_ids": {}})
        )

    with httpx.Client(transport=httpx.MockTransport(respond)) as http:
        metadata = SpotifyClient(http, "test-id", SECRET).get_metadata(URL)
        assert metadata["isrc"] is None


def test_timeout():
    def fail(request):
        raise httpx.ReadTimeout(SECRET, request=request)

    with httpx.Client(transport=httpx.MockTransport(fail)) as http:
        with pytest.raises(ExternalServiceException) as error:
            SpotifyClient(http, "test-id", SECRET).get_metadata(URL)
        assert SECRET not in str(error.value)


def test_other_services_do_not_trigger_authentication():
    def unexpected(request):
        pytest.fail("Unsupported links must not trigger Spotify requests")

    with httpx.Client(transport=httpx.MockTransport(unexpected)) as http:
        with pytest.raises(UnsupportedServiceException):
            SpotifyClient(http, "test-id", SECRET).get_metadata(
                "https://www.deezer.com/track/4603408"
            )
