#!/usr/bin/env bash
# Sobe o ambiente de desenvolvimento completo: backend (FastAPI com reload) e
# frontend (Vite com HMR). O projeto nao usa banco de dados -- a fonte de dados
# sao os transcripts JSONL lidos direto do disco.
#
# Ctrl+C encerra os dois processos.
set -Eeuo pipefail
set -m # job control: cada processo em seu proprio grupo, para encerrar a arvore

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
BACKEND_DIR="$ROOT/backend"
FRONTEND_DIR="$ROOT/frontend"

BACKEND_PORT="${BACKEND_PORT:-8787}"
FRONTEND_PORT="${FRONTEND_PORT:-5173}"
CLAUDE_DATA_DIRS="${COCKPIT_AUTO_DETECT_DIRS:-$HOME/.claude}"
LOG_LEVEL="${COCKPIT_LOG_LEVEL:-INFO}"

# O .env da raiz vale para o dev tambem. O backend roda com cwd em backend/,
# entao ele nao acharia esse arquivo sozinho.
if [[ -f "$ROOT/.env" ]]; then
  set -a
  # shellcheck disable=SC1091
  source "$ROOT/.env"
  set +a
fi
ALLOW_DELETE="${COCKPIT_ALLOW_DELETE:-false}"
TRASH_DIR="${COCKPIT_TRASH_DIR:-$HOME/.claude-cockpit/trash}"

BOLD=$'\033[1m'; DIM=$'\033[2m'; RESET=$'\033[0m'
CYAN=$'\033[36m'; GREEN=$'\033[32m'; YELLOW=$'\033[33m'; RED=$'\033[31m'

PIDS=()

log()  { printf '%s\n' "${DIM}[dev]${RESET} $*"; }
warn() { printf '%s\n' "${YELLOW}[dev]${RESET} $*"; }
die()  { printf '%s\n' "${RED}[dev]${RESET} $*" >&2; exit 1; }

