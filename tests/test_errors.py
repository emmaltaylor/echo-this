"""Unit tests for the error handlers, on a tiny app so every branch is reached."""

import pytest
from fastapi import FastAPI, HTTPException
from fastapi.testclient import TestClient

from backend.errors import GENERIC_MESSAGE, ApiError, error_body, register_error_handlers
from backend.exceptions import (EchoThisException, ExternalServiceException, InvalidUrlException,
                                SongNotFoundException, UnsupportedServiceException)


class UnmappedError(EchoThisException):
    """A domain exception the handler has no specific status for."""


@pytest.fixture
def client():
    app = FastAPI()
    register_error_handlers(app)

    @app.get("/api/invalid")
    def invalid():
        raise InvalidUrlException(user_message="bad link")

    @app.get("/api/unsupported")
    def unsupported():
        raise UnsupportedServiceException()

    @app.get("/api/missing")
    def missing():
        raise SongNotFoundException()

    @app.get("/api/down")
    def down():
        raise ExternalServiceException()

    @app.get("/api/unmapped")
    def unmapped():
        raise UnmappedError()

    @app.get("/api/api-error")
    def api_error():
        raise ApiError(409, "CONFLICT", "Already exists.")

    @app.get("/api/teapot")
    def api_teapot():
        raise HTTPException(418, detail="internal detail")

    @app.get("/teapot")
    def teapot():
        raise HTTPException(418, detail="internal detail")

    @app.post("/api/post-only")
    def post_only():
        return {}

    @app.get("/api/crash")
    def crash():
        raise RuntimeError("secret internals")

    return TestClient(app, raise_server_exceptions=False)


def test_error_body_shape():
    assert error_body("X", "msg") == {"success": False, "error": {"code": "X", "message": "msg"}}


@pytest.mark.parametrize("path,status,code", [
    ("/api/invalid", 400, "INVALID_URL"),
    ("/api/unsupported", 400, "UNSUPPORTED_SERVICE"),
    ("/api/missing", 404, "SONG_NOT_FOUND"),
    ("/api/down", 502, "DATA_RETRIEVAL_FAILED"),
])
def test_domain_exceptions_map_to_status_and_code(client, path, status, code):
    r = client.get(path)
    assert r.status_code == status and r.json()["error"]["code"] == code


def test_domain_exception_uses_its_user_message(client):
    assert client.get("/api/invalid").json()["error"]["message"] == "bad link"
    assert "couldn't find a song" in client.get("/api/missing").json()["error"]["message"].lower()


def test_unmapped_domain_exception_is_a_generic_500(client):
    r = client.get("/api/unmapped")
    assert r.status_code == 500
    assert r.json() == error_body("SERVER_ERROR", GENERIC_MESSAGE)


def test_api_error_passthrough(client):
    r = client.get("/api/api-error")
    assert r.status_code == 409 and r.json() == error_body("CONFLICT", "Already exists.")


def test_other_http_errors_on_api_are_generic_and_hide_detail(client):
    r = client.get("/api/teapot")
    assert r.status_code == 418
    assert r.json()["error"]["code"] == "REQUEST_ERROR"
    assert "internal detail" not in r.text


def test_wrong_method_on_api_is_405_json(client):
    r = client.get("/api/post-only")
    assert r.status_code == 405 and r.json()["error"]["code"] == "METHOD_NOT_ALLOWED"


def test_unknown_api_path_is_404_json(client):
    r = client.get("/api/does-not-exist")
    assert r.status_code == 404 and r.json()["error"]["code"] == "NOT_FOUND"


def test_non_api_404_is_friendly_html(client):
    r = client.get("/nope")
    assert r.status_code == 404 and "text/html" in r.headers["content-type"]
    assert "Go back to Echo This" in r.text


def test_non_api_other_error_is_generic_html(client):
    r = client.get("/teapot")
    assert r.status_code == 418 and "text/html" in r.headers["content-type"]
    assert GENERIC_MESSAGE in r.text and "internal detail" not in r.text


def test_unexpected_exception_is_generic_json(client):
    r = client.get("/api/crash")
    assert r.status_code == 500 and r.json() == error_body("SERVER_ERROR", GENERIC_MESSAGE)
    assert "secret" not in r.text
