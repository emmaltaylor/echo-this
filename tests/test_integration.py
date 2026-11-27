"""Integration tests: real HTTP requests through the whole stack
(endpoint -> service -> criteria -> ranker -> filter -> JSON), using the fake provider.
"""

import itertools
import json
from concurrent.futures import ThreadPoolExecutor

import pytest
from fastapi.testclient import TestClient

from backend.app import create_app
from backend.criteria import BpmCriterion, PlaylistCriterion, ProducerCriterion
from backend.criteria.base import MatchCriterion
from backend.exceptions import ExternalServiceException
from backend.main import app as demo_app
from backend.models import MatchTag, MatchType as M, Song
from backend.providers.demo import DEMO_SONGS, PREFIX
from tests import sample_data as d
from tests.fakes import FakeProvider
from tests.test_all_rules_together import EXPECTED

URL = "https://music.example.test/track/s0"
MISSING = "https://music.example.test/track/missing"
ALL_TYPES = [M.PRODUCER_MATCH, M.BPM_MATCH, M.PLAYLIST_MATCH]


def client_for(provider, **kw):
    return TestClient(create_app(provider, frontend_dir=None, **kw), raise_server_exceptions=False)


def full_provider(**kw):
    return FakeProvider([d.SOURCE, *d.ALL_CANDIDATES], playlists=d.PLAYLISTS, urls=d.URLS, **kw)


@pytest.fixture
def prov():
    return full_provider()


@pytest.fixture
def client(prov):
    return client_for(prov)


SHORT = {"PRODUCER_MATCH": "producer", "BPM_MATCH": "bpm", "PLAYLIST_MATCH": "playlist"}


def ask(client, **body):
    """POST using the JSON contract: url -> song_url, match_types -> filters (lowercase names)."""
    if "url" in body:
        body["song_url"] = body.pop("url")
    if "match_types" in body:
        body["filters"] = [SHORT.get(m, m) for m in body.pop("match_types")]
    return client.post("/api/recommendations", json=body)


def ids(resp):
    return [i["song"]["id"] for i in resp.json()["recommendations"]]


# =========================== a complete user journey ===========================
def test_user_journey_submit_filter_combine_clear_resize(client):
    everything = ask(client, url=URL)
    assert everything.status_code == 200 and everything.json()["count"] == 6

    playlist_only = ask(client, url=URL, match_types=["PLAYLIST_MATCH"])
    assert ids(playlist_only) == ["c_all", "c_playlist"]

    combined = ask(client, url=URL, match_types=["PLAYLIST_MATCH", "BPM_MATCH"])
    assert ids(combined) == ["c_all"]

    cleared = ask(client, url=URL, match_types=[])
    assert cleared.json()["recommendations"] == everything.json()["recommendations"]

    smaller = ask(client, url=URL, limit=3)
    assert ids(smaller) == ids(everything)[:3]


# =========================== every filter combination ===========================
def expected_ids(selected):
    wanted = set(selected)
    cands = [c for c in d.ALL_CANDIDATES if EXPECTED[c.id] and wanted <= EXPECTED[c.id]]
    cands.sort(key=lambda c: (-len(EXPECTED[c.id]), c.title.casefold()))
    return [c.id for c in cands]


SUBSETS = [list(c) for n in range(0, 4) for c in itertools.combinations(ALL_TYPES, n)]


@pytest.mark.parametrize("subset", SUBSETS, ids=lambda s: "+".join(t.value[:4] for t in s) or "none")
def test_every_filter_combination_returns_exactly_the_matching_songs(client, subset):
    resp = ask(client, url=URL, match_types=[t.value for t in subset])
    assert resp.status_code == 200
    assert ids(resp) == expected_ids(subset)
    for item in resp.json()["recommendations"]:  # every returned song really carries all selected tags
        assert {SHORT[t.value] for t in subset} <= set(item["match_tags"])


# =========================== no results ===========================
def test_no_candidates_at_all(tmp_path):
    body = ask(client_for(FakeProvider([d.SOURCE], urls=d.URLS)), url=URL).json()
    assert body["recommendations"] == [] and body["warnings"] == [] and "couldn't find any recommendations" in body["message"]


def test_candidates_exist_but_none_match():
    prov = FakeProvider([d.SOURCE, d.C_OTHER_PRODUCER, d.C_BPM_OVER, d.C_NO_DATA], urls=d.URLS)
    body = ask(client_for(prov), url=URL).json()
    assert body["recommendations"] == [] and body["message"]


def test_filter_excluding_everything_gives_filter_message(client):
    # no candidate in the sample data has BPM + playlist but not producer... use an impossible AND instead
    prov = FakeProvider([d.SOURCE, d.C_PRODUCER, d.C_BPM_EXACT_PLUS], urls=d.URLS)
    body = ask(client_for(prov), url=URL, match_types=["PRODUCER_MATCH", "BPM_MATCH"]).json()
    assert body["recommendations"] == [] and "filter" in body["message"].lower()