cleanup() {
  local code=$?
  trap - INT TERM EXIT
  if ((${#PIDS[@]})); then
    log "encerrando..."
    for pid in "${PIDS[@]}"; do
      kill -TERM "-$pid" 2>/dev/null || kill -TERM "$pid" 2>/dev/null || true
    done
    wait 2>/dev/null || true
  fi
  exit "$code"
}
trap cleanup INT TERM EXIT

port_busy() {
  local port="$1"
  if command -v ss >/dev/null 2>&1; then
    [[ -n "$(ss -ltnH "sport = :$port" 2>/dev/null)" ]]
  else
    (exec 3<>"/dev/tcp/127.0.0.1/$port") 2>/dev/null && exec 3>&- && return 0
    return 1
  fi
}

# Procura a primeira porta livre a partir da desejada.
resolve_port() {
  local wanted="$1" label="$2" port="$1"
  for _ in {1..20}; do
    port_busy "$port" || { printf '%s' "$port"; return 0; }
    port=$((port + 1))
  done
  die "nenhuma porta livre para $label a partir de $wanted"
}

who_holds() {
  local port="$1"
  if docker ps --format '{{.Ports}}\t{{.Names}}' 2>/dev/null | grep -q ":$port->"; then
    docker ps --format '{{.Ports}}\t{{.Names}}' 2>/dev/null | awk -v p=":$port->" '$0 ~ p {print $NF; exit}'
  fi
}

# --- pre-requisitos --------------------------------------------------------
command -v npm >/dev/null 2>&1 || die "npm nao encontrado"
if ! command -v uv >/dev/null 2>&1; then
  [[ -x "$HOME/.local/bin/uv" ]] || die "uv nao encontrado. Instale: curl -LsSf https://astral.sh/uv/install.sh | sh"
  export PATH="$HOME/.local/bin:$PATH"
fi

[[ -d "$CLAUDE_DATA_DIRS" ]] || warn "diretorio de dados nao encontrado: $CLAUDE_DATA_DIRS"

# --- dependencias ----------------------------------------------------------
log "sincronizando dependencias do backend"
(cd "$BACKEND_DIR" && uv sync --quiet)

if [[ ! -d "$FRONTEND_DIR/node_modules" ]]; then
  log "instalando dependencias do frontend (primeira execucao)"
  npm install --prefix "$FRONTEND_DIR" --silent
fi

# --- portas ----------------------------------------------------------------
holder="$(who_holds "$BACKEND_PORT")"
if [[ -n "$holder" ]]; then
  warn "porta $BACKEND_PORT ocupada pelo container ${BOLD}$holder${RESET}"
  warn "para liberar: docker compose down"
fi

API_PORT="$(resolve_port "$BACKEND_PORT" backend)"
WEB_PORT="$(resolve_port "$FRONTEND_PORT" frontend)"
[[ "$API_PORT" == "$BACKEND_PORT" ]] || warn "backend movido para $API_PORT"
[[ "$WEB_PORT" == "$FRONTEND_PORT" ]] || warn "frontend movido para $WEB_PORT"

# --- backend ---------------------------------------------------------------
start_api() {
  cd "$BACKEND_DIR"
  COCKPIT_AUTO_DETECT_DIRS="$CLAUDE_DATA_DIRS" \
  COCKPIT_LOG_LEVEL="$LOG_LEVEL" \
  COCKPIT_ALLOW_DELETE="$ALLOW_DELETE" \
  COCKPIT_TRASH_DIR="$TRASH_DIR" \
  COCKPIT_CORS_ORIGINS="http://localhost:$WEB_PORT,http://127.0.0.1:$WEB_PORT" \
    uv run uvicorn claude_cockpit.web.app:app \
      --reload --host 127.0.0.1 --port "$API_PORT" 2>&1 |
    sed -u "s/^/${CYAN}[api]${RESET} /"
}

start_api &
PIDS+=($!)

log "aguardando backend em http://127.0.0.1:$API_PORT"
for i in {1..60}; do
  if curl -sf "http://127.0.0.1:$API_PORT/health" >/dev/null 2>&1; then
    log "${GREEN}backend pronto${RESET}"
    break
  fi
  kill -0 "${PIDS[0]}" 2>/dev/null || die "backend morreu durante a inicializacao"
  ((i == 60)) && die "backend nao respondeu em 30s"
  sleep 0.5
done

# --- frontend --------------------------------------------------------------
start_web() {
  cd "$FRONTEND_DIR"
  VITE_API_PROXY_TARGET="http://127.0.0.1:$API_PORT" \
    npm run dev -- --port "$WEB_PORT" --strictPort 2>&1 |
    sed -u "s/^/${GREEN}[web]${RESET} /"
}

start_web &
PIDS+=($!)

sleep 2
printf '\n'
printf '%s\n' "  ${BOLD}Claude Cockpit${RESET} ${DIM}dev${RESET}"
printf '%s\n' "  ${BOLD}app${RESET}      http://localhost:$WEB_PORT"
printf '%s\n' "  ${DIM}api${RESET}      http://localhost:$API_PORT/docs"
printf '%s\n' "  ${DIM}dados${RESET}    $CLAUDE_DATA_DIRS"
if [[ "$ALLOW_DELETE" == "true" ]]; then
  printf '%s\n' "  ${DIM}exclusao${RESET} ${YELLOW}habilitada${RESET} ${DIM}(lixeira em $TRASH_DIR)${RESET}"
else
  printf '%s\n' "  ${DIM}exclusao${RESET} desabilitada ${DIM}(COCKPIT_ALLOW_DELETE=true para ligar)${RESET}"
fi
printf '%s\n' "  ${DIM}via ssh:${RESET} ssh -L $WEB_PORT:127.0.0.1:$WEB_PORT $(whoami)@$(hostname)"
printf '%s\n' "  ${DIM}Ctrl+C encerra os dois processos${RESET}"
printf '\n'

wait -n
die "um dos processos encerrou"
