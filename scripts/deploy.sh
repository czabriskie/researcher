#!/usr/bin/env bash
# deploy.sh – Build Lambda packages (if backend/ source exists) then apply Terraform.
# Prerequisites:
#   export TF_VAR_db_master_password="your-secure-password"

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="${SCRIPT_DIR}/.."
INFRA_DIR="${REPO_ROOT}/infra"
BACKEND_DIR="${REPO_ROOT}/backend"
DIST_DIR="${REPO_ROOT}/dist/lambdas"

echo "==> Checking prerequisites..."

if ! command -v terraform &>/dev/null; then
  echo "ERROR: Terraform is not installed." >&2
  exit 1
fi

if ! command -v aws &>/dev/null; then
  echo "ERROR: AWS CLI is not installed." >&2
  exit 1
fi

if [[ -z "${TF_VAR_db_master_password:-}" ]]; then
  echo "ERROR: TF_VAR_db_master_password is not set." >&2
  echo "  Run: export TF_VAR_db_master_password='your-secure-password'" >&2
  exit 1
fi

# ── Build Lambda packages ─────────────────────────────────────────────────────

if [[ -d "${BACKEND_DIR}" ]]; then
  echo "==> Building Lambda deployment packages..."
  mkdir -p "${DIST_DIR}"

  for service_dir in "${BACKEND_DIR}"/*/; do
    service="$(basename "${service_dir}")"
    if [[ -f "${service_dir}/handler.py" ]]; then
      echo "    Packaging ${service}..."
      zip -j "${DIST_DIR}/${service}.zip" "${service_dir}/handler.py"
    fi
  done

  # Package the shared layer
  if [[ -d "${BACKEND_DIR}/shared" ]]; then
    echo "    Packaging shared layer..."
    LAYER_STAGE="${DIST_DIR}/layer_stage"
    mkdir -p "${LAYER_STAGE}/python"
    cp -r "${BACKEND_DIR}/shared" "${LAYER_STAGE}/python/"
    (cd "${LAYER_STAGE}" && zip -r "${DIST_DIR}/shared_layer.zip" python/)
    rm -rf "${LAYER_STAGE}"
  fi
else
  echo "==> No backend/ directory found – Terraform will use placeholder ZIPs."
fi

# ── Terraform ─────────────────────────────────────────────────────────────────

echo ""
echo "==> Initializing Terraform..."
terraform -chdir="${INFRA_DIR}" init -reconfigure

echo ""
echo "==> Planning..."
terraform -chdir="${INFRA_DIR}" plan \
  -var-file="environments/dev.tfvars" \
  -out=tfplan

echo ""
echo "==> Applying..."
terraform -chdir="${INFRA_DIR}" apply tfplan

echo ""
echo "========================================================"
echo " Deploy complete! Key outputs:"
echo "========================================================"
terraform -chdir="${INFRA_DIR}" output
