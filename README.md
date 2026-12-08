<h1 align="center">Live Kinova Arm Demo using ROS2</h1>
<h3 align="center">Orginal Built by Ruhan Shafi</h3>

For use in UC ROBO Showcases

## What's inside

A Docker environment with ROS 2 **Jazzy**, MoveIt 2, ros2_control and Kinova's
[`ros2_kortex`](https://github.com/Kinovarobotics/ros2_kortex) driver. It runs
the same way on any Linux machine, with or without a GPU, and works both in
simulation and with a real arm. It's set up for the **Kinova Gen3 lite**
(6-DoF with its 2-finger gripper); the 6/7-DoF Gen3 also works via `robot:=`.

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
| `./scripts/run.sh sim robot:=gen3_7dof` | Pick a different arm model |
| `./scripts/run.sh shell` | Shell inside the container |
| `./scripts/run.sh build` | Rebuild the image locally |
| `./scripts/run.sh down` | Stop the container |

Settings live in `.env`, which is created on first run from `.env.example`:

- `ROBOT`: `gen3_lite` (default), `gen3_7dof` or `gen3_6dof`
- `ROBOT_IP`: arm address, Kinova default `192.168.1.10`
- `ROS_DOMAIN_ID`: give each showcase station a different number so arms on
  the same network never pick up each other's commands

## Named poses (Gen3 lite)

In RViz's MotionPlanning panel, choose a pose under **Planning > Goal State**, then click **Plan & Execute**. Use the **arm** planning group for the arm poses and the **gripper** group for the gripper poses.

| Group | Pose | Joints 1-6 (rad) |
|---|---|---|
| arm | `home` | 0, -0.28, 1.309, 0, -1.047, 0 |
| arm | `retract` | -0.0522, 0.3664, 2.53, -1.536, -0.6981, -1.5184 |
| arm | `vertical` | all 0 (arm straight up) |
| gripper | `opened` / `closed` | finger joint -0.09 / 0.96 |

The poses are defined in `src/kinova_demo/config/gen3_lite.srdf`

## Connecting the real arm

1. Power on the Gen3 lite and connect it to the laptop. The arm's factory
   address is `192.168.1.10` (see Kinova's Gen3 lite user guide for its
   connection options).
2. Give that network port a static address on the arm's subnet, for example
   `192.168.1.11/24` (in NetworkManager, or
   `sudo ip addr add 192.168.1.11/24 dev <iface>`).
3. Check the link with `ping 192.168.1.10`, then run `./scripts/run.sh real`.

The container uses the host network, so it reaches the arm directly.

On the real arm the launch also starts `fault_controller`, which clears arm
faults. If the arm stops responding after a collision or e-stop, clear the
fault from Kinova's Web App (open `http://192.168.1.10` in a browser) and relaunch.

## Developing

- Edit packages under `src/`. They are mounted into the container live. Run
  `colcon build --symlink-install` inside `./scripts/run.sh shell`, or let
  `run.sh` do it for you.
- VS Code: **Dev Containers: Reopen in Container** uses `.devcontainer/`.
- Pinned source dependencies are in `src/kinova.repos`. Change the commit
  there and rebuild to upgrade `ros2_kortex`.

See [CONTRIBUTING.md](CONTRIBUTING.md) for the workflow, where things go,
and the checklist to run before opening a pull request.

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
src/kinova_demo/         our package: demo.launch.py (entry point),
                         gen3_lite.launch.py (Gen3 lite bringup, see below),
                         config/gen3_lite.srdf (MoveIt config + named poses)
src/kinova.repos         pinned source dependencies
```

## Why `gen3_lite.launch.py` exists

Kinova's Gen3 lite MoveIt config adds a second, always-simulated
`FakeSystem` hardware block to the robot model, on top of the block that talks
to the real arm. Every joint then belongs to two hardware components; it only
works because the fake one loads last and fails. `gen3_lite.launch.py` is
Kinova's launch file with one change: it builds the robot model straight from
`kortex_description`, so each joint has exactly one owner, in sim and on the
real arm.
