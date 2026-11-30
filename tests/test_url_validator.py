import pytest

from backend.exceptions import InvalidUrlException, UnsupportedServiceException
from backend.url_validator import UrlValidator


@pytest.mark.parametrize("url", [
    "https://open.spotify.com/track/0123456789ABCDEFGHIJKL?si=test",
    " https://open.spotify.com/intl-en/track/0123456789ABCDEFGHIJKL ",
    "https://www.youtube.com/watch?v=abcdefghijk&t=10",
    "https://music.youtube.com/watch?v=abcdefghijk&list=test",
    "https://youtu.be/abcdefghijk?si=test",
    "https://music.apple.com/us/album/example/123?i=456",
    "https://music.apple.com/us/song/example/456",
    "https://www.deezer.com/en/track/4603408",
    "https://www.deezer.com/track/4603408",
])
def test_accepts_song_formats_without_network(url):
    assert UrlValidator().validate(url) is None


@pytest.mark.parametrize("url", [
    "",
    None,
    123,
    "not a url",
    "ftp://youtu.be/abcdefghijk",
    "https://user:password@youtu.be/abcdefghijk",
    "https://youtu.be:443/abcdefghijk",
    "https://youtu.be:bad/abcdefghijk",
    "https://youtu.be:/abcdefghijk",
    "https://youtu.be/abc defghijk",
    "https://youtu.be/abc\ndefghijk",
    "https://[broken/track/1",
    "https://open.spotify.com/album/0123456789ABCDEFGHIJKL",
    "https://open.spotify.com/track/short",
    "https://www.youtube.com/playlist?list=abc",
    "https://www.youtube.com/watch?v=short",
    "https://www.youtube.com/watch?v=abcdefghijk&v=ABCDEFGHIJK",
    "https://music.apple.com/us/album/example/123",
    "https://www.deezer.com/artist/123",
    "https://youtu.be/abcdefghijk?x=" + "a" * 2048,
])
def test_rejects_invalid_or_non_song_links(url):
    with pytest.raises(InvalidUrlException):
        UrlValidator().validate(url)


@pytest.mark.parametrize("url", [
    "https://example.com/track/1",
    "https://open.spotify.com.evil.test/track/1",
    "https://fakeopen.spotify.com/track/1",
    "http://127.0.0.1/track/1",
])
def test_rejects_unsupported_hosts(url):
    with pytest.raises(UnsupportedServiceException):
        UrlValidator().validate(url)
