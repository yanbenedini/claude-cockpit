#!/usr/bin/env bash
# Lint do backend, do Dockerfile e do docker-compose.
set -Eeuo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
command -v uv >/dev/null 2>&1 || export PATH="$HOME/.local/bin:$PATH"

BOLD=$'\033[1m'; RESET=$'\033[0m'
step() { printf '\n%s\n' "${BOLD}== $* ==${RESET}"; }

step "backend: ruff"
(cd "$ROOT/backend" && uv run ruff check . && uv run ruff format --check .)

step "frontend: tsc"
(cd "$ROOT/frontend" && npx tsc --noEmit)

if command -v docker >/dev/null 2>&1; then
  step "hadolint"
  docker run --rm -v "$ROOT/.hadolint.yaml:/.hadolint.yaml:ro" -i hadolint/hadolint:2.12.0 \
    hadolint --config /.hadolint.yaml - < "$ROOT/Dockerfile"

  step "dclint"
  docker run --rm -v "$ROOT:/app:ro" -w /app zavoloklom/dclint:latest docker-compose.yml
else
  printf '\n%s\n' "docker ausente: hadolint e dclint ignorados"
fi

printf '\n%s\n' "${BOLD}lint ok${RESET}"