def test_no_results_is_not_an_error_status(client):
    prov = FakeProvider([d.SOURCE], urls=d.URLS)
    assert ask(client_for(prov), url=URL).status_code == 200


# =========================== partial data ===========================
def test_source_without_bpm(prov):
    src = Song("s0", "Midnight Drive", "The Echoes", producers=("Pat Lee",))
    body = ask(client_for(FakeProvider([src, *d.ALL_CANDIDATES], playlists=d.PLAYLISTS, urls=d.URLS)), url=URL).json()
    assert any("BPM Match" in w for w in body["warnings"])
    assert all("bpm" not in i["match_tags"] for i in body["recommendations"])
    assert body["count"] > 0


def test_source_without_producers():
    src = Song("s0", "Midnight Drive", "The Echoes", bpm=120)
    body = ask(client_for(FakeProvider([src, *d.ALL_CANDIDATES], playlists=d.PLAYLISTS, urls=d.URLS)), url=URL).json()
    assert any("Producer Match" in w for w in body["warnings"])
    assert all("producer" not in i["match_tags"] for i in body["recommendations"])


def test_source_in_no_playlist():
    prov = FakeProvider([d.SOURCE, *d.ALL_CANDIDATES], playlists=[], urls=d.URLS)
    body = ask(client_for(prov), url=URL).json()
    assert any("Playlist Match" in w for w in body["warnings"])
    assert all("playlist" not in i["match_tags"] for i in body["recommendations"])


def test_source_with_no_data_at_all_returns_empty_with_all_warnings():
    src = Song("s0", "Midnight Drive", "The Echoes")
    prov = FakeProvider([src, *d.ALL_CANDIDATES], playlists=[], urls=d.URLS)
    body = ask(client_for(prov), url=URL).json()
    assert body["recommendations"] == [] and len(body["warnings"]) == 3


def test_playlist_service_down_but_everything_else_works():
    body = ask(client_for(full_provider(fail_on={"get_playlist_peers"})), url=URL).json()
    assert any("Playlist Match" in w for w in body["warnings"])
    assert [i["song"]["id"] for i in body["recommendations"]] == \
        ["c_all", "c_producer", "c_prod_case", "c_bpm_125", "c_bpm_115"]
    assert all("playlist" not in i["match_tags"] for i in body["recommendations"])


def test_filtering_by_an_unavailable_type_returns_empty_not_wrong_matches():
    c = client_for(full_provider(fail_on={"get_playlist_peers"}))
    body = ask(c, url=URL, match_types=["PLAYLIST_MATCH"]).json()
    assert body["recommendations"] == [] and body["warnings"]


def test_candidates_with_missing_fields_are_still_handled():
    odd = [Song("n1", "No Data", "x"), Song("n2", "Only BPM", "x", bpm=121), Song("n3", "Only Producer", "x", producers=("Pat Lee",))]
    body = ask(client_for(FakeProvider([d.SOURCE, *odd], urls=d.URLS)), url=URL).json()
    assert [i["song"]["id"] for i in body["recommendations"]] == ["n2", "n3"]


# =========================== service down / recovery ===========================
@pytest.mark.parametrize("fail_on", [{"resolve_song"}, {"find_candidates"}, None])
def test_service_down_returns_502_with_friendly_message(fail_on):
    prov = full_provider(fail=fail_on is None, fail_on=fail_on)
    resp = ask(client_for(prov), url=URL)
    assert resp.status_code == 502
    err = resp.json()["error"]
    assert err["code"] == "DATA_RETRIEVAL_FAILED" and "fake outage" not in err["message"]


def test_user_can_retry_after_an_outage_without_restarting(prov, client):
    prov.fail = True
    assert ask(client, url=URL).status_code == 502
    prov.fail = False
    assert ask(client, url=URL).status_code == 200


def test_user_can_retry_after_a_bad_link(client):
    assert ask(client, url="https://nope.test/x").status_code == 400
    assert ask(client, url=MISSING).status_code == 404
    assert ask(client, url=URL).status_code == 200


def test_criterion_failing_midway_is_reported_not_fatal():
    class Flaky(MatchCriterion):
        calls = 0
        type = M.PLAYLIST_MATCH

        def can_evaluate(self, s, c):
            return True

        def evaluate(self, s, c):
            Flaky.calls += 1
            if Flaky.calls > 2:
                raise ExternalServiceException("boom")
            return MatchTag(M.PLAYLIST_MATCH)

    c = client_for(full_provider(), criteria=[BpmCriterion(), Flaky()])
    body = ask(c, url=URL).json()
    assert resp_ok(body) and any("Playlist Match" in w for w in body["warnings"])
    assert all(i["match_tags"] == ["bpm"] for i in body["recommendations"])


