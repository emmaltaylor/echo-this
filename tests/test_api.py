"""API tests against the JSON contract (docs/mot/frontend/json_contract.md, docs/API.md)."""

import pytest
from fastapi.testclient import TestClient

from backend.app import create_app
from backend.models import Song
from tests import sample_data as d
from tests.fakes import FakeProvider

URL = "https://music.example.test/track/s0"
MISSING = "https://music.example.test/track/missing"
ENDPOINT = "/api/recommendations"


def make_client(provider, tmp_path, **kw):
    (tmp_path / "index.html").write_text("<!doctype html><title>Echo This</title><h1>Echo This</h1>")
    (tmp_path / "app.js").write_text("console.log('hi')")
    return TestClient(create_app(provider, frontend_dir=tmp_path, **kw), raise_server_exceptions=False)


@pytest.fixture
def client(provider, tmp_path):
    return make_client(provider, tmp_path)


def post(client, **body):
    """Send a request using the contract's field names (url -> song_url, match_types -> filters)."""
    if "url" in body:
        body["song_url"] = body.pop("url")
    if "match_types" in body:
        body["filters"] = body.pop("match_types")
    return client.post(ENDPOINT, json=body)


def assert_error(resp, status, code):
    assert resp.status_code == status
    body = resp.json()
    assert body["success"] is False
    err = body["error"]
    assert err["code"] == code
    assert isinstance(err["message"], str) and err["message"]
    return err["message"]


def titles(resp):
    return [r["song"]["title"] for r in resp.json()["recommendations"]]


# ---- basics ----
def test_health(client):
    assert client.get("/api/health").json() == {"status": "ok"}


def test_config(client):
    body = client.get("/api/config").json()
    assert body["default_limit"] == 20 and body["max_limit"] == 80
    assert {"value": "bpm", "label": "BPM Match"} in body["filters"]
    assert [f["value"] for f in body["filters"]] == ["producer", "bpm", "playlist"]


# ---- successful recommendation (contract shape) ----
def test_recommend_success_shape(client):
    resp = post(client, url=URL)
    assert resp.status_code == 200
    body = resp.json()
    assert body["success"] is True
    assert body["submitted_song"] == {"id": "s0", "title": "Midnight Drive", "artist": "The Echoes",
                                      "url": "https://example.test/s0", "bpm": 120, "producers": ["Pat Lee"]}
    assert titles(resp) == ["Juniper", "Amber Lights", "Blue Hour", "Daybreak", "Evergreen", "Harbor Lights"]
    assert body["warnings"] == [] and body["message"] is None and body["count"] == 6
    assert body["applied"] == {"filters": [], "limit": 20}
    top = body["recommendations"][0]
    assert set(top) == {"song", "match_tags"}
    assert top["match_tags"] == ["producer", "bpm", "playlist"]
    assert set(top["song"]) == {"id", "title", "artist", "url", "bpm", "producers"}


def test_every_recommendation_only_uses_contract_tag_names(client):
    tags = {t for r in post(client, url=URL).json()["recommendations"] for t in r["match_tags"]}
    assert tags <= {"producer", "bpm", "playlist"} and tags


def test_unknown_values_are_null(tmp_path):
    c = make_client(FakeProvider([d.SOURCE, Song("x", "X", "a", producers=("Pat Lee",)),
                                  Song("y", "Y", "a", bpm=121)], urls=d.URLS), tmp_path)
    songs = {r["song"]["id"]: r["song"] for r in post(c, url=URL).json()["recommendations"]}
    assert songs["x"]["bpm"] is None and songs["x"]["producers"] == ["Pat Lee"]
    assert songs["y"]["producers"] is None and songs["y"]["bpm"] == 121  # null, never [] (contract: array or null)


def test_url_whitespace_is_trimmed(client):
    assert post(client, url="  " + URL + " ").status_code == 200


# ---- filters and limits ----
def test_filter_single_and_multiple(client):
    one = post(client, url=URL, match_types=["playlist"])
    assert titles(one) == ["Juniper", "Harbor Lights"] and one.json()["applied"]["filters"] == ["playlist"]
    assert titles(post(client, url=URL, match_types=["bpm", "producer"])) == ["Juniper"]


def test_empty_filter_list_means_no_filter(client):
    assert titles(post(client, url=URL, match_types=[])) == titles(post(client, url=URL))


def test_duplicate_filters_are_ignored(client):
    assert post(client, url=URL, match_types=["bpm", "bpm"]).json()["applied"]["filters"] == ["bpm"]


def test_limit(client):
    body = post(client, url=URL, limit=2).json()
    assert body["count"] == 2 and body["applied"]["limit"] == 2


def test_limit_above_max_is_capped_and_reported(client):
    assert post(client, url=URL, limit=999).json()["applied"]["limit"] == 80


def test_empty_filter_result_is_success_with_friendly_message(tmp_path):
    c = make_client(FakeProvider([d.SOURCE, d.C_PRODUCER], urls=d.URLS), tmp_path)
    resp = post(c, url=URL, match_types=["bpm"])
    body = resp.json()
    assert resp.status_code == 200 and body["success"] is True  # empty is NOT an error (contract section 9)
    assert body["recommendations"] == [] and "filter" in body["message"].lower()


