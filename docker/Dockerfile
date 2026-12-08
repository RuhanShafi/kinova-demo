# syntax=docker/dockerfile:1
#
# Kinova demo ROS 2 image.
#   base : ROS 2 desktop + MoveIt + ros2_control + Kinova driver + Mesa graphics
#   deps : underlay workspace with any pinned source packages from src/kinova.repos
#   dev  : non-root user matching the host UID/GID, overlay workspace built
#
# Build:  docker compose build    (passes USER_UID/USER_GID from .env)

ARG ROS_DISTRO=jazzy

########################################################################
FROM osrf/ros:${ROS_DISTRO}-desktop AS base

ARG ROS_DISTRO
ENV ROS_DISTRO=${ROS_DISTRO} \
    DEBIAN_FRONTEND=noninteractive \
    LANG=C.UTF-8 \
    LC_ALL=C.UTF-8

RUN apt-get update && apt-get install -y --no-install-recommends \
      # build tooling
      git \
      python3-colcon-common-extensions \
      python3-vcstool \
      python3-pip \
      sudo \
      # graphics: Mesa covers Intel/AMD and software rendering
      mesa-utils \
      libgl1-mesa-dri \
      libglx-mesa0 \
      # ROS: motion planning + control
      ros-${ROS_DISTRO}-moveit \
      ros-${ROS_DISTRO}-ros2-control \
      ros-${ROS_DISTRO}-ros2-controllers \
      ros-${ROS_DISTRO}-rmw-cyclonedds-cpp \
    && rm -rf /var/lib/apt/lists/*

# CycloneDDS is more forgiving than the default on multi-NIC showcase laptops
ENV RMW_IMPLEMENTATION=rmw_cyclonedds_cpp

########################################################################
FROM base AS deps

ENV UNDERLAY_WS=/opt/underlay_ws
WORKDIR ${UNDERLAY_WS}

# Pinned source packages: ros2_kortex (driver + bringup). The driver downloads
# Kinova's prebuilt Kortex API at build time, which exists only for x86_64.
COPY src/kinova.repos /tmp/kinova.repos
RUN mkdir -p src \
    && vcs import --input /tmp/kinova.repos src \
    && . /opt/ros/${ROS_DISTRO}/setup.sh \
    && apt-get update \
    && rosdep update --rosdistro ${ROS_DISTRO} \
    && rosdep install --from-paths src --ignore-src -y -r --rosdistro ${ROS_DISTRO} \
    && rm -rf /var/lib/apt/lists/* \
    && if [ -n "$(ls -A src)" ]; then \
         colcon build --merge-install --cmake-args -DCMAKE_BUILD_TYPE=Release; \
       fi \
    && rm -rf build log

########################################################################
FROM deps AS dev

ARG USERNAME=ros
ARG USER_UID=1000
ARG USER_GID=1000

# Ubuntu 24.04 images ship a default "ubuntu" user on UID 1000; remove it so the
# host UID can be reused. Reuse an existing group if the host GID is taken.
RUN if id -u ubuntu >/dev/null 2>&1; then userdel -r ubuntu; fi \
    && if ! getent group ${USER_GID} >/dev/null; then groupadd --gid ${USER_GID} ${USERNAME}; fi \
    && useradd --uid ${USER_UID} --gid ${USER_GID} -m -s /bin/bash ${USERNAME} \
    && usermod -aG video ${USERNAME} \
    && echo "${USERNAME} ALL=(root) NOPASSWD:ALL" > /etc/sudoers.d/${USERNAME} \
    && chmod 0440 /etc/sudoers.d/${USERNAME}

ENV OVERLAY_WS=/home/${USERNAME}/ws
WORKDIR ${OVERLAY_WS}

# Bake the demo packages into the image so it runs without the repo mounted
# (e.g. pulled from GHCR on a showcase laptop).
COPY --chown=${USER_UID}:${USER_GID} src/ src/
RUN . /opt/ros/${ROS_DISTRO}/setup.sh \
    && if [ -f "${UNDERLAY_WS}/install/setup.sh" ]; then . "${UNDERLAY_WS}/install/setup.sh"; fi \
    && apt-get update \
    && rosdep install --from-paths src --ignore-src -y -r --rosdistro ${ROS_DISTRO} \
    && rm -rf /var/lib/apt/lists/* \
    && chown -R ${USER_UID}:${USER_GID} ${OVERLAY_WS}

COPY docker/entrypoint.sh /entrypoint.sh
RUN chmod +x /entrypoint.sh

USER ${USERNAME}
RUN . /opt/ros/${ROS_DISTRO}/setup.sh \
    && if [ -f "${UNDERLAY_WS}/install/setup.sh" ]; then . "${UNDERLAY_WS}/install/setup.sh"; fi \
    && colcon build --symlink-install

# Interactive shells get the same environment as the entrypoint
RUN printf '%s\n' \
      'source /opt/ros/${ROS_DISTRO}/setup.bash' \
      '[ -f ${UNDERLAY_WS}/install/setup.bash ] && source ${UNDERLAY_WS}/install/setup.bash' \
      '[ -f ${OVERLAY_WS}/install/setup.bash ] && source ${OVERLAY_WS}/install/setup.bash' \
      > ~/.ros_env \
    && echo 'source ~/.ros_env' >> ~/.bashrc

ENTRYPOINT ["/entrypoint.sh"]
CMD ["bash"]
