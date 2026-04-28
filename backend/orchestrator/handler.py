"""Orchestrator Lambda: agentic planning loop + step dispatch + polling."""
from __future__ import annotations

import json
import os
import time

from shared import db
from shared.correlation import get_logger, init_correlation
from shared.models import AgentStep

from . import dispatcher, planner

logger = get_logger(__name__)

TASK_QUEUE_URL = os.environ.get("TASK_QUEUE_URL", "")
POLL_INTERVAL_SECONDS = 10
MAX_POLL_SECONDS = 600  # 10 minutes


def handler(event: dict, context) -> None:
    """SQS-triggered orchestrator."""
    for record in event.get("Records", []):
        _process_record(record)


def _process_record(record: dict) -> None:
    body = json.loads(record.get("body", "{}"))
    run_id = body.get("run_id")
    if not run_id:
        logger.error("SQS message missing run_id: %s", body)
        return

    run = db.get_run(run_id)
    if not run:
        logger.error("Run %s not found", run_id)
        return

    init_correlation({"headers": {"x-correlation-id": run.correlation_id}})
    logger.info("Orchestrator starting run %s", run_id)

    try:
        db.update_run_status(run_id, "running")

        plan = planner.create_plan(run)
        logger.info("Plan has %d steps for run %s", len(plan), run_id)

        step_ids: list[str] = []
        for step_def in plan:
            step = AgentStep(
                run_id=run_id,
                step_name=step_def.get("step_name", step_def.get("tool", "unknown")),
                tool=step_def.get("tool", ""),
                input_data=step_def.get("input", {}),
                status="pending",
            )
            db.create_step(step)
            step_ids.append(step.id)
            dispatcher.dispatch_step(step, TASK_QUEUE_URL)
            logger.info("Dispatched step %s (%s)", step.id, step.tool)

        # Poll for all steps to reach a terminal state
        _wait_for_steps(step_ids, run_id)

        db.update_run_status(run_id, "complete")
        logger.info("Run %s complete", run_id)

    except Exception as exc:
        logger.exception("Orchestrator failed for run %s: %s", run_id, exc)
        db.update_run_status(run_id, "failed")
        raise


def _wait_for_steps(step_ids: list[str], run_id: str) -> None:
    terminal = {"complete", "failed", "skipped"}
    deadline = time.time() + MAX_POLL_SECONDS

    while time.time() < deadline:
        steps = db.get_steps_for_run(run_id)
        statuses = {s["id"]: s["status"] for s in steps if s["id"] in step_ids}

        if all(statuses.get(sid) in terminal for sid in step_ids):
            failed = [sid for sid in step_ids if statuses.get(sid) == "failed"]
            if failed:
                raise RuntimeError(f"Steps failed: {failed}")
            return

        time.sleep(POLL_INTERVAL_SECONDS)

    raise TimeoutError(f"Run {run_id} timed out after {MAX_POLL_SECONDS}s")
