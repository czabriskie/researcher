"""Scorer worker – LLM-assisted lead scoring."""
from __future__ import annotations

import json

from shared import db
from shared.correlation import get_logger, init_correlation
from shared.model_client import call_model
from shared.models import LeadScore, ToolResult

logger = get_logger(__name__)

_SYSTEM_PROMPT = (
    "You are evaluating potential leads for a sales team targeting banks and lenders "
    "that offer high-interest equipment loans for heavy equipment (semis, trailers, "
    "construction machinery). Score each lead."
)


def handler(event: dict, context) -> None:
    for record in event.get("Records", []):
        _process_record(record)


def _process_record(record: dict) -> None:
    body = json.loads(record.get("body", "{}"))
    run_id = body.get("run_id", "")
    step_id = body.get("step_id", "")

    run = db.get_run(run_id)
    if run:
        init_correlation({"headers": {"x-correlation-id": run.correlation_id}})

    logger.info("scorer worker: run=%s step=%s", run_id, step_id)

    try:
        db.update_step(step_id, "running")
        leads = db.get_leads_for_run(run_id)

        scored = 0
        failed_scores = 0

        for lead in leads:
            try:
                score_obj = _score_lead(lead, run_id)
                db.save_lead_score(score_obj)
                scored += 1
            except Exception as exc:
                logger.warning("Failed to score lead %s: %s", lead.get("id"), exc)
                failed_scores += 1

        stats = {"scored": scored, "failed": failed_scores}
        tool_result = ToolResult(
            run_id=run_id,
            step_id=step_id,
            tool_name="score_lead",
            input_data={"run_id": run_id},
            output_data=stats,
        )
        db.save_tool_result(tool_result)
        db.update_step(step_id, "complete", result=stats)
        logger.info("scorer done: %s", stats)

    except Exception as exc:
        logger.exception("scorer worker failed: %s", exc)
        db.update_step(step_id, "failed", error=str(exc))
        raise


def _score_lead(lead: dict, run_id: str) -> LeadScore:
    raw_data = lead.get("raw_data") or {}
    snippet = (
        raw_data.get("snippet", "")
        or str(raw_data.get("scraped", {}).get("html_snippet", ""))[:500]
    )
    equipment = ", ".join(lead.get("equipment_types") or []) or "unknown"

    prompt = (
        f"Company: {lead.get('company_name', 'Unknown')}\n"
        f"Website: {lead.get('website') or lead.get('source_url', 'N/A')}\n"
        f"Equipment types mentioned: {equipment}\n"
        f"Text snippet: {snippet[:600]}\n\n"
        "Respond with a JSON object with keys: score (0.0-1.0), confidence (0.0-1.0), "
        'reasoning (string), signals (object with keys is_lender, serves_equipment, '
        "high_interest_indicator — all booleans)."
    )

    raw = call_model("scoring", prompt, system=_SYSTEM_PROMPT)

    # Strip markdown fences
    text = raw.strip()
    if text.startswith("```"):
        text = text.split("```")[1]
        if text.startswith("json"):
            text = text[4:]
    text = text.strip()

    data = json.loads(text)

    return LeadScore(
        lead_id=lead["id"],
        run_id=run_id,
        score=float(data.get("score", 0.0)),
        confidence=float(data.get("confidence", 0.0)),
        reasoning=str(data.get("reasoning", "")),
        signals=data.get("signals", {}),
    )
