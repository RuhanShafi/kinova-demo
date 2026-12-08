<h1 align="center">Live Kinova Arm Demo using ROS2</h1>
<h3 align="center">Orginal Built by Ruhan Shafi</h3>

For use in UC ROBO Showcases

## What's inside

A Docker environment with ROS 2 **Jazzy**, MoveIt 2, ros2_control and Kinova's
[`ros2_kortex`](https://github.com/Kinovarobotics/ros2_kortex) driver. It runs
the same way on any Linux machine, with or without a GPU, and works both in
simulation and with a real Gen3 / Gen3 lite arm.

## Quickstart

Needs Docker Engine with the Compose v2 plugin, and a Linux desktop (X11 or Wayland).

```bash
git clone https://github.com/RuhanShafi/kinova-demo.git
cd kinova-demo
./scripts/run.sh sim
```

The first run builds (or pulls) the image, which takes a while. After that,
RViz opens with the arm and MoveIt. Drag the interactive marker, then click
**Plan & Execute**.

| Command | What it does |
|---|---|
| `./scripts/run.sh sim` | Simulated arm with MoveIt + RViz |
| `./scripts/run.sh real [IP]` | Real arm (default `ROBOT_IP` from `.env`) |
| `./scripts/run.sh sim robot:=gen3_lite` | Pick a different arm model |
| `./scripts/run.sh shell` | Shell inside the container |
| `./scripts/run.sh build` | Rebuild the image locally |
| `./scripts/run.sh down` | Stop the container |

Settings live in `.env`, which is created on first run from `.env.example`:

- `ROBOT`: `gen3_7dof` (default), `gen3_6dof` or `gen3_lite`
- `ROBOT_IP`: arm address, Kinova default `192.168.1.10`
- `ROS_DOMAIN_ID`: give each showcase station a different number so arms on
  the same network never pick up each other's commands

## Connecting the real arm

1. Plug the arm into the laptop over Ethernet.
2. Give that network port a static address on the arm's subnet, for example
   `192.168.1.11/24` (in NetworkManager, or
   `sudo ip addr add 192.168.1.11/24 dev <iface>`).
3. Check the link with `ping 192.168.1.10`, then run `./scripts/run.sh real`.

The container uses the host network, so it reaches the arm directly.

## Developing

- Edit packages under `src/`. They are mounted into the container live. Run
  `colcon build --symlink-install` inside `./scripts/run.sh shell`, or let
  `run.sh` do it for you.
- VS Code: **Dev Containers: Reopen in Container** uses `.devcontainer/`.
- Pinned source dependencies are in `src/kinova.repos`. Change the commit
  there and rebuild to upgrade `ros2_kortex`.

## Platform support

| Host | Status |
|---|---|
| Linux, Intel/AMD or no GPU | Supported (Mesa, picked automatically) |
| Linux, NVIDIA GPU | Supported; needs the [NVIDIA Container Toolkit](https://docs.nvidia.com/datacenter/cloud-native/container-toolkit/) |
| Windows 11 (WSL2 + Docker Desktop) | Development and simulation; RViz shows through WSLg |
| macOS | Not supported for GUI use |
| ARM (Raspberry Pi, Jetson, Apple Silicon) | Image is `linux/amd64` only, because Kinova ships its Kortex API for x86_64 only |

## Layout

```
docker/Dockerfile        image: ROS 2 Jazzy + MoveIt + ros2_kortex (built from source)
docker/entrypoint.sh     sources ROS and both workspaces
compose.yaml             main service (host network, display, workspace mounts)
compose.dri.yaml         Intel/AMD GPU add-on    } selected automatically by
compose.nvidia.yaml      NVIDIA GPU add-on       } scripts/setup_host.sh
scripts/                 setup_host.sh (one-time host checks), run.sh (launcher)
src/kinova_demo/         our package: demo launch files
src/kinova.repos         pinned source dependencies
```
