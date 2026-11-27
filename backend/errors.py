"""User-friendly API errors (SRS FR-6, FR-21, FR-22, SRS 6.2).

Every error response has the same shape (the JSON contract's error format):
    {"success": false, "error": {"code": "INVALID_URL", "message": "<text safe to show the user>"}}
Internal details (stack traces, library messages) are logged, never sent.
"""

from __future__ import annotations

import logging

from fastapi import Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import HTMLResponse, JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

from backend.exceptions import (
    EchoThisException,
    ExternalServiceException,
    InvalidUrlException,
    SongNotFoundException,
    UnsupportedServiceException,
)

log = logging.getLogger("echothis")

GENERIC_MESSAGE = "Something went wrong on our end. Please try again in a moment."


class ApiError(Exception):
    """An error with an HTTP status and a message that is safe to show to the user."""

    def __init__(self, status: int, code: str, message: str):
        super().__init__(message)
        self.status, self.code, self.message = status, code, message


def error_body(code: str, message: str) -> dict:
    return {"success": False, "error": {"code": code, "message": message}}


def error_response(status: int, code: str, message: str) -> JSONResponse:
    return JSONResponse(status_code=status, content=error_body(code, message))


# status/code for each domain exception
# (order matters: the more specific UnsupportedServiceException must come before its parent)
_DOMAIN_ERRORS = [
    (UnsupportedServiceException, 400, "UNSUPPORTED_SERVICE"),
    (InvalidUrlException, 400, "INVALID_URL"),
    (SongNotFoundException, 404, "SONG_NOT_FOUND"),
    (ExternalServiceException, 502, "DATA_RETRIEVAL_FAILED"),
]


def register_error_handlers(app) -> None:
    @app.exception_handler(ApiError)
    async def _api_error(request: Request, exc: ApiError):
        return error_response(exc.status, exc.code, exc.message)

    @app.exception_handler(EchoThisException)
    async def _domain_error(request: Request, exc: EchoThisException):
        for cls, status, code in _DOMAIN_ERRORS:
            if isinstance(exc, cls):
                log.info("%s: %s", code, exc)
                return error_response(status, code, exc.user_message)
        return error_response(500, "SERVER_ERROR", GENERIC_MESSAGE)

    @app.exception_handler(RequestValidationError)
    async def _bad_request(request: Request, exc: RequestValidationError):
        return error_response(400, "INVALID_REQUEST", "We couldn't read that request. Please check it and try again.")

    @app.exception_handler(StarletteHTTPException)
    async def _http_error(request: Request, exc: StarletteHTTPException):
        if request.url.path.startswith("/api"):
            if exc.status_code in (404, 405):
                return error_response(404 if exc.status_code == 404 else 405,
                                      "NOT_FOUND" if exc.status_code == 404 else "METHOD_NOT_ALLOWED",
                                      "We couldn't find what you were looking for.")
            return error_response(exc.status_code, "REQUEST_ERROR", GENERIC_MESSAGE)
        if exc.status_code == 404:
            return HTMLResponse(
                "<!doctype html><title>Page not found</title>"
                "<h1>Page not found</h1><p>Sorry, we couldn't find that page. "
                "<a href=\"/\">Go back to Echo This</a></p>", status_code=404)
        return HTMLResponse("<!doctype html><title>Error</title><p>" + GENERIC_MESSAGE + "</p>",
                            status_code=exc.status_code)

    @app.exception_handler(Exception)
    async def _unexpected(request: Request, exc: Exception):
        log.exception("Unexpected error handling %s", request.url.path)
        return error_response(500, "SERVER_ERROR", GENERIC_MESSAGE)
