import httpx
import pytest

from backend.exceptions import (
    ExternalServiceException,
    SongNotFoundException,
    UnsupportedServiceException,
)
from backend.providers.youtube import YouTubeClient

VIDEO_ID = "Zi_XLOBDo_Y"
URL = "https://www.youtube.com/watch?v=" + VIDEO_ID


def make_client(
    title="Michael Jackson - Billie Jean (Official Video)", status=200
):
    return httpx.Client(transport=httpx.MockTransport(
        lambda request: httpx.Response(status, json={
            "title": title,
            "author_name": "michaeljacksonVEVO",
        })
    ))


@pytest.mark.parametrize("url", [
    URL,
    "https://youtu.be/" + VIDEO_ID,
    "https://music.youtube.com/watch?v=" + VIDEO_ID,
])
def test_normalizes_video_links(url):
    def respond(request):
        assert request.url.host == "www.youtube.com"
        assert request.url.path == "/oembed"
        assert request.url.params["url"] == URL
        return httpx.Response(200, json={
            "title": "Michael Jackson - Billie Jean (Official Video)"
        })

    with httpx.Client(transport=httpx.MockTransport(respond)) as http:
        result = YouTubeClient(http).get_metadata(url)

    assert result["title"] == "Billie Jean"
    assert result["artist"] == "Michael Jackson"
    assert result["video_id"] == VIDEO_ID
    if "music.youtube.com" in url:
        assert result["source_url"].startswith(
            "https://music.youtube.com/"
        )


@pytest.mark.parametrize("suffix", [
    "(Official Video)", "[Official Audio]", "(Lyric Video)",
])
def test_removes_presentation_suffixes(suffix):
    with make_client("Michael Jackson - Billie Jean " + suffix) as http:
        assert YouTubeClient(http).get_metadata(URL)["title"] == "Billie Jean"


def test_preserves_live_version_label():
    with make_client("Michael Jackson - Billie Jean (Live)") as http:
        assert YouTubeClient(http).get_metadata(URL)["title"] == (
            "Billie Jean (Live)"
        )


def test_does_not_assume_channel_is_artist():
    with make_client("Billie Jean") as http:
        with pytest.raises(SongNotFoundException):
            YouTubeClient(http).get_metadata(URL)


def test_other_services_are_rejected_without_request():
    def unexpected(request):
        pytest.fail("Unsupported link must not trigger a request")

    with httpx.Client(transport=httpx.MockTransport(unexpected)) as http:
        with pytest.raises(UnsupportedServiceException):
            YouTubeClient(http).get_metadata(
                "https://www.deezer.com/track/4603408"
            )


def test_unavailable_video():
    with make_client(status=404) as http:
        with pytest.raises(SongNotFoundException):
            YouTubeClient(http).get_metadata(URL)


def test_service_failure():
    with make_client(status=503) as http:
        with pytest.raises(ExternalServiceException):
            YouTubeClient(http).get_metadata(URL)


def test_malformed_json():
    with httpx.Client(transport=httpx.MockTransport(
        lambda request: httpx.Response(200, text="not JSON")
    )) as http:
        with pytest.raises(ExternalServiceException):
            YouTubeClient(http).get_metadata(URL)


def test_missing_title():
    with make_client(title=None) as http:
        with pytest.raises(ExternalServiceException):
            YouTubeClient(http).get_metadata(URL)


@pytest.mark.parametrize("separator", ["–", "—"])
def test_handles_unicode_title_separator(separator):
    with make_client(
        f"Michael Jackson {separator} Billie Jean"
    ) as http:
        assert YouTubeClient(http).get_metadata(URL)["artist"] == (
            "Michael Jackson"
        )


@pytest.mark.parametrize("suffix", [
    "[Video Oficial]", "(Video Oficial)", "[Vídeo Oficial]", "[Audio Oficial]",
])
def test_removes_spanish_presentation_suffixes(suffix):
    with make_client("Fuerza Regida - EXCESOS " + suffix) as http:
        result = YouTubeClient(http).get_metadata(URL)
    assert result["title"] == "EXCESOS"
    assert result["artist"] == "Fuerza Regida"


@pytest.mark.parametrize("version", ["(En Vivo)", "(Remix)"])
def test_preserves_version_before_spanish_video_label(version):
    with make_client(
        f"Fuerza Regida - EXCESOS {version} [Video Oficial]"
    ) as http:
        result = YouTubeClient(http).get_metadata(URL)
    assert result["title"] == f"EXCESOS {version}"
