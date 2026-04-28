# researcher

Agentic lead discovery service for bank sales teams targeting high-interest equipment loans (semis, trailers, heavy construction machinery).

## How it works

A user submits a natural-language research task ("Find banks offering high-interest equipment loans for semis in Texas"). The orchestrator Lambda asks Claude to plan a sequence of steps, dispatches them to SQS, and four worker Lambdas execute in order — searching the web, scraping pages, normalizing data, and scoring each lead with an LLM. Results land in Aurora PostgreSQL and are visible in the React frontend with CSV export.

## Architecture

```
Browser (React + Cognito)
    ↓
CloudFront → S3 (static frontend)
    ↓
API Gateway (HTTP API + Cognito JWT auth)
    ↓
API Handler Lambda
    ↓
SQS task-queue
    ↓
Orchestrator Lambda  ──→  planner (Claude) → dispatches steps to SQS
    ↓
Worker Lambdas (web_search → scraper → enrichment → scorer)
    ↓
Aurora PostgreSQL Serverless v2  +  S3 artifacts
```

## Repository layout

```
infra/                  Terraform – all AWS infrastructure
  bootstrap/            One-time remote state setup (S3 + DynamoDB)
  modules/
    networking/         VPC, subnets, security groups
    auth/               Cognito User Pool + Hosted UI
    storage/            S3 artifacts + frontend buckets
    database/           Aurora PostgreSQL Serverless v2
    queues/             SQS task/result queues + DLQs
    compute/            6 Lambda functions + IAM roles + shared layer
    api_gateway/        HTTP API + Cognito JWT authorizer + routes
    frontend/           CloudFront distribution + OAC
    observability/      CloudWatch alarms + SNS + Insights query
  environments/
    dev.tfvars          Dev environment variable overrides
backend/                Python Lambda source
  shared/               db.py, models.py, model_client.py, correlation.py, tool_registry.py
  api/                  API Gateway handler + routes/runs.py + routes/leads.py
  orchestrator/         handler.py, planner.py (LLM), dispatcher.py (SQS)
  workers/              web_search/, scraper/, enrichment/, scorer/
  migrations/           001_initial.sql – full PostgreSQL schema
frontend/               React 18 + TypeScript + Tailwind + AWS Amplify
  src/
    pages/              Login, Dashboard, NewRun, RunDetail, Leads
    components/         Layout, RunCard, LeadsTable, StatusBadge, …
    lib/                api.ts, auth.ts, utils.ts (CSV export)
    types/              Shared TypeScript interfaces
scripts/
  bootstrap-state.sh   One-time: creates S3 + DynamoDB remote state
  deploy.sh            Packages Lambdas + terraform apply
docs/
  runbook.md           Full ops guide (monitoring, troubleshooting, rotation)
```

---

## Deployment

### Prerequisites

| Tool | Version |
|------|---------|
| AWS CLI | 2.x |
| Terraform | ≥ 1.6 |
| Python | 3.12 |
| Node.js | 20.x |
| zip | any |

```bash
aws configure --profile personal   # region: us-east-1
```

---

### Step 1 — Bootstrap remote state *(run once)*

```bash
chmod +x scripts/bootstrap-state.sh scripts/deploy.sh
./scripts/bootstrap-state.sh
```

Copy the printed bucket name and replace `PLACEHOLDER` in `infra/main.tf`:

```hcl
backend "s3" {
  bucket = "researcher-tfstate-<your-account-id>"  # ← paste here
}
```

---

### Step 2 — Deploy infrastructure

```bash
export TF_VAR_db_master_password="$(openssl rand -base64 32)"
export TF_VAR_alarm_email="you@example.com"   # optional – CloudWatch alarm emails

./scripts/deploy.sh
```

Terraform outputs all resource identifiers on success. Save them — you'll need them below.

---

### Step 3 — Store real API keys

```bash
# LLM keys (Claude + OpenAI)
aws secretsmanager put-secret-value \
  --profile personal \
  --secret-id researcher/llm_api_key \
  --secret-string '{"anthropic_key":"sk-ant-...","openai_key":"sk-..."}'

# Serper.dev web-search key  (https://serper.dev)
aws secretsmanager put-secret-value \
  --profile personal \
  --secret-id researcher/serper_api_key \
  --secret-string '{"api_key":"..."}'
```

---

### Step 4 — Run database migrations

```bash
# Get the cluster endpoint from Terraform output
DB_HOST=$(terraform -chdir=infra output -raw db_cluster_endpoint)

psql "host=$DB_HOST dbname=researcher user=researcher_admin" \
  -f backend/migrations/001_initial.sql
```

> If Aurora is not publicly accessible (it isn't by default), run this from an EC2 instance in the same VPC, or use AWS RDS Query Editor.

---

### Step 5 — Build and deploy the frontend

```bash
cd frontend
cp .env.example .env
```

Edit `.env` with values from `terraform output`:

```
VITE_API_BASE_URL=<api_endpoint>
VITE_COGNITO_USER_POOL_ID=<cognito_user_pool_id>
VITE_COGNITO_CLIENT_ID=<cognito_client_id>
VITE_COGNITO_DOMAIN=<cognito_domain>
```

```bash
npm install
npm run build
cd ..

FRONTEND_BUCKET=$(terraform -chdir=infra output -raw frontend_bucket)
CF_DIST=$(terraform -chdir=infra output -raw cloudfront_distribution_id)

aws s3 sync frontend/dist/ s3://$FRONTEND_BUCKET/ --profile personal --delete
aws cloudfront create-invalidation --profile personal --distribution-id $CF_DIST --paths "/*"
```

---

### Step 6 — Create your first user

```bash
USER_POOL=$(terraform -chdir=infra output -raw cognito_user_pool_id)

aws cognito-idp admin-create-user \
  --profile personal \
  --user-pool-id $USER_POOL \
  --username you@example.com \
  --temporary-password "Temp1234!" \
  --user-attributes Name=email,Value=you@example.com Name=email_verified,Value=true
```

Open the CloudFront URL from `terraform output cloudfront_domain` and sign in.

---

## Common operations

```bash
# Stream live orchestrator logs
aws logs tail /aws/lambda/researcher-orchestrator-dev --profile personal --follow

# Check task DLQ depth (worker failures land here)
aws sqs get-queue-attributes --profile personal \
  --queue-url https://sqs.us-east-1.amazonaws.com/<account>/researcher-task-queue-dlq-dev \
  --attribute-names ApproximateNumberOfMessages

# Tear down everything
terraform -chdir=infra destroy -var-file=environments/dev.tfvars \
  -var="db_master_password=irrelevant"
```

See **[docs/runbook.md](docs/runbook.md)** for full monitoring, troubleshooting, and secret rotation guidance.

---

## AWS profile

All infrastructure targets the `personal` AWS CLI profile in `us-east-1`.

