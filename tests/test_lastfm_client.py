import httpx
import pytest

from backend.exceptions import ExternalServiceException
from backend.providers.lastfm import LastFmClient

KEY = "test-only-key"
TRACK = {
    "name": "Beat It",
    "artist": {"name": "Michael Jackson"},
    "mbid": "",
}


def make_client(payload, status=200):
    return httpx.Client(transport=httpx.MockTransport(
        lambda request: httpx.Response(status, json=payload)
    ))


def test_similar_tracks_and_request():
    def respond(request):
        assert request.url.params["method"] == "track.getSimilar"
        assert request.url.params["api_key"] == KEY
        assert request.url.params["track"] == "Billie Jean"
        assert request.url.params["artist"] == "Michael Jackson"
        assert request.url.params["limit"] == "10"
        return httpx.Response(
            200, json={"similartracks": {"track": [TRACK]}}
        )

    with httpx.Client(transport=httpx.MockTransport(respond)) as http:
        result = LastFmClient(http, KEY).get_similar(
            "Billie Jean", "Michael Jackson", 10
        )
        assert result == [TRACK]


def test_empty_results():
    with make_client({"similartracks": {"track": []}}) as http:
        assert LastFmClient(http, KEY).get_similar("Unknown", "Unknown") == []


def test_single_track_object():
    with make_client({"similartracks": {"track": TRACK}}) as http:
        result = LastFmClient(http, KEY).get_similar(
            "Billie Jean", "Michael Jackson"
        )
        assert result == [TRACK]


@pytest.mark.parametrize("code", [10, 11, 29])
def test_api_errors_do_not_expose_key(code):
    payload = {"error": code, "message": "Rejected " + KEY}
    with make_client(payload) as http:
        with pytest.raises(ExternalServiceException) as error:
            LastFmClient(http, KEY).get_similar(
                "Billie Jean", "Michael Jackson"
            )
        assert KEY not in str(error.value)


@pytest.mark.parametrize("status", [429, 503])
def test_http_errors_do_not_expose_key(status):
    with make_client({}, status) as http:
        with pytest.raises(ExternalServiceException) as error:
            LastFmClient(http, KEY).get_similar(
                "Billie Jean", "Michael Jackson"
            )
        assert KEY not in str(error.value)


def test_timeout():
    def fail(request):
        raise httpx.ReadTimeout("Failed with " + KEY, request=request)

    with httpx.Client(transport=httpx.MockTransport(fail)) as http:
        with pytest.raises(ExternalServiceException) as error:
            LastFmClient(http, KEY).get_similar(
                "Billie Jean", "Michael Jackson"
            )
        assert KEY not in str(error.value)


def test_malformed_json():
    with httpx.Client(transport=httpx.MockTransport(
        lambda request: httpx.Response(200, text="not JSON")
    )) as http:
        with pytest.raises(ExternalServiceException):
            LastFmClient(http, KEY).get_similar(
                "Billie Jean", "Michael Jackson"
            )


@pytest.mark.parametrize("payload", [
    {},
    {"similartracks": {"track": [123]}},
])
def test_malformed_data(payload):
    with make_client(payload) as http:
        with pytest.raises(ExternalServiceException):
            LastFmClient(http, KEY).get_similar(
                "Billie Jean", "Michael Jackson"
            )


@pytest.mark.parametrize("key", ["", "   "])
def test_missing_key(key):
    with make_client({}) as http:
        with pytest.raises(ExternalServiceException):
            LastFmClient(http, key).get_similar(
                "Billie Jean", "Michael Jackson"
            )
