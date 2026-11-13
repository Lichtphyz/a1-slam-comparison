# Dev environment: rebuild from scratch

Goal: someone (or future me) can rebuild the full setup from this file alone.
Update it whenever the environment changes.

## Host PC
- OS: Ubuntu 24.04
- Native tools: git, VS Code (+ Dev Containers extension), Docker, evo, Foxglove or Lichtblick
- Docker: Docker CE 29.9.3 from Docker's official apt repo (**not** the snap; its
  confinement breaks bind mounts). User added to the `docker` group (log out/in after).
- Automated: `.devcontainer/setup-host.sh` installs Docker CE, adds the docker group,
  installs the Dev Containers extension, creates `../data`, pulls the pinned base,
  builds the image, and grants X11 access. It can be re-run and skips finished steps;
  after the docker-group step, log out/in and run it again.
- TODO: evo, Foxglove/Lichtblick install steps

## ROS dev container (Humble)
- Files: `.devcontainer/Dockerfile`, `.devcontainer/devcontainer.json`
- Base image: `osrf/ros@sha256:fb07245b32187d74350be25323d8ad2f8ca5c25c325759911a1eff2267a49c1e`
  (`osrf/ros:humble-desktop` as of 2026-11-13). To update: pull the tag, get the new
  digest with `docker image inspect osrf/ros:humble-desktop --format '{{index .RepoDigests 0}}'`,
  change `FROM`, and log it in `decisions.md`.
- Image adds: user `ros` (UID/GID 1000, passwordless sudo), colcon, rosdep, git;
  `/opt/ros/humble/setup.bash` sourced in `.bashrc`
- User/ownership: container runs as `ros`; Dev Containers remaps its UID to the host
  user's if that isn't 1000, so files in the repo stay owned by the host user
- Mounts: repo → `/ws` (workspace folder); `../data` → `/data`; `/tmp/.X11-unix`
- Networking: `--net=host` (DDS multicast discovery), `--ipc=host` (Fast DDS shared memory)
- GUI: X11 via XWayland. `DISPLAY` passed through; `initializeCommand` runs
  `xhost +SI:localuser:$USER` on the host each time the container starts
- GPU: `--device=/dev/dri` plus `--group-add` for host `video` (44) and `render`
  (992 on this PC; **differs between machines**, and `setup-host.sh` warns if it doesn't match)
- `postCreateCommand`: `rosdep update`
- Open: VS Code on `a1-robotics-ws` (not `Projects/a1`) → "Dev Containers: Reopen in Container"

## Robot (Jetson Orin Nano Super)
- Image: Yahboom ROSMASTER A1 image (TODO: version/date)
- ROS: Humble (TODO: native or Docker on this image?)
- Own clone of this repo; pull from GitHub
- TODO: foxglove_bridge install

## Networking
- TODO: Wi-Fi setup, ROS_DOMAIN_ID, DDS choice, clock sync (chrony)

## Data storage
- Bags: `~/Projects/a1/data/` (sibling of this repo) on the PC (~100 GB free recommended)

## Change log
| Date | Change |
|---|---|
| 2026-11-11 | File created |
| 2026-11-13 | Docker CE install, Humble dev container (pinned digest), setup-host.sh |
