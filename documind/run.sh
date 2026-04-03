#!/usr/bin/env bash
set -e

# ─────────────────────────────────────────────
#  DocuMind — one-shot setup & launch script
# ─────────────────────────────────────────────

BOLD="\033[1m"
GREEN="\033[0;32m"
YELLOW="\033[0;33m"
RED="\033[0;31m"
RESET="\033[0m"

info()    { echo -e "${GREEN}[+]${RESET} $*"; }
warn()    { echo -e "${YELLOW}[!]${RESET} $*"; }
error()   { echo -e "${RED}[✗]${RESET} $*"; exit 1; }
heading() { echo -e "\n${BOLD}$*${RESET}"; }

# ── 1. Check Docker ───────────────────────────
heading "Checking dependencies..."

if ! command -v docker &>/dev/null; then
  error "Docker is not installed. Install it from https://docs.docker.com/get-docker/ and re-run."
fi

DOCKER_CMD="docker"
if ! docker info &>/dev/null; then
  if sudo docker info &>/dev/null 2>&1; then
    warn "Docker requires sudo on this machine."
    warn "To fix permanently: sudo usermod -aG docker \$USER && newgrp docker"
    warn "Continuing with sudo..."
    DOCKER_CMD="sudo docker"
  else
    error "Docker daemon is not running. Run: sudo systemctl start docker"
  fi
fi

# Determine compose command
if docker compose version &>/dev/null 2>&1 || sudo docker compose version &>/dev/null 2>&1; then
  COMPOSE="$DOCKER_CMD compose"
elif command -v docker-compose &>/dev/null; then
  COMPOSE="docker-compose"
  [ "$DOCKER_CMD" = "sudo docker" ] && COMPOSE="sudo docker-compose"
else
  warn "Docker Compose not found — attempting to install docker-compose-v2..."
  sudo apt install -y docker-compose-v2 2>/dev/null || \
  sudo apt install -y docker-compose 2>/dev/null || \
    error "Could not install Docker Compose. Run manually: sudo apt install docker-compose-v2"
  COMPOSE="$DOCKER_CMD compose"
fi

info "Docker is ready."

# ── 2. Check / start Ollama ───────────────────
heading "Checking Ollama..."

if ! command -v ollama &>/dev/null; then
  warn "Ollama is not installed."
  echo ""
  echo "  Install it from: https://ollama.com/download"
  echo "  Then re-run this script."
  echo ""
  error "Ollama required — see above."
fi

# Ensure Ollama is running and bound to 0.0.0.0 (required for Docker containers to reach it)
OLLAMA_NEEDS_START=false
if ! curl -sf http://localhost:11434 &>/dev/null; then
  OLLAMA_NEEDS_START=true
elif ss -tlnp 2>/dev/null | grep 11434 | grep -q '127.0.0.1'; then
  # Running but only on loopback — Docker containers can't reach it
  warn "Ollama is running on 127.0.0.1 only — restarting on 0.0.0.0 for Docker access..."
  sudo systemctl stop ollama 2>/dev/null; pkill -9 ollama 2>/dev/null; sleep 2
  OLLAMA_NEEDS_START=true
fi

if [ "$OLLAMA_NEEDS_START" = true ]; then
  info "Starting Ollama server bound to 0.0.0.0..."
  OLLAMA_HOST=0.0.0.0:11434 ollama serve &>/tmp/ollama.log &
  OLLAMA_PID=$!
  for i in $(seq 1 15); do
    sleep 1
    if curl -sf http://localhost:11434 &>/dev/null; then
      break
    fi
    if [ "$i" -eq 15 ]; then
      error "Ollama server did not start in time. Check /tmp/ollama.log"
    fi
  done
  info "Ollama server started (pid $OLLAMA_PID)."
else
  info "Ollama server already running on 0.0.0.0."
fi

# ── 3. Pull required models ───────────────────
heading "Pulling Ollama models (this may take a few minutes on first run)..."

pull_model() {
  local model=$1
  if ollama list 2>/dev/null | grep -q "${model}"; then
    info "Model '${model}' already present — skipping."
  else
    info "Pulling '${model}'..."
    ollama pull "$model" || warn "Could not pull '${model}'. Continuing anyway."
  fi
}

pull_model "llama3"
pull_model "nomic-embed-text"

# Fallback: if llama3 failed, try mistral
if ! ollama list 2>/dev/null | grep -q "llama3"; then
  warn "llama3 not available — trying mistral as fallback..."
  pull_model "mistral"
  export OLLAMA_MODEL=mistral
fi

# ── 4. Build & start services ─────────────────
heading "Building and starting DocuMind services..."
info "This takes ~2-3 minutes on first run (downloading images + building)."
echo ""

cd "$(dirname "$0")"

$COMPOSE up --build -d

# ── 6. Wait for backend health check ─────────
heading "Waiting for backend to be ready..."

for i in $(seq 1 30); do
  sleep 2
  if curl -sf http://localhost:8000/health &>/dev/null; then
    break
  fi
  if [ "$i" -eq 30 ]; then
    warn "Backend health check timed out. Check logs with: docker compose logs backend"
  fi
done

info "Backend is up."

# ── 7. Done ───────────────────────────────────
echo ""
echo -e "${BOLD}────────────────────────────────────────${RESET}"
echo -e "${GREEN}${BOLD}  DocuMind is running.${RESET}"
echo -e "${BOLD}────────────────────────────────────────${RESET}"
echo ""
echo -e "  Platform:   ${BOLD}http://localhost:3000${RESET}"
echo -e "  API:        http://localhost:8000"
echo -e "  Qdrant UI:  http://localhost:6333/dashboard"
echo ""
echo -e "  Stop:   ${BOLD}docker compose down${RESET}"
echo -e "  Logs:   ${BOLD}docker compose logs -f${RESET}"
echo ""
