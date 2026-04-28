# Researcher – Operations Runbook

## Overview

Researcher is a serverless AWS agentic workflow that discovers, scrapes, enriches, and scores equipment-loan leads for bank sales teams. This runbook covers first-time deployment, day-to-day operations, troubleshooting, and secret rotation.

---

## Prerequisites

| Tool | Minimum version | Install |
|------|----------------|---------|
| AWS CLI | 2.x | https://aws.amazon.com/cli/ |
| Terraform | 1.6+ | https://developer.hashicorp.com/terraform/downloads |
| Python | 3.12 | https://python.org |
| Node.js | 20.x | https://nodejs.org |
| zip | any | system package manager |

Configure the `personal` AWS profile:
```bash
aws configure --profile personal
# Region: us-east-1
```

---

## First-Time Deployment

### Step 1 – Bootstrap remote state (run once)

```bash
chmod +x scripts/bootstrap-state.sh
./scripts/bootstrap-state.sh
```

Copy the printed `tfstate_bucket_name` value and replace `PLACEHOLDER` in `infra/main.tf`:

```hcl
backend "s3" {
  bucket = "researcher-tfstate-<your-account-id>"  # ← paste here
  ...
}
```

### Step 2 – Set required secrets

```bash
# Database master password (required by Terraform)
export TF_VAR_db_master_password="$(openssl rand -base64 32)"

# Optionally receive alarm emails
export TF_VAR_alarm_email="you@example.com"
```

### Step 3 – Deploy infrastructure

```bash
chmod +x scripts/deploy.sh
./scripts/deploy.sh
```

Terraform will output all key resource identifiers on success.

### Step 4 – Store real API keys in Secrets Manager

After infrastructure is provisioned, update the placeholder secrets with real values:

```bash
# LLM API keys (JSON with anthropic_key and openai_key)
aws secretsmanager put-secret-value \
  --profile personal \
  --secret-id researcher/llm_api_key \
  --secret-string '{"anthropic_key":"sk-ant-...","openai_key":"sk-..."}'

# Serper.dev web-search API key
aws secretsmanager put-secret-value \
  --profile personal \
  --secret-id researcher/serper_api_key \
  --secret-string '{"api_key":"..."}'
```

### Step 5 – Run database migrations

Connect to Aurora via an EC2 bastion or AWS RDS Data API proxy, then run:

```bash
psql "host=<cluster_endpoint> dbname=researcher user=researcher_admin" \
  -f backend/migrations/001_initial.sql
```

### Step 6 – Configure and deploy the frontend

```bash
cd frontend

# Create .env from example and fill in Terraform outputs
cp .env.example .env
# Edit .env:
#   VITE_API_BASE_URL      = <api_endpoint from terraform output>
#   VITE_COGNITO_USER_POOL_ID = <cognito_user_pool_id>
#   VITE_COGNITO_CLIENT_ID    = <cognito_client_id>
#   VITE_COGNITO_DOMAIN       = <cognito_domain>

npm install
npm run build
```

Sync built assets to the S3 frontend bucket and invalidate CloudFront:

```bash
FRONTEND_BUCKET=$(terraform -chdir=infra output -raw frontend_bucket)
CF_DIST=$(terraform -chdir=infra output -raw cloudfront_distribution_id)

aws s3 sync frontend/dist/ s3://$FRONTEND_BUCKET/ \
  --profile personal --delete

aws cloudfront create-invalidation \
  --profile personal \
  --distribution-id $CF_DIST \
  --paths "/*"
```

### Step 7 – Create a test Cognito user

```bash
USER_POOL=$(terraform -chdir=infra output -raw cognito_user_pool_id)

aws cognito-idp admin-create-user \
  --profile personal \
  --user-pool-id $USER_POOL \
  --username you@example.com \
  --temporary-password "Temp1234!" \
  --user-attributes Name=email,Value=you@example.com Name=email_verified,Value=true
```

---

## Day-to-Day Operations

### Submit a research run (API)

```bash
API=$(terraform -chdir=infra output -raw api_endpoint)
TOKEN="<Cognito JWT access token>"

curl -X POST "$API/runs" \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"task_description":"Find banks offering high-interest equipment loans for semis and trailers in Texas","config":{"max_leads":50,"states":["TX"]}}'
```

