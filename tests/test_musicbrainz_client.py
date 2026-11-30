import httpx
import pytest

from backend.exceptions import ExternalServiceException
from backend.providers.musicbrainz import MusicBrainzClient

MBID = "f980fc14-e29b-481d-ad3a-5ed9b4ab6340"
ISRC = "USSM19902991"


class FakeClock:
    def __init__(self):
        self.now = 0
        self.waits = []

    def clock(self):
        return self.now

    def sleep(self, delay):
        self.waits.append(delay)
        self.now += delay


def setup_client(handler):
    timer = FakeClock()
    http = httpx.Client(transport=httpx.MockTransport(handler))
    client = MusicBrainzClient(
        http, clock=timer.clock, sleep=timer.sleep
    )
    return http, client, timer


def test_isrc_producers_and_throttling():
    times = []

    def respond(request):
        times.append(timer.now)
        assert request.headers["User-Agent"].startswith("EchoThis/")

        if "/isrc/" in request.url.path:
            assert request.url.path.endswith(ISRC)
            return httpx.Response(
                200, json={"recordings": [{"id": MBID}]}
            )

        assert request.url.params["inc"] == "artist-rels"
        return httpx.Response(200, json={"relations": [
            {"type": "producer", "artist": {"name": "Quincy Jones"}},
            {"type": "producer", "artist": {"name": "Michael Jackson"}},
            {"type": "producer", "artist": {"name": "quincy jones"}},
            {"type": "performer", "artist": {"name": "Other Artist"}},
        ]})

    http, client, timer = setup_client(respond)
    with http:
        assert client.get_producers("us-sm1-99-02991") == (
            "Michael Jackson", "Quincy Jones"
        )
    assert times == [0, 1.1]


@pytest.mark.parametrize("isrc", [None, "", "not-an-isrc"])
def test_missing_or_invalid_isrc_does_not_call_api(isrc):
    def unexpected(request):
        pytest.fail("No HTTP call should be made")

    http, client, timer = setup_client(unexpected)
    with http:
        assert client.get_producers(isrc) == ()


@pytest.mark.parametrize("recordings", [
    [],
    [{"id": MBID}, {"id": MBID}],
])
def test_missing_or_ambiguous_recording(recordings):
    http, client, timer = setup_client(
        lambda request: httpx.Response(
            200, json={"recordings": recordings}
        )
    )
    with http:
        assert client.get_producers(ISRC) == ()


def test_no_producer_credits():
    def respond(request):
        if "/isrc/" in request.url.path:
            payload = {"recordings": [{"id": MBID}]}
        else:
            payload = {"relations": []}
        return httpx.Response(200, json=payload)

    http, client, timer = setup_client(respond)
    with http:
        assert client.get_producers(ISRC) == ()


def test_not_found():
    http, client, timer = setup_client(
        lambda request: httpx.Response(404)
    )
    with http:
        assert client.get_producers(ISRC) == ()


@pytest.mark.parametrize("status", [429, 503])
def test_service_failure(status):
    http, client, timer = setup_client(
        lambda request: httpx.Response(status)
    )
    with http:
        with pytest.raises(ExternalServiceException):
            client.get_producers(ISRC)


def test_timeout():
    def fail(request):
        raise httpx.ReadTimeout("Timed out", request=request)

    http, client, timer = setup_client(fail)
    with http:
        with pytest.raises(ExternalServiceException):
            client.get_producers(ISRC)


def test_malformed_json():
    http, client, timer = setup_client(
        lambda request: httpx.Response(200, text="bad JSON")
    )
    with http:
        with pytest.raises(ExternalServiceException):
            client.get_producers(ISRC)


def test_retries_503_then_recovers():
    calls = []

    def respond(request):
        calls.append(request.url.path)
        if len(calls) == 1:
            return httpx.Response(503)
        if "/isrc/" in request.url.path:
            return httpx.Response(
                200, json={"recordings": [{"id": MBID}]}
            )
        return httpx.Response(200, json={"relations": [
            {"type": "producer", "artist": {"name": "Quincy Jones"}}
        ]})

    http, client, timer = setup_client(respond)
    with http:
        assert client.get_producers(ISRC) == ("Quincy Jones",)
    assert len(calls) == 3


def test_persistent_outage_is_bounded_and_pauses_further_calls():
    calls = []

    def respond(request):
        calls.append(request.url.path)
        return httpx.Response(503)

    http, client, timer = setup_client(respond)
    with http:
        with pytest.raises(ExternalServiceException):
            client.get_producers(ISRC)
        with pytest.raises(ExternalServiceException):
            client.get_producers(ISRC)
    assert len(calls) == 3


def test_long_retry_after_does_not_retry_early():
    calls = []

    def respond(request):
        calls.append(request.url.path)
        return httpx.Response(429, headers={"Retry-After": "60"})

    http, client, timer = setup_client(respond)
    with http:
        with pytest.raises(ExternalServiceException):
            client.get_producers(ISRC)
        timer.now = 59
        with pytest.raises(ExternalServiceException):
            client.get_producers(ISRC)
    assert len(calls) == 1
