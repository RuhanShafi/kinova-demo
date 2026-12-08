#!/usr/bin/env bash
# Sources ROS 2, the image's underlay workspace, and (if built) the mounted
# overlay workspace, then runs whatever command was passed to the container.
set -e

source "/opt/ros/${ROS_DISTRO}/setup.bash"

if [ -f "${UNDERLAY_WS}/install/setup.bash" ]; then
  source "${UNDERLAY_WS}/install/setup.bash"
fi

if [ -f "${OVERLAY_WS}/install/setup.bash" ]; then
  source "${OVERLAY_WS}/install/setup.bash"
fi

exec "$@"
