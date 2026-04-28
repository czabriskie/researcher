-- Enable UUID generation
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";

-- ── agent_runs ───────────────────────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS agent_runs (
    id               UUID        PRIMARY KEY DEFAULT uuid_generate_v4(),
    tenant_id        TEXT        NOT NULL DEFAULT '',
    status           TEXT        NOT NULL DEFAULT 'pending'
                                 CHECK (status IN ('pending','running','complete','failed')),
    task_description TEXT        NOT NULL,
    config           JSONB       NOT NULL DEFAULT '{}',
    correlation_id   TEXT        NOT NULL DEFAULT '',
    created_at       TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at       TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_agent_runs_status     ON agent_runs (status);
CREATE INDEX IF NOT EXISTS idx_agent_runs_tenant_id  ON agent_runs (tenant_id);
CREATE INDEX IF NOT EXISTS idx_agent_runs_created_at ON agent_runs (created_at DESC);

-- ── agent_steps ──────────────────────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS agent_steps (
    id            UUID        PRIMARY KEY DEFAULT uuid_generate_v4(),
    run_id        UUID        NOT NULL REFERENCES agent_runs(id) ON DELETE CASCADE,
    step_name     TEXT        NOT NULL,
    tool          TEXT        NOT NULL DEFAULT '',
    status        TEXT        NOT NULL DEFAULT 'pending'
                              CHECK (status IN ('pending','running','complete','failed','skipped')),
    input_data    JSONB       NOT NULL DEFAULT '{}',
    result        JSONB       NOT NULL DEFAULT '{}',
    error_message TEXT,
    created_at    TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at    TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_agent_steps_run_id ON agent_steps (run_id);
CREATE INDEX IF NOT EXISTS idx_agent_steps_status ON agent_steps (status);

-- ── tool_results ─────────────────────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS tool_results (
    id          UUID        PRIMARY KEY DEFAULT uuid_generate_v4(),
    run_id      UUID        NOT NULL REFERENCES agent_runs(id) ON DELETE CASCADE,
    step_id     UUID        NOT NULL REFERENCES agent_steps(id) ON DELETE CASCADE,
    tool_name   TEXT        NOT NULL,
    input_data  JSONB       NOT NULL DEFAULT '{}',
    output_data JSONB       NOT NULL DEFAULT '{}',
    tokens_used INTEGER     NOT NULL DEFAULT 0,
    cost_usd    NUMERIC(12,8) NOT NULL DEFAULT 0,
    created_at  TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_tool_results_run_id  ON tool_results (run_id);
CREATE INDEX IF NOT EXISTS idx_tool_results_step_id ON tool_results (step_id);

-- ── lead_candidates ──────────────────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS lead_candidates (
    id              UUID        PRIMARY KEY DEFAULT uuid_generate_v4(),
    run_id          UUID        NOT NULL REFERENCES agent_runs(id) ON DELETE CASCADE,
    company_name    TEXT        NOT NULL,
    website         TEXT,
    contact_name    TEXT,
    contact_email   TEXT,
    contact_phone   TEXT,
    address         TEXT,
    state           TEXT,
    industry        TEXT,
    equipment_types TEXT[]      NOT NULL DEFAULT '{}',
    source_url      TEXT,
    source_type     TEXT        NOT NULL DEFAULT 'web_search',
    raw_data        JSONB       NOT NULL DEFAULT '{}',
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_lead_candidates_run_id ON lead_candidates (run_id);
CREATE INDEX IF NOT EXISTS idx_lead_candidates_state  ON lead_candidates (state);

-- ── lead_scores ──────────────────────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS lead_scores (
    id         UUID        PRIMARY KEY DEFAULT uuid_generate_v4(),
    lead_id    UUID        NOT NULL REFERENCES lead_candidates(id) ON DELETE CASCADE,
    run_id     UUID        NOT NULL REFERENCES agent_runs(id) ON DELETE CASCADE,
    score      NUMERIC(4,3) NOT NULL CHECK (score BETWEEN 0 AND 1),
    confidence NUMERIC(4,3) NOT NULL CHECK (confidence BETWEEN 0 AND 1),
    reasoning  TEXT        NOT NULL DEFAULT '',
    signals    JSONB       NOT NULL DEFAULT '{}',
    scored_at  TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_lead_scores_lead_id ON lead_scores (lead_id);
CREATE INDEX IF NOT EXISTS idx_lead_scores_run_id  ON lead_scores (run_id);
CREATE INDEX IF NOT EXISTS idx_lead_scores_score   ON lead_scores (score DESC);
