from backend.providers.cross_resolver import CrossServiceSongResolver
from backend.providers.spotify import SpotifyClient
from backend.providers.apple import AppleMusicClient
from backend.providers.youtube import YouTubeClient
"""Run: uvicorn backend.live_main:create_live_app --factory --port 8001."""

from contextlib import asynccontextmanager
import os
from pathlib import Path
import threading
import time

from dotenv import dotenv_values
import httpx

from backend.app import create_app
from backend.url_validator import UrlValidator
from backend.providers.cached import CachedMusicProvider
from backend.providers.deezer import DeezerClient
from backend.providers.lastfm import LastFmClient
from backend.providers.live import LiveMusicProvider
from backend.providers.musicbrainz import MusicBrainzClient
from backend.providers.resolver import DeezerSongResolver
from backend.providers.playlists import DeezerPlaylistLookup


class RequestThrottle:
    def __init__(self, *, clock=time.monotonic, sleep=time.sleep):
        self.clock = clock
        self.sleep = sleep
        self.last = {}
        self.lock = threading.Lock()

    def __call__(self, request):
        host = request.url.host
        interval = 1.1 if host == "musicbrainz.org" else 0.25
        with self.lock:
            if host in self.last:
                delay = interval - (self.clock() - self.last[host])
                if delay > 0:
                    self.sleep(delay)
            self.last[host] = self.clock()


def create_live_app(env_file=None):
    path = (
        Path(env_file)
        if env_file is not None
        else Path(__file__).resolve().parent.parent / ".env"
    )
    config = dotenv_values(path)

    def setting(name, default=""):
        return os.environ.get(name, config.get(name) or default).strip()

    key = setting("LASTFM_API_KEY")
    if not key:
        raise RuntimeError(
            "Set LASTFM_API_KEY in your project's .env file."
        )

    try:
        limit = int(setting("ECHO_MAX_CANDIDATES", "20"))
        if not 1 <= limit <= 80:
            raise ValueError
    except ValueError:
        raise RuntimeError(
            "ECHO_MAX_CANDIDATES must be an integer from 1 to 80."
        ) from None

    http = httpx.Client(
        event_hooks={"request": [RequestThrottle()]}
    )
    try:
        deezer = DeezerClient(http)
        musicbrainz = MusicBrainzClient(http)
        musicbrainz.USER_AGENT = setting(
            "MUSICBRAINZ_USER_AGENT", MusicBrainzClient.USER_AGENT
        )
        lastfm = LastFmClient(http, key)
        deezer_resolver = DeezerSongResolver(deezer, musicbrainz)
        client_id = setting("SPOTIFY_CLIENT_ID")
        client_secret = setting("SPOTIFY_CLIENT_SECRET")
        if bool(client_id) != bool(client_secret):
            raise RuntimeError(
                "Set both SPOTIFY_CLIENT_ID and SPOTIFY_CLIENT_SECRET, "
                "or leave both blank."
            )
        spotify = (
            SpotifyClient(http, client_id, client_secret)
            if client_id and client_secret else None
        )
        resolver = CrossServiceSongResolver(
            deezer_resolver, deezer, spotify,
            apple=AppleMusicClient(http), youtube=YouTubeClient(http),
        )
        provider = CachedMusicProvider(
            LiveMusicProvider(resolver, deezer, lastfm, limit, playlists=DeezerPlaylistLookup(deezer))
        )
        app = create_app(provider, validator=UrlValidator())
    except Exception:
        http.close()
        raise

    @asynccontextmanager
    async def lifespan(app):
        try:
            yield
        finally:
            http.close()

    app.router.lifespan_context = lifespan
    app.state.music_http = http
    return app
