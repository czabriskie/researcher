"""Handlers for /runs/{run_id}/leads endpoints."""
from __future__ import annotations

import csv
import io
import json

from shared import db
from shared.correlation import get_correlation_id, get_logger

logger = get_logger(__name__)

_CSV_FIELDS = [
    "id",
    "company_name",
    "website",
    "contact_name",
    "contact_email",
    "contact_phone",
    "address",
    "state",
    "industry",
    "equipment_types",
    "source_url",
    "source_type",
    "score",
    "confidence",
    "reasoning",
]


def _response(status: int, body, headers: dict = None) -> dict:
    h = {"X-Correlation-ID": get_correlation_id()}
    if headers:
        h.update(headers)
    return {
        "statusCode": status,
        "headers": h,
        "body": json.dumps(body, default=str) if not isinstance(body, str) else body,
    }


def _get_run_id(event: dict) -> str:
    run_id = (event.get("pathParameters") or {}).get("run_id", "")
    if run_id:
        return run_id
    raw_path = event.get("rawPath", event.get("path", ""))
    parts = [p for p in raw_path.split("/") if p]
    # /runs/{run_id}/leads[/export]
    if len(parts) >= 2 and parts[0] == "runs":
        return parts[1]
    return ""


def get_leads(event: dict, context) -> dict:
    """GET /runs/{run_id}/leads – paginated scored leads."""
    try:
        run_id = _get_run_id(event)
        if not run_id:
            return _response(400, {"error": "run_id is required"})

        query_params = event.get("queryStringParameters") or {}
        limit = min(int(query_params.get("limit", 50)), 200)
        offset = int(query_params.get("offset", 0))

        all_leads = db.get_leads_for_run(run_id)
        page = all_leads[offset : offset + limit]

        return _response(
            200,
            {
                "leads": page,
                "total": len(all_leads),
                "limit": limit,
                "offset": offset,
            },
            {"Content-Type": "application/json"},
        )
    except Exception as exc:
        logger.exception("get_leads failed: %s", exc)
        return _response(500, {"error": str(exc)})


def export_leads_csv(event: dict, context) -> dict:
    """GET /runs/{run_id}/leads/export – download as CSV."""
    try:
        run_id = _get_run_id(event)
        if not run_id:
            return _response(400, {"error": "run_id is required"})

        leads = db.get_leads_for_run(run_id)

        buf = io.StringIO()
        writer = csv.DictWriter(buf, fieldnames=_CSV_FIELDS, extrasaction="ignore")
        writer.writeheader()
        for lead in leads:
            row = dict(lead)
            if isinstance(row.get("equipment_types"), list):
                row["equipment_types"] = "|".join(row["equipment_types"])
            writer.writerow(row)

        csv_content = buf.getvalue()
        return {
            "statusCode": 200,
            "headers": {
                "Content-Type": "text/csv",
                "Content-Disposition": f'attachment; filename="leads_{run_id}.csv"',
                "X-Correlation-ID": get_correlation_id(),
            },
            "body": csv_content,
        }
    except Exception as exc:
        logger.exception("export_leads_csv failed: %s", exc)
        return _response(500, {"error": str(exc)})
