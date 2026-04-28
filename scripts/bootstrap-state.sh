#!/usr/bin/env bash
# bootstrap-state.sh – Run ONCE to create the S3 + DynamoDB remote-state backend.
# After it completes, copy the printed bucket name into infra/main.tf's backend block,
# then run scripts/deploy.sh.

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
BOOTSTRAP_DIR="${SCRIPT_DIR}/../infra/bootstrap"

echo "==> Checking prerequisites..."

if ! command -v aws &>/dev/null; then
  echo "ERROR: AWS CLI is not installed." \
       "Install it from https://aws.amazon.com/cli/" >&2
  exit 1
fi

if ! command -v terraform &>/dev/null; then
  echo "ERROR: Terraform is not installed." \
       "Install it from https://developer.hashicorp.com/terraform/downloads" >&2
  exit 1
fi

echo "==> Verifying AWS credentials (profile: personal)..."
aws sts get-caller-identity --profile personal

echo ""
echo "==> Initializing bootstrap Terraform configuration..."
terraform -chdir="${BOOTSTRAP_DIR}" init

echo ""
echo "==> Applying bootstrap resources (S3 bucket + DynamoDB lock table)..."
terraform -chdir="${BOOTSTRAP_DIR}" apply -auto-approve

echo ""
echo "========================================================"
echo " Bootstrap complete!"
echo " Next steps:"
echo "   1. Copy the 'tfstate_bucket_name' output above."
echo "   2. Replace PLACEHOLDER in infra/main.tf backend block."
echo "   3. Run: scripts/deploy.sh"
echo "========================================================"
