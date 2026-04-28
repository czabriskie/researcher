# Agent Instructions

This file helps AI coding agents (Copilot, Claude, Cursor, etc.) navigate and contribute to the **researcher** codebase efficiently.

---

## What this project is

An **agentic lead-discovery service** that finds banks and lenders offering high-interest equipment loans (semis, trailers, excavators, etc.) for bank sales teams. A user submits a natural-language task; an LLM orchestrator plans steps; worker Lambdas execute them; leads are scored and surfaced in a React UI.

---

## Repo map — where things live

```
infra/                  ← Terraform. Touch this when changing AWS resources.
  bootstrap/            One-time remote-state setup. Run once per account.
  modules/
    networking/         VPC, subnets, security groups (lambda_sg, db_sg)
    auth/               Cognito User Pool + App Client + Hosted UI domain
    storage/            S3 buckets: artifacts (private) + frontend (CloudFront OAC)
    database/           Aurora PostgreSQL Serverless v2 cluster + instance
    queues/             SQS task-queue + result-queue, each with a DLQ
    compute/            All 6 Lambda functions driven by a for_each locals map
    api_gateway/        HTTP API, Cognito JWT authorizer, 5 routes
    frontend/           CloudFront distribution + OAC + S3 bucket policy
    observability/      CloudWatch alarms (errors, throttles, DLQ depth), SNS, Insights query
  environments/
    dev.tfvars          ← Default dev overrides. No secrets here.
  main.tf               Root module wiring + Secrets Manager resources
  variables.tf          All root input variables (add new ones here)
  outputs.tf            All root outputs (add new ones here)

backend/                ← Python Lambda source. Each sub-directory = one Lambda or shared layer.
  shared/
    models.py           Dataclasses: AgentRun, AgentStep, ToolResult, LeadCandidate, LeadScore
    db.py               psycopg2 helpers. All DB access goes through here.
    model_client.py     LLM router: call_model(task_type, prompt) → str
    correlation.py      get_logger(name) → logger with correlation_id injected
    tool_registry.py    TOOLS dict — single source of truth for available agent tools
  api/
    handler.py          API Gateway Lambda entry point; routes by method+path
    routes/runs.py      Handlers for POST /runs, GET /runs, GET /runs/{id}
    routes/leads.py     Handlers for GET /runs/{id}/leads and CSV export
  orchestrator/
    handler.py          SQS-triggered entry point; loops over records
    planner.py          create_plan(run) → list of step dicts via LLM
    dispatcher.py       dispatch_step(step, queue_url) → sends SQS message
  workers/
    web_search/handler.py   Calls Serper.dev; creates LeadCandidates
    scraper/handler.py      urllib + BeautifulSoup; updates LeadCandidates
    enrichment/handler.py   Normalizes/deduplicates leads; keyword equipment classification
    scorer/handler.py       LLM scoring; creates LeadScores
  migrations/
    001_initial.sql     Full DB schema. Run once against the Aurora cluster.
  requirements.txt      Runtime deps (psycopg2-binary, boto3, anthropic, openai, bs4, requests)
  requirements-dev.txt  Test deps (pytest, pytest-mock, moto)

frontend/               ← React 18 + TypeScript + Tailwind + AWS Amplify (Cognito auth)
  src/
    types/index.ts      All TypeScript interfaces mirroring backend models
    aws-exports.ts      Amplify config; reads VITE_* env vars
    lib/api.ts          Typed fetch wrapper; auto-attaches Bearer token
    lib/auth.ts         Amplify sign-in/out/getAccessToken helpers
    lib/utils.ts        formatDate, exportToCsv, statusColor
    pages/              LoginPage, DashboardPage, NewRunPage, RunDetailPage, LeadsPage
    components/         Layout, RunCard, RunStepsTimeline, LeadsTable, StatusBadge, LoadingSpinner
  .env.example          Required env vars: VITE_API_BASE_URL, VITE_COGNITO_*

scripts/
  bootstrap-state.sh   Run once to create S3 + DynamoDB Terraform remote state
  deploy.sh            Build Lambda ZIPs + terraform apply dev.tfvars

docs/
  runbook.md           Full ops guide: monitoring, troubleshooting, secret rotation
```

