"""Handlers for /runs endpoints."""
from __future__ import annotations

import json
import os

import boto3

from shared import db
from shared.correlation import get_correlation_id, get_logger
from shared.models import AgentRun

logger = get_logger(__name__)


def _response(status: int, body, extra_headers: dict = None) -> dict:
    headers = {
        "Content-Type": "application/json",
        "X-Correlation-ID": get_correlation_id(),
    }
    if extra_headers:
        headers.update(extra_headers)
    return {
        "statusCode": status,
        "headers": headers,
        "body": json.dumps(body, default=str),
    }


def create_run(event: dict, context) -> dict:
    """POST /runs – create a new agent run and enqueue the orchestrator."""
    try:
        body = json.loads(event.get("body") or "{}")
        task_description = body.get("task_description", "").strip()
        if not task_description:
            return _response(400, {"error": "task_description is required"})

        claims = event.get("_claims", {})
        tenant_id = claims.get("sub", claims.get("cognito:username", "anonymous"))

        run = AgentRun(
            task_description=task_description,
            config=body.get("config", {}),
            tenant_id=tenant_id,
            correlation_id=get_correlation_id(),
        )
        db.create_agent_run(run)
        logger.info("Created run %s", run.id)

        # Enqueue orchestrator trigger
        task_queue_url = os.environ.get("TASK_QUEUE_URL", "")
        if task_queue_url:
            sqs = boto3.client("sqs")
            sqs.send_message(
                QueueUrl=task_queue_url,
                MessageBody=json.dumps(
                    {"action": "start_run", "run_id": run.id},
                    default=str,
                ),
            )

        from dataclasses import asdict
        return _response(201, asdict(run))
    except Exception as exc:
        logger.exception("create_run failed: %s", exc)
        return _response(500, {"error": str(exc)})


def list_runs(event: dict, context) -> dict:
    """GET /runs – return last 50 runs."""
    try:
        from dataclasses import asdict
        runs = [asdict(r) for r in db.get_runs(limit=50)]
        return _response(200, {"runs": runs, "count": len(runs)})
    except Exception as exc:
        logger.exception("list_runs failed: %s", exc)
        return _response(500, {"error": str(exc)})


def get_run(event: dict, context) -> dict:
    """GET /runs/{run_id} – return run + steps."""
    try:
        run_id = (event.get("pathParameters") or {}).get("run_id") or _extract_run_id(
            event
        )
        if not run_id:
            return _response(400, {"error": "run_id is required"})

        run = db.get_run(run_id)
        if not run:
            return _response(404, {"error": "Run not found"})

        steps = db.get_steps_for_run(run_id)
        from dataclasses import asdict
        return _response(200, {"run": asdict(run), "steps": steps})
    except Exception as exc:
        logger.exception("get_run failed: %s", exc)
        return _response(500, {"error": str(exc)})


def _extract_run_id(event: dict) -> str:
    """Extract run_id from raw path like /runs/{run_id}."""
    raw_path = event.get("rawPath", event.get("path", ""))
    parts = [p for p in raw_path.split("/") if p]
    if len(parts) >= 2 and parts[0] == "runs":
        return parts[1]
    return ""