### Check run status

```bash
curl "$API/runs/<run_id>" -H "Authorization: Bearer $TOKEN"
```

### View leads

```bash
curl "$API/runs/<run_id>/leads" -H "Authorization: Bearer $TOKEN"
```

---

## Monitoring

### CloudWatch Logs

Each Lambda has a log group at `/aws/lambda/researcher-<name>-dev` with 30-day retention.

```bash
# Stream live orchestrator logs
aws logs tail /aws/lambda/researcher-orchestrator-dev \
  --profile personal --follow
```

### CloudWatch Alarms

The following alarms are configured (all notify the `researcher-alarms-dev` SNS topic):

| Alarm | Condition |
|-------|-----------|
| `*-errors-dev` | Lambda error count ≥ 5 in 5 min |
| `*-throttles-dev` | Lambda throttles ≥ 10 in 5 min |
| `task-dlq-depth-dev` | Task DLQ visible messages ≥ 1 |
| `result-dlq-depth-dev` | Result DLQ visible messages ≥ 1 |

### CloudWatch Insights – all errors

Run the saved query `researcher/dev/all-lambda-errors` in the CloudWatch Insights console, or:

```bash
aws logs start-query \
  --profile personal \
  --log-group-names /aws/lambda/researcher-orchestrator-dev \
  --start-time $(date -d '1 hour ago' +%s) \
  --end-time $(date +%s) \
  --query-string 'fields @timestamp, @message | filter @message like /ERROR/ | sort @timestamp desc | limit 50'
```

---

## Troubleshooting

### Run stuck in `running` state

1. Check orchestrator logs for the correlation_id
2. Check for messages in the task DLQ: `researcher-task-queue-dlq-dev`
3. Check individual worker Lambda logs for the run_id

```bash
aws sqs get-queue-attributes \
  --profile personal \
  --queue-url $(terraform -chdir=infra output -raw task_queue_url | sed 's/task-queue/task-queue-dlq/') \
  --attribute-names ApproximateNumberOfMessages
```

### Lambda database connection failures

- Verify Lambda is in the correct VPC private subnets
- Check security group `researcher-lambda-sg-dev` allows egress to `researcher-db-sg-dev` on port 5432
- Verify `DB_SECRET_ARN` env var is set and the secret contains valid credentials

### LLM API errors

- Check `researcher/llm_api_key` secret has valid keys
- Review scorer/orchestrator logs for HTTP status codes
- Claude rate limits: back-off is automatic; check for 429s indicating sustained overuse

### DLQ messages

Inspect and re-drive failed messages:

```bash
# View DLQ message
aws sqs receive-message \
  --profile personal \
  --queue-url "https://sqs.us-east-1.amazonaws.com/<account>/researcher-task-queue-dlq-dev"

# After fixing root cause, move messages back to main queue via AWS console
# Queues > researcher-task-queue-dlq-dev > Start DLQ Redrive
```

---

## Secret Rotation

Rotate secrets using `aws secretsmanager put-secret-value` (see Step 4 above). Lambda picks up new values on the next cold start (or force a cold start by updating an env var via the console or Terraform).

---

## Tearing Down

```bash
terraform -chdir=infra destroy \
  -var-file=environments/dev.tfvars \
  -var="db_master_password=irrelevant"
```

> **Note:** The S3 remote-state bucket and DynamoDB lock table (created by `bootstrap/`) are NOT destroyed by this command. Remove them manually if desired.

---

## Agent Tuning Backlog (Post-MVP)

- [ ] Improve planner prompt with few-shot examples of high-quality equipment loan lead searches
- [ ] Add FDIC/NCUA regulatory dataset worker for verified lender discovery
- [ ] Add deduplication across runs (same company from multiple sources)
- [ ] Tune scorer thresholds based on sales team feedback
- [ ] Add EventBridge schedule for automated weekly runs
- [ ] Migrate orchestrator to Step Functions if 15-min Lambda limit becomes binding
- [ ] Add vector memory (pgvector) for cross-run lead deduplication
- [ ] Add CRM export (Salesforce / HubSpot) as optional worker
- [ ] Add multi-tenant isolation (per-user run scoping)
