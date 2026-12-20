#!/usr/bin/env bash
set -euo pipefail

COMPOSE_FILE="docker-compose.prod.yml"

# Images are built and published by CI (see .github/workflows/deploy.yml); this
# host only pulls them. That keeps deploys reproducible and avoids building on
# the server. IMAGE_TAG is the commit SHA passed by the workflow.
REGISTRY="${REGISTRY:-ghcr.io/kalpeshtawde}"
IMAGE_TAG="${IMAGE_TAG:-latest}"

usage() {
  cat <<EOF
Usage: ./scripts/deploy.sh <mode>

Modes:
  frontend-fast  Refresh nginx with the CI-built frontend assets (fastest)
  full-stack     Pull api/worker/vega images, restart services, run migrations

Examples:
  ./scripts/deploy.sh frontend-fast
  ./scripts/deploy.sh full-stack
EOF
}

require_env_file() {
  if [ ! -f .env ]; then
    echo "❌ .env file not found. Copy .env.example and fill in values."
    exit 1
  fi
}

ensure_sandbox_image() {
  # Code execution fails without this image. It is published by CI, so pull it
  # rather than building it here.
  if docker image inspect pypycode-sandbox:latest >/dev/null 2>&1; then
    echo "→ Sandbox image present"
    return
  fi
  echo "→ Pulling sandbox image ($IMAGE_TAG)..."
  docker pull "$REGISTRY/pypycode-sandbox:$IMAGE_TAG"
  docker tag "$REGISTRY/pypycode-sandbox:$IMAGE_TAG" pypycode-sandbox:latest
}

deploy_frontend_fast() {
  echo "⚡ Fast frontend deploy"
  echo "→ Using prebuilt frontend dist from CI..."

  ensure_sandbox_image

  echo "→ Reloading nginx..."
  docker compose -f "$COMPOSE_FILE" up -d nginx
  docker compose -f "$COMPOSE_FILE" exec nginx nginx -s reload

  echo "✅ Frontend deployed (fast mode)."
}

deploy_full_stack() {
  echo "🚀 Full-stack deploy"
  ensure_sandbox_image

  echo "→ Pulling production images ($IMAGE_TAG)..."
  docker compose -f "$COMPOSE_FILE" pull api worker vega

  echo "→ Starting production services..."
  docker compose -f "$COMPOSE_FILE" up -d --no-build api worker vega nginx redis

  echo "→ Running migrations..."
  docker compose -f "$COMPOSE_FILE" exec api flask --app app db upgrade

  echo "✅ Full-stack deploy complete."
}

main() {
  if [ "${1:-}" = "" ] || [ "${1:-}" = "-h" ] || [ "${1:-}" = "--help" ]; then
    usage
    exit 0
  fi

  local mode="$1"

  echo "PyPyCode deployment"
  echo "===================="
  require_env_file

  case "$mode" in
    frontend-fast)
      deploy_frontend_fast
      ;;
    full-stack)
      deploy_full_stack
      ;;
    *)
      echo "❌ Unknown mode: $mode"
      echo ""
      usage
      exit 1
      ;;
  esac
}

main "$@"
