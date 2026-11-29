"""The shipped app (backend.main) runs end to end on the demo catalog."""

import pytest
from fastapi.testclient import TestClient

from backend.main import app
from backend.providers.demo import DEMO_SONGS, PREFIX, DemoProvider

client = TestClient(app, raise_server_exceptions=False)


def test_every_demo_song_resolves():
    p = DemoProvider()
    for s in DEMO_SONGS:
        assert p.resolve_song(PREFIX + s.id) == s


def test_demo_links_return_recommendations():
    for s in DEMO_SONGS:
        r = client.post("/api/recommendations", json={"song_url": PREFIX + s.id})
        assert r.status_code == 200
        assert r.json()["submitted_song"]["id"] == s.id


def test_demo_covers_all_three_tag_types():
    body = client.post("/api/recommendations", json={"song_url": PREFIX + "neon-skyline"}).json()
    types = {t for item in body["recommendations"] for t in item["match_tags"]}
    assert types == {"producer", "bpm", "playlist"}


def test_demo_unknown_song_and_other_service():
    assert client.post("/api/recommendations", json={"song_url": PREFIX + "zzz"}).json()["error"]["code"] == "SONG_NOT_FOUND"
    other = client.post("/api/recommendations", json={"song_url": "https://open.spotify.com/track/abc"})
    assert other.status_code == 400 and other.json()["error"]["code"] == "UNSUPPORTED_SERVICE"


def test_root_serves_frontend_folder():
    assert client.get("/").status_code == 200

def test_favicon_is_served():
    r = client.get("/favicon.ico")
    assert r.status_code == 200 and r.headers["content-type"].startswith("image/")
    assert len(r.content) > 100