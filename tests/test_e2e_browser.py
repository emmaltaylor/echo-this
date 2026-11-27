"""Optional end-to-end test: the real front end in a real browser against the real server.

Skipped automatically unless Playwright and its browser are installed:
    pip install playwright && python -m playwright install chromium
"""

import socket
import threading
import time

import pytest

pytest.importorskip("playwright.sync_api")
import uvicorn  # noqa: E402
from playwright.sync_api import sync_playwright  # noqa: E402

from backend.main import app  # noqa: E402

DEMO = "https://demo.echothis.test/track/"


@pytest.fixture(scope="module")
def base_url():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        port = s.getsockname()[1]
    server = uvicorn.Server(uvicorn.Config(app, host="127.0.0.1", port=port, log_level="error"))
    thread = threading.Thread(target=server.run, daemon=True)
    thread.start()
    for _ in range(100):
        if server.started:
            break
        time.sleep(0.05)
    yield f"http://127.0.0.1:{port}"
    server.should_exit = True
    thread.join(timeout=5)


@pytest.fixture(scope="module")
def page(base_url):
    with sync_playwright() as p:
        try:
            browser = p.chromium.launch()
        except Exception:  # browser not installed
            pytest.skip("Chromium is not installed for Playwright")
        pg = browser.new_page()
        yield pg
        browser.close()


def submit(page, base_url, url):
    page.goto(base_url + "/")
    page.fill("#song-url", url)
    page.click("#submit-button")
    page.wait_for_function("document.getElementById('submit-button').textContent.trim()==='Discover'", timeout=15000)


def test_frontend_unit_tests_pass(page, base_url):
    page.goto(base_url + "/tests/test.html")
    page.wait_for_function("document.getElementById('summary').textContent.includes('tests passed')")
    assert page.locator(".test-result.fail").count() == 0


def test_search_filter_and_limit(page, base_url):
    submit(page, base_url, DEMO + "neon-skyline")
    assert "Neon Skyline" in page.inner_text("#song-information")
    assert page.locator(".recommendation-card").count() == 7
    assert page.locator(".recommendation-card").first.inner_text().startswith("Afterglow")
    page.check("#filter-panel input[value=playlist]")
    page.check("#filter-panel input[value=bpm]")
    assert page.locator(".recommendation-card").count() == 2  # AND logic
    page.click("#clear-filters")
    assert page.locator(".recommendation-card").count() == 7


def test_errors_are_friendly(page, base_url):
    submit(page, base_url, "https://open.spotify.com/track/abc")
    assert page.inner_text("#error-message") == "This music service is not currently supported."
    submit(page, base_url, DEMO + "missing-song")
    assert page.inner_text("#error-message").startswith("We could not find this song")
    submit(page, base_url, DEMO + "slow-tide")  # and the user can simply try again
    assert page.locator("#error-message").is_hidden() and "Slow Tide" in page.inner_text("#song-information")


def test_missing_data_and_warnings(page, base_url):
    submit(page, base_url, DEMO + "ember")
    assert "BPM: Unavailable" in page.inner_text("#song-information")
    assert page.locator("#warning-message").is_visible()
