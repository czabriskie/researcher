"""Web search worker – calls Serper.dev and saves preliminary lead candidates."""
from __future__ import annotations

import json
import os

import boto3
import requests

from shared import db
from shared.correlation import get_logger, init_correlation
from shared.models import LeadCandidate, ToolResult

logger = get_logger(__name__)

_DEFAULT_QUERIES = [
    "banks offering equipment loans semis trailers high interest rates",
    "commercial equipment lenders construction heavy machinery",
    "equipment financing lenders site:fdic.gov OR site:ncua.gov",
]

_secrets_cache: dict[str, str] = {}


def _get_serper_key() -> str:
    secret_arn = os.environ["SERPER_SECRET_ARN"]
    if secret_arn in _secrets_cache:
        return _secrets_cache[secret_arn]
    client = boto3.client("secretsmanager")
    resp = client.get_secret_value(SecretId=secret_arn)
    secret = json.loads(resp["SecretString"])
    key = secret.get("serper_key", secret.get("api_key", ""))
    _secrets_cache[secret_arn] = key
    return key


def handler(event: dict, context) -> None:
    for record in event.get("Records", []):
        _process_record(record)


def _process_record(record: dict) -> None:
    body = json.loads(record.get("body", "{}"))
    run_id = body.get("run_id", "")
    step_id = body.get("step_id", "")
    inp = body.get("input", {})

    # Re-init correlation from run
    run = db.get_run(run_id)
    if run:
        init_correlation({"headers": {"x-correlation-id": run.correlation_id}})

    logger.info("web_search worker: run=%s step=%s", run_id, step_id)

    try:
        db.update_step(step_id, "running")
        queries = inp.get("queries") or _DEFAULT_QUERIES
        api_key = _get_serper_key()

        all_results: list[dict] = []
        leads_created = 0

        for query in queries:
            results = _serper_search(api_key, query)
            all_results.extend(results)

            for item in results:
                url = item.get("link", "")
                title = item.get("title", "Unknown")
                if not url:
                    continue
                lead = LeadCandidate(
                    run_id=run_id,
                    company_name=title,
                    source_url=url,
                    source_type="web_search",
                    raw_data={"title": title, "snippet": item.get("snippet", ""), "query": query},
                )
                db.save_lead(lead)
                leads_created += 1

        tool_result = ToolResult(
            run_id=run_id,
            step_id=step_id,
            tool_name="web_search",
            input_data={"queries": queries},
            output_data={"results_count": len(all_results), "leads_created": leads_created},
        )
        db.save_tool_result(tool_result)
        db.update_step(step_id, "complete", result={"leads_created": leads_created})
        logger.info("web_search done: %d leads created", leads_created)

    except Exception as exc:
        logger.exception("web_search worker failed: %s", exc)
        db.update_step(step_id, "failed", error=str(exc))
        raise


def _serper_search(api_key: str, query: str) -> list[dict]:
    resp = requests.post(
        "https://google.serper.dev/search",
        headers={"X-API-KEY": api_key, "Content-Type": "application/json"},
        json={"q": query, "num": 10},
        timeout=15,
    )
    resp.raise_for_status()
    data = resp.json()
    return data.get("organic", [])
