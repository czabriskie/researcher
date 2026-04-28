"""Scraper worker – fetches URLs and extracts structured data with BeautifulSoup."""
from __future__ import annotations

import json
import re
import urllib.request
from urllib.error import URLError

from bs4 import BeautifulSoup

from shared import db
from shared.correlation import get_logger, init_correlation
from shared.models import ToolResult

logger = get_logger(__name__)

_PHONE_RE = re.compile(r"[\+]?[(]?[0-9]{3}[)]?[-\s\.]?[0-9]{3}[-\s\.]?[0-9]{4}")
_EMAIL_RE = re.compile(r"[a-zA-Z0-9._%+\-]+@[a-zA-Z0-9.\-]+\.[a-zA-Z]{2,}")
_MAX_HTML_BYTES = 50_000

_EQUIPMENT_KEYWORDS = [
    "semi", "truck", "trailer", "excavator", "bulldozer", "crane",
    "forklift", "backhoe", "dump truck", "loader", "grader",
]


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

    logger.info("scraper worker: run=%s step=%s", run_id, step_id)

    try:
        db.update_step(step_id, "running")
        leads = db.get_leads_for_run(run_id)
        urls_to_scrape = [l for l in leads if l.get("source_url")]

        scraped = 0
        failed = 0

        for lead in urls_to_scrape:
            url = lead["source_url"]
            lead_id = lead["id"]
            try:
                extracted = _scrape(url)
                # Update the lead candidate with enriched fields
                from shared.models import LeadCandidate
                updated = LeadCandidate(
                    id=lead_id,
                    run_id=run_id,
                    company_name=extracted.get("company_name") or lead.get("company_name", ""),
                    website=url,
                    contact_phone=extracted.get("phone"),
                    contact_email=extracted.get("email"),
                    source_url=url,
                    source_type=lead.get("source_type", "web_search"),
                    equipment_types=extracted.get("equipment_types", []),
                    raw_data={**lead.get("raw_data", {}), "scraped": extracted},
                )
                db.save_lead(updated)
                scraped += 1
            except Exception as exc:
                logger.warning("Failed to scrape %s: %s", url, exc)
                failed += 1

        tool_result = ToolResult(
            run_id=run_id,
            step_id=step_id,
            tool_name="scrape_url",
            input_data={"url_count": len(urls_to_scrape)},
            output_data={"scraped": scraped, "failed": failed},
        )
        db.save_tool_result(tool_result)
        db.update_step(step_id, "complete", result={"scraped": scraped, "failed": failed})
        logger.info("scraper done: scraped=%d failed=%d", scraped, failed)

    except Exception as exc:
        logger.exception("scraper worker failed: %s", exc)
        db.update_step(step_id, "failed", error=str(exc))
        raise


def _scrape(url: str) -> dict:
    req = urllib.request.Request(
        url,
        headers={"User-Agent": "Mozilla/5.0 (compatible; ResearcherBot/1.0)"},
    )
    with urllib.request.urlopen(req, timeout=10) as resp:
        raw_bytes = resp.read(_MAX_HTML_BYTES)

    html = raw_bytes.decode("utf-8", errors="replace")
    soup = BeautifulSoup(html, "html.parser")

    # Company name: prefer <title> then first <h1>
    company_name = ""
    if soup.title and soup.title.string:
        company_name = soup.title.string.strip()
    if not company_name:
        h1 = soup.find("h1")
        if h1:
            company_name = h1.get_text(strip=True)

    text = soup.get_text(separator=" ")

    phones = list(dict.fromkeys(_PHONE_RE.findall(text)))
    emails = list(dict.fromkeys(_EMAIL_RE.findall(text)))

    text_lower = text.lower()
    equipment_types = [kw for kw in _EQUIPMENT_KEYWORDS if kw in text_lower]

    return {
        "company_name": company_name,
        "phone": phones[0] if phones else None,
        "email": emails[0] if emails else None,
        "all_phones": phones[:5],
        "all_emails": emails[:5],
        "equipment_types": equipment_types,
        "html_snippet": html[:2000],
    }
