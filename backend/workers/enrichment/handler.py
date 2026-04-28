"""Enrichment worker – normalizes and enriches raw lead candidates."""
from __future__ import annotations

import json
import re
from urllib.parse import urlparse

from shared import db
from shared.correlation import get_logger, init_correlation
from shared.models import LeadCandidate, ToolResult

logger = get_logger(__name__)

_EQUIPMENT_KEYWORDS = [
    "semi", "truck", "trailer", "excavator", "bulldozer", "crane",
    "forklift", "backhoe", "dump truck", "loader", "grader",
]

# Rough mapping of state names/abbreviations appearing in address text
_US_STATES = {
    "alabama": "AL", "alaska": "AK", "arizona": "AZ", "arkansas": "AR",
    "california": "CA", "colorado": "CO", "connecticut": "CT", "delaware": "DE",
    "florida": "FL", "georgia": "GA", "hawaii": "HI", "idaho": "ID",
    "illinois": "IL", "indiana": "IN", "iowa": "IA", "kansas": "KS",
    "kentucky": "KY", "louisiana": "LA", "maine": "ME", "maryland": "MD",
    "massachusetts": "MA", "michigan": "MI", "minnesota": "MN", "mississippi": "MS",
    "missouri": "MO", "montana": "MT", "nebraska": "NE", "nevada": "NV",
    "new hampshire": "NH", "new jersey": "NJ", "new mexico": "NM", "new york": "NY",
    "north carolina": "NC", "north dakota": "ND", "ohio": "OH", "oklahoma": "OK",
    "oregon": "OR", "pennsylvania": "PA", "rhode island": "RI", "south carolina": "SC",
    "south dakota": "SD", "tennessee": "TN", "texas": "TX", "utah": "UT",
    "vermont": "VT", "virginia": "VA", "washington": "WA", "west virginia": "WV",
    "wisconsin": "WI", "wyoming": "WY",
}

_ABBREV_RE = re.compile(
    r"\b(" + "|".join(_US_STATES.values()) + r")\b", re.IGNORECASE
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

    logger.info("enrichment worker: run=%s step=%s", run_id, step_id)

    try:
        db.update_step(step_id, "running")
        raw_leads = db.get_leads_for_run(run_id)

        # Deduplicate by root domain (keep first seen)
        seen_domains: set[str] = set()
        unique_leads = []
        for lead in raw_leads:
            domain = _root_domain(lead.get("website") or lead.get("source_url") or "")
            if domain and domain in seen_domains:
                continue
            if domain:
                seen_domains.add(domain)
            unique_leads.append(lead)

        enriched_count = 0
        for lead in unique_leads:
            raw_data = lead.get("raw_data") or {}
            scraped = raw_data.get("scraped") or {}
            text_blob = (
                str(raw_data.get("snippet", ""))
                + " "
                + str(scraped.get("html_snippet", ""))
            ).lower()

            equipment_types = list(
                dict.fromkeys(
                    (lead.get("equipment_types") or [])
                    + [kw for kw in _EQUIPMENT_KEYWORDS if kw in text_blob]
                )
            )

            phone = _clean_phone(
                lead.get("contact_phone") or scraped.get("phone") or ""
            )
            state = lead.get("state") or _infer_state(
                lead.get("address") or text_blob
            )

            updated = LeadCandidate(
                id=lead["id"],
                run_id=run_id,
                company_name=lead.get("company_name", ""),
                website=lead.get("website"),
                contact_name=lead.get("contact_name"),
                contact_email=lead.get("contact_email") or scraped.get("email"),
                contact_phone=phone or None,
                address=lead.get("address"),
                state=state,
                industry=lead.get("industry"),
                equipment_types=equipment_types,
                source_url=lead.get("source_url"),
                source_type=lead.get("source_type", "web_search"),
                raw_data=raw_data,
            )
            db.save_lead(updated)
            enriched_count += 1

        stats = {
            "total_leads": len(raw_leads),
            "unique_leads": len(unique_leads),
            "enriched": enriched_count,
        }
        tool_result = ToolResult(
            run_id=run_id,
            step_id=step_id,
            tool_name="enrich_lead",
            input_data={"run_id": run_id},
            output_data=stats,
        )
        db.save_tool_result(tool_result)
        db.update_step(step_id, "complete", result=stats)
        logger.info("enrichment done: %s", stats)

    except Exception as exc:
        logger.exception("enrichment worker failed: %s", exc)
        db.update_step(step_id, "failed", error=str(exc))
        raise


def _clean_phone(raw: str) -> str:
    digits = re.sub(r"\D", "", raw)
    if len(digits) == 10:
        return f"({digits[:3]}) {digits[3:6]}-{digits[6:]}"
    if len(digits) == 11 and digits[0] == "1":
        return f"({digits[1:4]}) {digits[4:7]}-{digits[7:]}"
    return raw.strip()


def _infer_state(text: str) -> str:
    text_lower = text.lower()
    for name, abbrev in _US_STATES.items():
        if name in text_lower:
            return abbrev
    match = _ABBREV_RE.search(text)
    if match:
        return match.group(1).upper()
    return ""


def _root_domain(url: str) -> str:
    if not url:
        return ""
    if not url.startswith("http"):
        url = "https://" + url
    try:
        return urlparse(url).netloc.lower().lstrip("www.")
    except Exception:
        return ""