def test_no_recommendations_message_without_filters(tmp_path):
    c = make_client(FakeProvider([d.SOURCE], urls=d.URLS), tmp_path)
    body = post(c, url=URL).json()
    assert body["success"] is True and body["recommendations"] == []
    assert "couldn't find any recommendations" in body["message"]


def test_partial_failure_returns_results_with_warning(tmp_path):
    prov = FakeProvider([d.SOURCE, *d.ALL_CANDIDATES], playlists=d.PLAYLISTS, urls=d.URLS, fail_on={"get_playlist_peers"})
    body = post(make_client(prov, tmp_path), url=URL).json()
    assert body["success"] is True and any("Playlist Match" in w for w in body["warnings"])
    assert body["count"] > 0


# ---- friendly errors (contract section 8 codes) ----
@pytest.mark.parametrize("body", [{}, {"song_url": ""}, {"song_url": "   "}, {"song_url": None}, {"song_url": 42}, {"song_url": ["a"]}])
def test_missing_or_blank_url(client, body):
    msg = assert_error(client.post(ENDPOINT, json=body), 400, "INVALID_URL")
    assert "paste a song link" in msg.lower()


@pytest.mark.parametrize("bad", ["hello", "example.com", "ftp://music.example.test/x", "javascript:alert(1)", "https://"])
def test_malformed_urls_are_invalid_url(client, bad):
    assert_error(post(client, url=bad), 400, "INVALID_URL")


def test_url_too_long(client):
    assert_error(post(client, url="https://x.test/" + "a" * 3000), 400, "INVALID_URL")


def test_unsupported_service(client):
    msg = assert_error(post(client, url="https://nope.test/x"), 400, "UNSUPPORTED_SERVICE")
    assert "supported" in msg.lower()


def test_song_not_found(client):
    assert_error(post(client, url=MISSING), 404, "SONG_NOT_FOUND")


def test_external_service_failure_is_data_retrieval_failed(tmp_path):
    c = make_client(FakeProvider([d.SOURCE], urls=d.URLS, fail=True), tmp_path)
    msg = assert_error(post(c, url=URL), 502, "DATA_RETRIEVAL_FAILED")
    assert "fake outage" not in msg  # internal detail is not leaked


@pytest.mark.parametrize("limit", [0, -5, 2.5, "20", True, []])
def test_invalid_limit(client, limit):
    msg = assert_error(post(client, url=URL, limit=limit), 400, "INVALID_LIMIT")
    assert "1" in msg and "80" in msg


@pytest.mark.parametrize("filters", ["bpm", ["nope"], [5], [["x"]], {"a": 1}, ["BPM_MATCH"]])
def test_invalid_filters(client, filters):
    msg = assert_error(post(client, url=URL, match_types=filters), 400, "INVALID_FILTER")
    assert "producer" in msg and "bpm" in msg and "playlist" in msg


def test_malformed_json(client):
    resp = client.post(ENDPOINT, content="{not json", headers={"content-type": "application/json"})
    assert_error(resp, 400, "INVALID_REQUEST")


def test_body_must_be_an_object(client):
    assert_error(client.post(ENDPOINT, json=["x"]), 400, "INVALID_REQUEST")


def test_unknown_api_path_returns_json_404(client):
    assert_error(client.get("/api/nope"), 404, "NOT_FOUND")


def test_old_endpoint_name_is_gone(client):
    resp = client.post("/api/recommend", json={"song_url": URL})
    assert resp.status_code in (404, 405) and resp.json()["success"] is False


def test_wrong_method_is_friendly(client):
    resp = client.get(ENDPOINT)
    assert resp.status_code in (404, 405) and resp.json()["success"] is False


def test_unexpected_error_is_server_error_and_leaks_nothing(tmp_path):
    class Boom(FakeProvider):
        def resolve_song(self, url):
            raise RuntimeError("secret database password")

    c = make_client(Boom([d.SOURCE], urls=d.URLS), tmp_path)
    resp = post(c, url=URL)
    msg = assert_error(resp, 500, "SERVER_ERROR")
    assert "secret" not in resp.text and "try again" in msg.lower()


# ---- front end serving ----
def test_serves_index_at_root(client):
    resp = client.get("/")
    assert resp.status_code == 200 and "text/html" in resp.headers["content-type"]
    assert "Echo This" in resp.text


def test_serves_static_assets(client):
    assert client.get("/app.js").status_code == 200


def test_missing_page_is_friendly_html(client):
    resp = client.get("/nothing-here")
    assert resp.status_code == 404 and "text/html" in resp.headers["content-type"]
    assert "not found" in resp.text.lower()


def test_api_works_without_a_frontend_folder(provider, tmp_path):
    c = TestClient(create_app(provider, frontend_dir=tmp_path / "does-not-exist"))
    assert c.get("/api/health").status_code == 200
    assert c.get("/").status_code == 404


def test_api_routes_are_not_shadowed_by_static_files(client):
    assert client.get("/api/health").headers["content-type"].startswith("application/json")
