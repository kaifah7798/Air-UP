#!/bin/bash
# ============================================================
# Air-UP IBM Cloud Deployment Script
# ============================================================
set -euo pipefail

# Configuration – edit these values
IBM_CLOUD_REGION="us-south"
IBM_RESOURCE_GROUP="default"
CODE_ENGINE_PROJECT="airup-prod"
CONTAINER_REGISTRY="us.icr.io"
REGISTRY_NAMESPACE="airup"
IMAGE_NAME="airup"
IMAGE_TAG="${IMAGE_TAG:-latest}"

# Colors
RED='\033[0;31m'; GREEN='\033[0;32m'; YELLOW='\033[1;33m'; NC='\033[0m'

log()   { echo -e "${GREEN}[Air-UP]${NC} $1"; }
warn()  { echo -e "${YELLOW}[WARN]${NC} $1"; }
error() { echo -e "${RED}[ERROR]${NC} $1"; exit 1; }

# ── 1. Login to IBM Cloud ──────────────────────────────────
log "Logging in to IBM Cloud..."
ibmcloud login --apikey "${IBM_CLOUD_API_KEY:-}" -r "$IBM_CLOUD_REGION" -g "$IBM_RESOURCE_GROUP"

# ── 2. Build and push Docker image ────────────────────────
log "Building Docker image..."
docker build -t "${CONTAINER_REGISTRY}/${REGISTRY_NAMESPACE}/${IMAGE_NAME}:${IMAGE_TAG}" .

log "Pushing image to IBM Container Registry..."
ibmcloud cr login
docker push "${CONTAINER_REGISTRY}/${REGISTRY_NAMESPACE}/${IMAGE_NAME}:${IMAGE_TAG}"

# ── 3. Set up Code Engine project ─────────────────────────
log "Setting up Code Engine project..."
ibmcloud ce project select --name "$CODE_ENGINE_PROJECT" || \
  ibmcloud ce project create --name "$CODE_ENGINE_PROJECT"

# ── 4. Create / update secrets ────────────────────────────
log "Creating secrets..."
ibmcloud ce secret create --name airup-secrets \
  --from-literal "WATSONX_API_KEY=${WATSONX_API_KEY:-}" \
  --from-literal "WATSONX_PROJECT_ID=${WATSONX_PROJECT_ID:-}" \
  --from-literal "JWT_SECRET=$(openssl rand -hex 32)" \
  --from-literal "APP_SECRET_KEY=$(openssl rand -hex 32)" \
  --from-literal "DATABASE_URL=${DATABASE_URL:-}" \
  --from-literal "OPENAQ_API_KEY=${OPENAQ_API_KEY:-}" \
  --from-literal "WAQI_TOKEN=${WAQI_TOKEN:-}" \
  --from-literal "OPENWEATHER_API_KEY=${OPENWEATHER_API_KEY:-}" \
  2>/dev/null || warn "Secrets already exist; skipping creation."

# ── 5. Create / update app ────────────────────────────────
log "Deploying Air-UP application..."
ibmcloud ce application create \
  --name airup-backend \
  --image "${CONTAINER_REGISTRY}/${REGISTRY_NAMESPACE}/${IMAGE_NAME}:${IMAGE_TAG}" \
  --port 8000 \
  --min-scale 1 \
  --max-scale 10 \
  --cpu 0.5 \
  --memory 1G \
  --env-from-secret airup-secrets \
  --env APP_ENV=production \
  --env LOG_LEVEL=INFO \
  --env USE_MOCK_DATA=false \
  --env GRANITE_MODEL_ID=ibm/granite-13b-instruct-v2 \
  2>/dev/null || \
ibmcloud ce application update \
  --name airup-backend \
  --image "${CONTAINER_REGISTRY}/${REGISTRY_NAMESPACE}/${IMAGE_NAME}:${IMAGE_TAG}"

# ── 6. Get the app URL ────────────────────────────────────
log "Getting application URL..."
APP_URL=$(ibmcloud ce application get --name airup-backend --output json | python3 -c "import sys,json; print(json.load(sys.stdin)['status']['url'])")
log "✓ Air-UP deployed at: ${APP_URL}"
log "✓ API docs: ${APP_URL}/api/docs"
