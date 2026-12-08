# Contributing

Thanks for helping with the UC ROBO Kinova demo! This guide covers setting up, making a change, and getting it merged.

## Getting set up

You need Docker Engine with the Compose v2 plugin on Linux (Windows 11 with WSL2 works for development). Everything else is inside the container.

```bash
git clone https://github.com/RuhanShafi/kinova-demo.git
cd kinova-demo
./scripts/run.sh sim
```

If RViz opens with the Gen3 lite, you're ready. See the [README](README.md) for the other commands and for connecting to the real arm.

## Making a change

1. Create a branch off `main`: `git checkout -b <your-name>/<short-topic>`.
2. Make your change (see *Where things go* below).
3. Test it (see *Before opening a pull request*).
4. Push and open a pull request against `main`. Say what changed, why, and
   how you tested it. If it changes how the arm moves, say whether you ran it
   on the real arm.

Keep pull requests focused on one change. Small PRs get reviewed faster.

### Commit messages

Write a short summary line in the imperative ("Add retract pose to RViz", not "added stuff"), with more detail in the body if it helps.

## Where things go

| What you're changing | Where |
|---|---|
| Launch files, demo nodes | `src/kinova_demo/` |
| Named poses, MoveIt groups | `src/kinova_demo/config/gen3_lite.srdf` |
| New ROS 2 packages | a new folder under `src/` |
| Pinned source dependencies (`ros2_kortex`, etc.) | `src/kinova.repos` |
| System / apt packages | `docker/Dockerfile` (the `base` stage) |
| Container runtime settings | `compose.yaml` |

**Adding a dependency:** declare it in the package's `package.xml` first. If it's released for Jazzy, `rosdep` installs it when the image builds. If it isn't, add it to `src/kinova.repos` pinned to a **commit hash**, never a branch name, so everyone builds the same thing.

**Upgrading `ros2_kortex`:** change the commit in `src/kinova.repos`, rebuild (`./scripts/run.sh build`) and test both sim and the real arm before opening the PR. Our `gen3_lite.launch.py` and `gen3_lite.srdf` are adapted from Kinova's files, so check whether upstream changed those.

## Working in the container

`src/` is mounted into the container, so edits on your machine show up inside right away. After changing a package, rebuild the workspace:

```bash
./scripts/run.sh shell
colcon build --symlink-install
```

(`run.sh sim` and `run.sh real` rebuild it for you.) Rebuild the **image**
(`./scripts/run.sh build`) only when you change `docker/`, `src/kinova.repos`
or a package's dependencies.

## Before opening a pull request

- [ ] `./scripts/run.sh sim` starts and RViz shows the arm.
- [ ] You can **Plan & Execute** to the `home` pose and back.
- [ ] If you changed the image: `./scripts/run.sh build` succeeds from a clean
      state (`docker compose build --no-cache`).
- [ ] Python passes the ROS 2 linter:
      `ament_flake8 src/kinova_demo` (inside the container).
- [ ] README updated if you changed commands, settings or behaviour.

CI builds the image and checks that the launch files and Kinova packages load on every pull request that touches `docker/`, `src/` or the compose files.

## Working with the real arm

- Test in simulation first. Every time.
- Have someone stand by the arm's emergency stop when you run new motion code.
- Clear the area around the arm before **Plan & Execute** or any direct
  trajectory command.
- Start new motions with low velocity scaling in RViz (0.1 to 0.3).
- Never commit arm passwords or lab network details beyond the factory
  defaults already in `.env.example`.

## Licence

By contributing, you agree your contributions are licensed under the
[MIT License](LICENSE). Files adapted from Kinova's `ros2_kortex` keep their
Apache-2.0 header; keep that header if you edit them.