---

## Key conventions

### Python backend

- **Every Lambda handler** must be named `lambda_handler(event, context)` — Terraform sets `handler = "handler.lambda_handler"` for all functions.
- **Logging**: always use `get_logger(__name__)` from `shared.correlation` — never `logging.getLogger` directly. This injects `correlation_id` into every log line.
- **DB writes**: always use parameterized queries (`execute_write(sql, (param,))`). Never string-format SQL.
- **Error handling**: every worker `try/except` must call `db.update_step(step_id, "failed", ...)` and then `raise` so SQS routes the message to the DLQ.
- **Secrets**: all API keys come from Secrets Manager via env var ARNs (`DB_SECRET_ARN`, `LLM_SECRET_ARN`, `SERPER_SECRET_ARN`). Never hardcode keys.
- **JSON serialization**: use `dataclasses.asdict(model)` — do not write custom serializers.
- **Imports inside workers**: import `shared` as `from shared import db` (the shared layer is mounted at `/opt/python/shared/` in Lambda).

### Terraform

- **Naming**: all resources follow `${var.project}-<purpose>-${var.env}` (e.g. `researcher-orchestrator-dev`).
- **Tagging**: every resource must have `tags = local.tags` where `local.tags = { Project = var.project, Environment = var.env }`.
- **Adding a Lambda**: add a new entry to `local.lambda_configs` in `infra/modules/compute/main.tf`. The `for_each` will create the function, IAM role, log group automatically. If it needs an SQS trigger, add the key to `local.worker_keys`.
- **New Secrets Manager secrets**: create them in `infra/main.tf` alongside the existing three, then pass the ARN to the compute module as a new variable.
- **After any Terraform change**: run `terraform validate` in `infra/` to catch errors before applying.

### Frontend

- **Strict TypeScript**: no `any`. All API shapes live in `src/types/index.ts` — update there first when the API changes.
- **Styling**: Tailwind utility classes only — no custom CSS files or inline styles.
- **Data fetching**: use TanStack Query (`useQuery`, `useMutation`). Do not use `useEffect` + `fetch` directly.
- **Auth**: use helpers in `src/lib/auth.ts`. Never access Amplify directly from pages/components.
- **Polling**: `DashboardPage` polls `listRuns` every 10s; `RunDetailPage` polls every 5s while status is `pending` or `running`. Use `refetchInterval` in `useQuery`.

---

## How the agentic loop works (important for changes to orchestrator/workers)

```
1. User POSTs /runs  →  api/routes/runs.py creates AgentRun (status=pending)
                        sends {run_id} to task-queue

2. Orchestrator Lambda triggered by SQS
   → planner.create_plan(run) calls Claude with TOOLS list
   → returns [{step_name, tool, input}, ...]
   → for each step: creates AgentStep (status=pending), dispatches to task-queue

3. Worker Lambda triggered by SQS (batch_size=1)
   → reads run_id + step_id + tool + input from message
   → does its work (search / scrape / enrich / score)
   → writes ToolResult to DB
   → updates LeadCandidates or LeadScores
   → calls db.update_step(step_id, "complete", result)

4. Orchestrator polls DB every 10s waiting for all steps to reach complete/failed
   → when done: updates run status to complete (or failed)

5. Frontend polls /runs/{id} every 5s → shows step progress → shows "View Leads" when done
```

**To add a new worker tool:**
1. Create `backend/workers/<name>/handler.py` following the pattern of existing workers
2. Add entry to `TOOLS` in `backend/shared/tool_registry.py`
3. Add Lambda config to `local.lambda_configs` in `infra/modules/compute/main.tf`
4. Add the key to `local.worker_keys` so the SQS trigger is created
5. Include the new tool name in the planner system prompt in `backend/orchestrator/planner.py`

---

## Data model quick reference

