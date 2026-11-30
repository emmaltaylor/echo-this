"""The FastAPI application: JSON endpoints under /api plus the static front end at /."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from backend.criteria import BpmCriterion, PlaylistCriterion, ProducerCriterion
from backend.criteria.base import MatchCriterion
from backend.errors import ApiError, register_error_handlers
from backend.models import MatchType
from backend.providers.base import MusicDataProvider
from backend.serializers import TAG_NAMES, TYPE_BY_NAME, result_to_dict
from backend.service import RecommendationService
from backend.settings import DEFAULT_RESULT_LIMIT, MAX_RESULT_LIMIT, ResultSettings

DEFAULT_FRONTEND_DIR = Path(__file__).resolve().parent.parent / "frontend"
MAX_URL_LENGTH = 2048


class RecommendRequest(BaseModel):
    """The JSON contract's request. Loosely typed on purpose: values are checked by hand so errors are friendly."""

    song_url: Any = None
    filters: Any = None
    limit: Any = None


def parse_url(raw: Any) -> str:
    if not isinstance(raw, str) or not raw.strip():
        raise ApiError(400, "INVALID_URL", "Please paste a song link to get started.")
    if len(raw.strip()) > MAX_URL_LENGTH:
        raise ApiError(400, "INVALID_URL", "That link is too long to be a song link. Please check it and try again.")
    return raw.strip()


def parse_filters(raw: Any) -> list[MatchType]:
    if raw is None:
        return []
    valid = ", ".join(TAG_NAMES.values())
    if not isinstance(raw, list):
        raise ApiError(400, "INVALID_FILTER", f"Filters must be a list. Valid filters: {valid}.")
    types: list[MatchType] = []
    for item in raw:
        mt = TYPE_BY_NAME.get(item) if isinstance(item, str) else None
        if mt is None:
            raise ApiError(400, "INVALID_FILTER", f"Unknown filter. Valid filters: {valid}.")
        if mt not in types:
            types.append(mt)
    return types


def parse_limit(raw: Any) -> ResultSettings:
    try:
        return ResultSettings.from_value(raw)
    except ValueError:
        raise ApiError(400, "INVALID_LIMIT",
                       f"Please choose a whole number of results between 1 and {MAX_RESULT_LIMIT}.") from None


def create_app(
    provider: MusicDataProvider,
    criteria: list[MatchCriterion] | None = None,
    frontend_dir: Path | str | None = DEFAULT_FRONTEND_DIR,
    validator=None,
) -> FastAPI:
    """Build the app around a provider. ``criteria`` defaults to producer, BPM and playlist."""
    criteria = criteria or [ProducerCriterion(), BpmCriterion(), PlaylistCriterion(provider)]
    service = RecommendationService(provider, criteria, validator=validator)

    app = FastAPI(title="Echo This", docs_url="/api/docs", openapi_url="/api/openapi.json", redoc_url=None)
    register_error_handlers(app)

    @app.get("/api/health")
    def health():
        return {"status": "ok"}

    @app.get("/api/config")
    def config():
        """Values the front end needs to build its controls."""
        return {
            "default_limit": DEFAULT_RESULT_LIMIT,
            "max_limit": MAX_RESULT_LIMIT,
            "filters": [{"value": TAG_NAMES[m], "label": m.label} for m in MatchType],
        }

    # plain `def` (not async): FastAPI runs it in a worker thread, so slow provider calls don't block others
    @app.post("/api/recommendations")
    def recommend(body: RecommendRequest):
        url = parse_url(body.song_url)
        match_types = parse_filters(body.filters)
        settings = parse_limit(body.limit)
        result = service.recommend(url, selected_types=match_types, limit=settings.limit)
        return result_to_dict(result, match_types, settings.limit)

    if frontend_dir and Path(frontend_dir).is_dir():
        app.mount("/", StaticFiles(directory=str(frontend_dir), html=True), name="frontend")
    return app
