#!/usr/bin/env bash
# Kinova demo launcher.
#
#   ./scripts/run.sh sim            MoveIt + RViz with a simulated arm
#   ./scripts/run.sh real [IP]      MoveIt + RViz on the real arm (default ROBOT_IP)
#   ./scripts/run.sh shell          open a shell in the container
#   ./scripts/run.sh build          rebuild the image locally
#   ./scripts/run.sh down           stop the container
#
# Extra args after sim/real are passed to ros2 launch, e.g. robot:=gen3_lite
set -euo pipefail
cd "$(dirname "$0")/.."

"$(dirname "$0")/setup_host.sh"
set -a; source .env; set +a

ensure_up() {
  # The published image is built for UID/GID 1000 (the usual first Linux user).
  # Anyone else builds locally so files in src/ stay owned by them.
  if ! docker image inspect "$IMAGE" >/dev/null 2>&1; then
    if [ "$USER_UID:$USER_GID" = "1000:1000" ] && docker compose pull --quiet 2>/dev/null; then
      :
    else
      docker compose build
    fi
  fi
  docker compose up -d --wait 2>/dev/null || docker compose up -d
}

in_container() { docker compose exec ros /entrypoint.sh "$@"; }

build_ws() { in_container bash -c 'cd ~/ws && colcon build --symlink-install 2>&1 | tail -3'; }

cmd="${1:-sim}"; shift || true
case "$cmd" in
  sim)
    ensure_up; build_ws
    in_container ros2 launch kinova_demo demo.launch.py sim:=true "$@" ;;
  real)
    ip="${1:-$ROBOT_IP}"; [ $# -gt 0 ] && shift
    ping -c1 -W2 "$ip" >/dev/null 2>&1 || echo "[run] warning: arm at $ip is not answering ping; check the Ethernet link and that your NIC is on 192.168.1.x" >&2
    ensure_up; build_ws
    in_container ros2 launch kinova_demo demo.launch.py robot_ip:="$ip" "$@" ;;
  shell) ensure_up; docker compose exec ros bash ;;
  build) docker compose build ;;
  down)  docker compose down ;;
  *) sed -n '2,10p' "$0"; exit 1 ;;
esac