```
agent_runs          id, tenant_id, status, task_description, config (JSONB), correlation_id
agent_steps         id, run_id, step_name, tool, status, input_data, result, error_message
tool_results        id, run_id, step_id, tool_name, input_data, output_data, tokens_used, cost_usd
lead_candidates     id, run_id, company_name, website, contact_*, address, state, equipment_types (TEXT[]), source_url, raw_data (JSONB)
lead_scores         id, lead_id, run_id, score (0-1), confidence (0-1), reasoning, signals (JSONB)
```

All PKs are UUIDs. All timestamps are TIMESTAMPTZ. JSONB columns accept arbitrary dicts. See `backend/migrations/001_initial.sql` for full DDL.

---

## API routes

| Method | Path | Handler | Auth |
|--------|------|---------|------|
| POST | `/runs` | `routes/runs.create_run` | Cognito JWT |
| GET | `/runs` | `routes/runs.list_runs` | Cognito JWT |
| GET | `/runs/{run_id}` | `routes/runs.get_run` | Cognito JWT |
| GET | `/runs/{run_id}/leads` | `routes/leads.get_leads` | Cognito JWT |
| GET | `/runs/{run_id}/leads/export` | `routes/leads.export_leads_csv` | Cognito JWT |

All responses include `X-Correlation-ID` header. Error bodies: `{"error": "message"}`.

---

## Environment variables per Lambda

| Variable | Used by | Source |
|----------|---------|--------|
| `DB_SECRET_ARN` | all | Secrets Manager → `researcher/db_password` |
| `LLM_SECRET_ARN` | orchestrator, scorer | Secrets Manager → `researcher/llm_api_key` |
| `SERPER_SECRET_ARN` | web_search | Secrets Manager → `researcher/serper_api_key` |
| `TASK_QUEUE_URL` | api, orchestrator | SQS task queue URL |
| `RESULT_QUEUE_URL` | api, orchestrator | SQS result queue URL |
| `ARTIFACTS_BUCKET` | all | S3 artifacts bucket name |
| `ENV` | all | `"dev"` in dev environment |

---

## Running things locally (dev shortcuts)

```bash
# Validate Terraform without deploying
cd infra && terraform validate

# Lint Python
cd backend && python -m py_compile shared/db.py orchestrator/handler.py ...

# Run Python tests (requires moto for AWS mocks)
cd backend && pip install -r requirements-dev.txt && pytest

# Run frontend dev server
cd frontend && npm install && npm run dev
# App available at http://localhost:5173
# Set .env with real API/Cognito values, or point to local mocks

# Build frontend
cd frontend && npm run build   # outputs to frontend/dist/
```

---

## Secrets in Secrets Manager (never in code or tfvars)

| Secret name | Format | Used for |
|-------------|--------|---------|
| `researcher/db_password` | plain string | Aurora master password |
| `researcher/llm_api_key` | `{"anthropic_key":"...","openai_key":"..."}` | Planner + scorer LLM calls |
| `researcher/serper_api_key` | `{"api_key":"..."}` | Web search worker |

---

## CloudWatch log groups

```
/aws/lambda/researcher-api-handler-dev
/aws/lambda/researcher-orchestrator-dev
/aws/lambda/researcher-worker-web-search-dev
/aws/lambda/researcher-worker-scraper-dev
/aws/lambda/researcher-worker-enrichment-dev
/aws/lambda/researcher-worker-scorer-dev
```

Each has 30-day retention. Filter by `correlation_id` to trace a single run end-to-end.

---

## What NOT to do

- Do not hardcode AWS account IDs, region strings, or secret values anywhere in source code or Terraform.
- Do not add `any` types in TypeScript — update `src/types/index.ts` instead.
- Do not call other worker Lambdas directly — all inter-worker communication goes through SQS.
- Do not use `logging.getLogger` in Python — use `get_logger` from `shared.correlation`.
- Do not write raw SQL with string formatting — use parameterized queries via `db.execute_write`.
- Do not commit `.env` files — `.env.example` is the template.
- Do not apply Terraform with `--auto-approve` in non-dev environments.
