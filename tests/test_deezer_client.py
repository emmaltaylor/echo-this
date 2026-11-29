import httpx
import pytest

from backend.exceptions import ExternalServiceException, SongNotFoundException
from backend.providers.deezer import DeezerClient


def make_client(payload, status=200):
    return httpx.Client(transport=httpx.MockTransport(
        lambda request: httpx.Response(status, json=payload)
    ))


@pytest.mark.parametrize("raw, expected", [
    (117.1, 117.1),
    (0, None),
    (None, None),
    ("117.1", 117.1),
    (-1, None),
    ("bad", None),
    (True, None),
    (float("inf"), None),
])
def test_normalizes_bpm(raw, expected):
    payload = {
        "id": 4603408,
        "title": "Billie Jean",
        "artist": {"name": "Michael Jackson"},
        "isrc": "USSM19902991",
        "bpm": str(raw) if raw == float("inf") else raw,
    }
    with make_client(payload) as http:
        track = DeezerClient(http).get_track(4603408)

    assert track["bpm"] == expected
    assert track["isrc"] == "USSM19902991"
    assert track["link"] == "https://www.deezer.com/track/4603408"


@pytest.mark.parametrize("status", [429, 500, 503])
def test_http_failures(status):
    with make_client({}, status) as http:
        with pytest.raises(ExternalServiceException):
            DeezerClient(http).get_track(1)


def test_api_error_with_http_200():
    payload = {"error": {"code": 4, "message": "Quota exceeded"}}
    with make_client(payload) as http:
        with pytest.raises(ExternalServiceException):
            DeezerClient(http).get_track(1)


def test_no_data_error():
    payload = {"error": {"code": 800, "message": "no data"}}
    with make_client(payload) as http:
        with pytest.raises(SongNotFoundException):
            DeezerClient(http).get_track(1)


def test_incomplete_metadata():
    with make_client({"id": 1, "title": "Example"}) as http:
        with pytest.raises(ExternalServiceException):
            DeezerClient(http).get_track(1)


def test_timeout():
    def fail(request):
        raise httpx.ReadTimeout("test timeout", request=request)

    with httpx.Client(transport=httpx.MockTransport(fail)) as http:
        with pytest.raises(ExternalServiceException):
            DeezerClient(http).get_track(1)


def test_search_request_and_results():
    def respond(request):
        assert request.url.host == "api.deezer.com"
        assert request.url.params["q"] == (
            'artist:"Michael Jackson" track:"Billie Jean"'
        )
        return httpx.Response(200, json={"data": [{"id": 4603408}]})

    with httpx.Client(transport=httpx.MockTransport(respond)) as http:
        tracks = DeezerClient(http).search_tracks(
            "Billie Jean", "Michael Jackson"
        )
        assert tracks == [{"id": 4603408}]


def test_empty_search():
    with make_client({"data": []}) as http:
        assert DeezerClient(http).search_tracks("Unknown", "Unknown") == []


def test_malformed_json():
    with httpx.Client(transport=httpx.MockTransport(
        lambda request: httpx.Response(200, text="not JSON")
    )) as http:
        with pytest.raises(ExternalServiceException):
            DeezerClient(http).get_track(1)
