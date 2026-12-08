#!/usr/bin/env bash
# One-time (safe to re-run) host setup for the Kinova demo container.
#  - checks Docker + Compose
#  - creates .env from .env.example and fills in host-specific values
#  - picks GPU add-on (NVIDIA / Intel-AMD / software)
#  - allows the container (same UID as you) to open windows on your display
set -euo pipefail
cd "$(dirname "$0")/.."

info() { printf '\033[1;34m[setup]\033[0m %s\n' "$*"; }
warn() { printf '\033[1;33m[setup]\033[0m %s\n' "$*"; }
die()  { printf '\033[1;31m[setup]\033[0m %s\n' "$*" >&2; exit 1; }

command -v docker >/dev/null || die "Docker is not installed: https://docs.docker.com/engine/install/"
docker compose version >/dev/null 2>&1 || die "Docker Compose v2 plugin missing (docker compose)."
docker info >/dev/null 2>&1 || die "Cannot talk to Docker. Is the daemon running and are you in the 'docker' group?"

[ -f .env ] || { cp .env.example .env; info "Created .env from .env.example"; }

# set_env KEY VALUE: replace or append KEY=VALUE in .env
set_env() {
  if grep -q "^$1=" .env; then
    sed -i.bak "s|^$1=.*|$1=$2|" .env && rm -f .env.bak
  else
    echo "$1=$2" >> .env
  fi
}

set_env USER_UID "$(id -u)"
set_env USER_GID "$(id -g)"

compose_files="compose.yaml"
if command -v nvidia-smi >/dev/null 2>&1 && nvidia-smi >/dev/null 2>&1; then
  if docker info 2>/dev/null | grep -qi nvidia; then
    compose_files="$compose_files:compose.nvidia.yaml"
    info "GPU: NVIDIA"
  else
    warn "NVIDIA GPU found but the NVIDIA Container Toolkit is not set up; skipping it."
  fi
fi
if [ -d /dev/dri ]; then
  compose_files="$compose_files:compose.dri.yaml"
  set_env VIDEO_GID "$(getent group video | cut -d: -f3 || echo 44)"
  set_env RENDER_GID "$(getent group render | cut -d: -f3 || echo 109)"
  info "GPU: Mesa via /dev/dri"
fi
[ "$compose_files" = "compose.yaml" ] && warn "No GPU found; RViz will use software rendering."
set_env COMPOSE_FILE "$compose_files"

if [ -n "${DISPLAY:-}" ] && command -v xhost >/dev/null 2>&1; then
  xhost "+SI:localuser:$(id -un)" >/dev/null && info "Display access granted for $(id -un)"
elif [ -z "${DISPLAY:-}" ]; then
  warn "DISPLAY is not set; GUI tools (RViz) will not open."
else
  warn "xhost not found (install xorg-xhost / x11-xserver-utils) if RViz cannot open."
fi

info "Done. Settings are in .env (ROS_DOMAIN_ID, ROBOT, ROBOT_IP)."
