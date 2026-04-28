"""PostgreSQL helpers using psycopg2. Credentials fetched from AWS Secrets Manager."""
from __future__ import annotations

import json
import os
from dataclasses import asdict
from datetime import datetime, timezone
from typing import Any, Optional

import boto3
import psycopg2
import psycopg2.extras

from .correlation import get_logger
from .models import AgentRun, AgentStep, LeadCandidate, LeadScore, ToolResult

logger = get_logger(__name__)

_connection: Optional[Any] = None  # module-level cache per Lambda container


def _get_db_credentials() -> dict:
    secret_arn = os.environ["DB_SECRET_ARN"]
    client = boto3.client("secretsmanager")
    resp = client.get_secret_value(SecretId=secret_arn)
    return json.loads(resp["SecretString"])


def get_connection():
    global _connection
    if _connection is None or _connection.closed:
        creds = _get_db_credentials()
        _connection = psycopg2.connect(
            host=creds["host"],
            port=int(creds.get("port", 5432)),
            dbname=creds["dbname"],
            user=creds["username"],
            password=creds["password"],
            connect_timeout=10,
            cursor_factory=psycopg2.extras.RealDictCursor,
        )
        _connection.autocommit = False
    return _connection


def execute_query(sql: str, params: tuple = ()) -> list[dict]:
    conn = get_connection()
    with conn.cursor() as cur:
        cur.execute(sql, params)
        rows = cur.fetchall()
    return [dict(r) for r in rows]


def execute_write(sql: str, params: tuple = ()) -> None:
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute(sql, params)
        conn.commit()
    except Exception:
        conn.rollback()
        raise


# ── AgentRun ─────────────────────────────────────────────────────────────────

def create_agent_run(run: AgentRun) -> AgentRun:
    execute_write(
        """
        INSERT INTO agent_runs
            (id, tenant_id, status, task_description, config, correlation_id,
             created_at, updated_at)
        VALUES (%s, %s, %s, %s, %s::jsonb, %s, %s, %s)
        """,
        (
            run.id,
            run.tenant_id,
            run.status,
            run.task_description,
            json.dumps(run.config),
            run.correlation_id,
            run.created_at,
            run.updated_at,
        ),
    )
    return run


def update_run_status(run_id: str, status: str) -> None:
    execute_write(
        "UPDATE agent_runs SET status = %s, updated_at = NOW() WHERE id = %s",
        (status, run_id),
    )


def get_run(run_id: str) -> Optional[AgentRun]:
    rows = execute_query("SELECT * FROM agent_runs WHERE id = %s", (run_id,))
    if not rows:
        return None
    return _row_to_run(rows[0])


def get_runs(limit: int = 50) -> list[AgentRun]:
    rows = execute_query(
        "SELECT * FROM agent_runs ORDER BY created_at DESC LIMIT %s", (limit,)
    )
    return [_row_to_run(r) for r in rows]


def _row_to_run(row: dict) -> AgentRun:
    return AgentRun(
        id=row["id"],
        tenant_id=row.get("tenant_id", ""),
        status=row["status"],
        task_description=row["task_description"],
        config=row.get("config") or {},
        correlation_id=row.get("correlation_id", ""),
        created_at=row.get("created_at"),
        updated_at=row.get("updated_at"),
    )


# ── AgentStep ─────────────────────────────────────────────────────────────────

def create_step(step: AgentStep) -> AgentStep:
    execute_write(
        """
        INSERT INTO agent_steps
            (id, run_id, step_name, tool, status, input_data, result,
             error_message, created_at, updated_at)
        VALUES (%s, %s, %s, %s, %s, %s::jsonb, %s::jsonb, %s, %s, %s)
        """,
        (
            step.id,
            step.run_id,
            step.step_name,
            step.tool,
            step.status,
            json.dumps(step.input_data),
            json.dumps(step.result),
            step.error_message,
            step.created_at,
            step.updated_at,
        ),
    )
    return step


def update_step(
    step_id: str,
    status: str,
    result: Optional[dict] = None,
    error: Optional[str] = None,
) -> None:
    execute_write(
        """
        UPDATE agent_steps
        SET status = %s, result = %s::jsonb, error_message = %s, updated_at = NOW()
        WHERE id = %s
        """,
        (status, json.dumps(result or {}), error, step_id),
    )


def get_steps_for_run(run_id: str) -> list[dict]:
    return execute_query(
        "SELECT * FROM agent_steps WHERE run_id = %s ORDER BY created_at", (run_id,)
    )


# ── ToolResult ────────────────────────────────────────────────────────────────

def save_tool_result(result: ToolResult) -> ToolResult:
    execute_write(
        """
        INSERT INTO tool_results
            (id, run_id, step_id, tool_name, input_data, output_data,
             tokens_used, cost_usd, created_at)
        VALUES (%s, %s, %s, %s, %s::jsonb, %s::jsonb, %s, %s, %s)
        """,
        (
            result.id,
            result.run_id,
            result.step_id,
            result.tool_name,
            json.dumps(result.input_data),
            json.dumps(result.output_data),
            result.tokens_used,
            result.cost_usd,
            result.created_at,
        ),
    )
    return result


# ── LeadCandidate ─────────────────────────────────────────────────────────────

def save_lead(lead: LeadCandidate) -> LeadCandidate:
    execute_write(
        """
        INSERT INTO lead_candidates
            (id, run_id, company_name, website, contact_name, contact_email,
             contact_phone, address, state, industry, equipment_types,
             source_url, source_type, raw_data, created_at)
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s::jsonb, %s)
        ON CONFLICT (id) DO UPDATE SET
            company_name   = EXCLUDED.company_name,
            website        = EXCLUDED.website,
            contact_name   = EXCLUDED.contact_name,
            contact_email  = EXCLUDED.contact_email,
            contact_phone  = EXCLUDED.contact_phone,
            address        = EXCLUDED.address,
            state          = EXCLUDED.state,
            industry       = EXCLUDED.industry,
            equipment_types = EXCLUDED.equipment_types,
            raw_data       = EXCLUDED.raw_data
        """,
        (
            lead.id,
            lead.run_id,
            lead.company_name,
            lead.website,
            lead.contact_name,
            lead.contact_email,
            lead.contact_phone,
            lead.address,
            lead.state,
            lead.industry,
            lead.equipment_types,
            lead.source_url,
            lead.source_type,
            json.dumps(lead.raw_data),
            lead.created_at,
        ),
    )
    return lead


def get_leads_for_run(run_id: str) -> list[dict]:
    """Return lead candidates joined with their latest score."""
    return execute_query(
        """
        SELECT
            lc.*,
            ls.score,
            ls.confidence,
            ls.reasoning,
            ls.signals,
            ls.scored_at
        FROM lead_candidates lc
        LEFT JOIN LATERAL (
            SELECT * FROM lead_scores
            WHERE lead_id = lc.id
            ORDER BY scored_at DESC
            LIMIT 1
        ) ls ON true
        WHERE lc.run_id = %s
        ORDER BY ls.score DESC NULLS LAST
        """,
        (run_id,),
    )


# ── LeadScore ─────────────────────────────────────────────────────────────────

def save_lead_score(score: LeadScore) -> LeadScore:
    execute_write(
        """
        INSERT INTO lead_scores
            (id, lead_id, run_id, score, confidence, reasoning, signals, scored_at)
        VALUES (%s, %s, %s, %s, %s, %s, %s::jsonb, %s)
        """,
        (
            score.id,
            score.lead_id,
            score.run_id,
            score.score,
            score.confidence,
            score.reasoning,
            json.dumps(score.signals),
            score.scored_at,
        ),
    )
    return score
