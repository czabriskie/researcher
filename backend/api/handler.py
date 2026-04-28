"""API Gateway HTTP handler – routes all requests to runs.py / leads.py."""
from __future__ import annotations

import json
import traceback

from shared.correlation import get_correlation_id, get_logger, init_correlation

from .routes import leads, runs

logger = get_logger(__name__)


def handler(event: dict, context) -> dict:
    init_correlation(event)
    cid = get_correlation_id()
    try:
        method = event.get("requestContext", {}).get("http", {}).get("method", "").upper()
        raw_path = event.get("rawPath", event.get("path", "/"))

        # Extract Cognito identity from JWT claims
        claims = (
            event.get("requestContext", {})
            .get("authorizer", {})
            .get("jwt", {})
            .get("claims", {})
        )
        event["_claims"] = claims

        # ── routing ──────────────────────────────────────────────────────────
        # POST /runs
        if method == "POST" and raw_path == "/runs":
            return runs.create_run(event, context)

        # GET /runs
        if method == "GET" and raw_path == "/runs":
            return runs.list_runs(event, context)

        # GET /runs/{run_id}/leads/export
        if method == "GET" and raw_path.endswith("/leads/export"):
            return leads.export_leads_csv(event, context)

        # GET /runs/{run_id}/leads
        if method == "GET" and raw_path.endswith("/leads"):
            return leads.get_leads(event, context)

        # GET /runs/{run_id}
        if method == "GET" and raw_path.startswith("/runs/"):
            return runs.get_run(event, context)

        return _response(404, {"error": "Not found"}, cid)

    except Exception as exc:
        logger.exception("Unhandled error: %s", exc)
        return _response(
            500,
            {"error": "Internal server error", "detail": str(exc)},
            cid,
        )


def _response(status: int, body: dict, correlation_id: str) -> dict:
    return {
        "statusCode": status,
        "headers": {
            "Content-Type": "application/json",
            "X-Correlation-ID": correlation_id,
        },
        "body": json.dumps(body, default=str),
    }
