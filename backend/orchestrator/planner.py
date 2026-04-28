"""LLM-based planning: produce an ordered execution plan for a run."""
from __future__ import annotations

import json

from shared.correlation import get_logger
from shared.model_client import call_model
from shared.models import AgentRun
from shared.tool_registry import TOOLS

logger = get_logger(__name__)

_SYSTEM_PROMPT = (
    "You are an orchestrator for a lead discovery system that finds banks and lenders "
    "offering high-interest equipment loans for heavy equipment (semis, trailers, "
    "construction machinery). Your job is to create an ordered execution plan using "
    "the available tools to discover, extract, enrich, and score potential leads. "
    "Respond with a JSON array of steps only."
)

_FALLBACK_PLAN = [
    {
        "step_name": "web_search",
        "tool": "web_search",
        "input": {
            "queries": [
                "banks offering equipment loans semis trailers high interest rates",
                "commercial equipment lenders construction heavy machinery",
                "equipment financing lenders site:fdic.gov OR site:ncua.gov",
            ]
        },
    },
    {
        "step_name": "scrape_url",
        "tool": "scrape_url",
        "input": {"source": "leads_from_run"},
    },
    {
        "step_name": "enrich_lead",
        "tool": "enrich_lead",
        "input": {"source": "leads_from_run"},
    },
    {
        "step_name": "score_lead",
        "tool": "score_lead",
        "input": {"source": "leads_from_run"},
    },
]


def create_plan(run: AgentRun) -> list[dict]:
    """Ask Claude for a plan, fall back to hardcoded plan on any error."""
    tool_descriptions = "\n".join(
        f"- {name}: {info['description']}" for name, info in TOOLS.items()
    )
    user_prompt = (
        f"Task: {run.task_description}\n"
        f"Config: {json.dumps(run.config)}\n\n"
        f"Available tools:\n{tool_descriptions}\n\n"
        "Return a JSON array of steps, each with keys: step_name, tool, input."
    )

    try:
        raw = call_model("planning", user_prompt, system=_SYSTEM_PROMPT)
        # Strip markdown code fences if present
        text = raw.strip()
        if text.startswith("```"):
            text = text.split("```")[1]
            if text.startswith("json"):
                text = text[4:]
        plan = json.loads(text.strip())
        if isinstance(plan, list) and plan:
            logger.info("LLM plan produced %d steps", len(plan))
            return plan
    except Exception as exc:
        logger.warning("Planning LLM failed (%s), using fallback plan", exc)

    return _FALLBACK_PLAN
