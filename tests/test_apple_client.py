import httpx
import pytest

from backend.exceptions import (
    ExternalServiceException,
    SongNotFoundException,
    UnsupportedServiceException,
)
from backend.providers.apple import AppleMusicClient

ITEM = {
    "kind": "song",
    "trackId": 269573364,
    "trackName": "Billie Jean",
    "artistName": "Michael Jackson",
    "trackTimeMillis": 294000,
}
URL = (
    "https://music.apple.com/us/album/billie-jean/269572838"
    "?i=269573364"
)


def make_client(payload, status=200):
    return httpx.Client(transport=httpx.MockTransport(
        lambda request: httpx.Response(status, json=payload)
    ))


@pytest.mark.parametrize("url", [
    URL,
    "https://music.apple.com/us/song/billie-jean/269573364",
])
def test_looks_up_song_id_instead_of_album_id(url):
    def respond(request):
        assert request.url.host == "itunes.apple.com"
        assert request.url.params["id"] == "269573364"
        assert request.url.params["country"] == "us"
        return httpx.Response(200, json={"results": [ITEM]})

    with httpx.Client(transport=httpx.MockTransport(respond)) as http:
        metadata = AppleMusicClient(http).get_metadata(url)

    assert metadata["title"] == "Billie Jean"
    assert metadata["artist"] == "Michael Jackson"
    assert metadata["duration_ms"] == 294000
    assert metadata["source_url"] == url


@pytest.mark.parametrize("items", [
    [],
    [{**ITEM, "trackId": 123}],
    [{**ITEM, "kind": "music-video"}],
])
def test_requires_matching_song_id(items):
    with make_client({"results": items}) as http:
        with pytest.raises(SongNotFoundException):
            AppleMusicClient(http).get_metadata(URL)


@pytest.mark.parametrize("payload", [
    [],
    {},
    {"results": None},
])
def test_malformed_response(payload):
    with make_client(payload) as http:
        with pytest.raises(ExternalServiceException):
            AppleMusicClient(http).get_metadata(URL)


def test_service_failure():
    with make_client({}, 503) as http:
        with pytest.raises(ExternalServiceException):
            AppleMusicClient(http).get_metadata(URL)


def test_timeout():
    def fail(request):
        raise httpx.ReadTimeout("timeout", request=request)

    with httpx.Client(transport=httpx.MockTransport(fail)) as http:
        with pytest.raises(ExternalServiceException):
            AppleMusicClient(http).get_metadata(URL)


def test_other_services_are_not_sent_to_apple():
    def unexpected(request):
        pytest.fail("Unsupported link must not trigger an Apple request")

    with httpx.Client(transport=httpx.MockTransport(unexpected)) as http:
        with pytest.raises(UnsupportedServiceException):
            AppleMusicClient(http).get_metadata(
                "https://www.deezer.com/track/4603408"
            )


def test_incomplete_artist_metadata():
    with make_client({"results": [{**ITEM, "artistName": ""}]}) as http:
        with pytest.raises(ExternalServiceException):
            AppleMusicClient(http).get_metadata(URL)
