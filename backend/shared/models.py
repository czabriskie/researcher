from __future__ import annotations

import uuid
from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional


def _now() -> datetime:
    from datetime import timezone
    return datetime.now(timezone.utc)


def _new_uuid() -> str:
    return str(uuid.uuid4())


@dataclass
class AgentRun:
    task_description: str
    id: str = field(default_factory=_new_uuid)
    tenant_id: str = ""
    status: str = "pending"  # pending | running | complete | failed
    config: dict = field(default_factory=dict)
    correlation_id: str = field(default_factory=_new_uuid)
    created_at: Optional[datetime] = field(default_factory=_now)
    updated_at: Optional[datetime] = field(default_factory=_now)


@dataclass
class AgentStep:
    run_id: str
    step_name: str
    tool: str = ""
    id: str = field(default_factory=_new_uuid)
    status: str = "pending"  # pending | running | complete | failed | skipped
    input_data: dict = field(default_factory=dict)
    result: dict = field(default_factory=dict)
    error_message: Optional[str] = None
    created_at: Optional[datetime] = field(default_factory=_now)
    updated_at: Optional[datetime] = field(default_factory=_now)


@dataclass
class ToolResult:
    run_id: str
    step_id: str
    tool_name: str
    input_data: dict = field(default_factory=dict)
    output_data: dict = field(default_factory=dict)
    tokens_used: int = 0
    cost_usd: float = 0.0
    id: str = field(default_factory=_new_uuid)
    created_at: Optional[datetime] = field(default_factory=_now)


@dataclass
class LeadCandidate:
    run_id: str
    company_name: str
    source_type: str
    id: str = field(default_factory=_new_uuid)
    website: Optional[str] = None
    contact_name: Optional[str] = None
    contact_email: Optional[str] = None
    contact_phone: Optional[str] = None
    address: Optional[str] = None
    state: Optional[str] = None
    industry: Optional[str] = None
    equipment_types: list = field(default_factory=list)
    source_url: Optional[str] = None
    raw_data: dict = field(default_factory=dict)
    created_at: Optional[datetime] = field(default_factory=_now)


@dataclass
class LeadScore:
    lead_id: str
    run_id: str
    score: float  # 0.0 – 1.0
    confidence: float  # 0.0 – 1.0
    reasoning: str
    signals: dict = field(default_factory=dict)
    id: str = field(default_factory=_new_uuid)
    scored_at: Optional[datetime] = field(default_factory=_now)
