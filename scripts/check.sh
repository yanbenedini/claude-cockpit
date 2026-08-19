#!/usr/bin/env bash
# Roda a suite completa de verificacao: testes, tipos e lint das duas pontas.
set -Eeuo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
command -v uv >/dev/null 2>&1 || export PATH="$HOME/.local/bin:$PATH"

BOLD=$'\033[1m'; RESET=$'\033[0m'
step() { printf '\n%s\n' "${BOLD}== $* ==${RESET}"; }

step "backend: pytest"
(cd "$ROOT/backend" && uv run pytest)

step "backend: ruff"
(cd "$ROOT/backend" && uv run ruff check . && uv run ruff format --check .)

step "backend: mypy"
(cd "$ROOT/backend" && uv run mypy src tests)

step "frontend: tsc"
(cd "$ROOT/frontend" && npx tsc --noEmit)

step "frontend: vitest"
(cd "$ROOT/frontend" && npx vitest run)

printf '\n%s\n' "${BOLD}tudo verde${RESET}"