def resp_ok(body):
    return "recommendations" in body


# =========================== wiring and determinism ===========================
def test_custom_criteria_list_is_respected():
    c = client_for(full_provider(), criteria=[BpmCriterion()])
    types = {t for i in ask(c, url=URL).json()["recommendations"] for t in i["match_tags"]}
    assert types == {"bpm"}


def test_repeated_requests_return_identical_json(client):
    a, b = ask(client, url=URL), ask(client, url=URL)
    assert a.text == b.text


def test_provider_order_does_not_change_the_response():
    songs = [d.SOURCE, *d.ALL_CANDIDATES]
    a = ask(client_for(FakeProvider(songs, playlists=d.PLAYLISTS, urls=d.URLS)), url=URL)
    b = ask(client_for(FakeProvider(list(reversed(songs)), playlists=d.PLAYLISTS, urls=d.URLS)), url=URL)
    assert a.json() == b.json()


def test_source_never_appears_in_results(client):
    for filters in ([], ["BPM_MATCH"], ["PRODUCER_MATCH"], ["PLAYLIST_MATCH"]):
        assert "s0" not in ids(ask(client, url=URL, match_types=filters))


def test_parallel_requests_all_succeed_with_the_same_answer(prov):
    app = create_app(prov, frontend_dir=None)

    def one(_):
        r = TestClient(app).post("/api/recommendations", json={"song_url": URL, "limit": 4})
        return r.status_code, r.text

    with ThreadPoolExecutor(8) as pool:
        results = list(pool.map(one, range(24)))
    assert {s for s, _ in results} == {200}
    assert len({t for _, t in results}) == 1


# =========================== bigger catalogs and ties ===========================
@pytest.fixture
def big_client():
    songs = [Song(f"c{i:03d}", f"Track {i:03d}", "x", bpm=120) for i in range(100)]
    return client_for(FakeProvider([d.SOURCE, *songs], urls=d.URLS), criteria=[BpmCriterion()])


def test_big_catalog_default_20_and_alphabetical_ties(big_client):
    resp = ask(big_client, url=URL)
    assert ids(resp) == [f"c{i:03d}" for i in range(20)]


def test_big_catalog_max_80_and_cap(big_client):
    assert len(ids(ask(big_client, url=URL, limit=80))) == 80
    assert len(ids(ask(big_client, url=URL, limit=1000))) == 80


def test_limit_cuts_through_a_tie_alphabetically(big_client):
    assert ids(ask(big_client, url=URL, limit=3)) == ["c000", "c001", "c002"]


# =========================== text handling ===========================
def test_unicode_titles_round_trip():
    song = Song("u1", "Café del Mar ♪ 夜", "Ångström & Sons", bpm=121, producers=("Zoë",))
    c = client_for(FakeProvider([d.SOURCE, song], urls=d.URLS), criteria=[BpmCriterion()])
    resp = ask(c, url=URL)
    assert resp.status_code == 200
    item = json.loads(resp.content.decode("utf-8"))["recommendations"][0]["song"]
    assert item["title"] == "Café del Mar ♪ 夜" and item["artist"] == "Ångström & Sons"


# =========================== the shipped demo app ===========================
DEMO = TestClient(demo_app, raise_server_exceptions=False)
DEMO_SUBSETS = [[t.value for t in s] for s in SUBSETS]


@pytest.mark.parametrize("song", DEMO_SONGS, ids=lambda s: s.id)
@pytest.mark.parametrize("subset", DEMO_SUBSETS, ids=lambda s: "+".join(x[:4] for x in s) or "none")
def test_demo_app_invariants_for_every_song_and_filter(song, subset):
    names = [SHORT[x] for x in subset]
    resp = DEMO.post("/api/recommendations", json={"song_url": PREFIX + song.id, "filters": names, "limit": 80})
    assert resp.status_code == 200
    body = resp.json()
    assert body["success"] is True and body["submitted_song"]["id"] == song.id
    items = body["recommendations"]
    assert song.id not in [i["song"]["id"] for i in items]                      # source excluded
    assert len({i["song"]["id"] for i in items}) == len(items)                   # no duplicates
    counts = [len(i["match_tags"]) for i in items]
    assert counts == sorted(counts, reverse=True)                                 # most matches first
    for a, b in zip(items, items[1:]):                                           # ties alphabetical
        if len(a["match_tags"]) == len(b["match_tags"]):
            assert a["song"]["title"].casefold() <= b["song"]["title"].casefold()
    for i in items:
        assert len(i["match_tags"]) >= 1 and len(set(i["match_tags"])) == len(i["match_tags"])
        assert set(names) <= set(i["match_tags"])                                # AND filter honoured
    assert (body["message"] is not None) == (items == [])
