# Dev environment: rebuild from scratch

Goal: someone (or future me) can rebuild the full setup from this file alone.
Update it whenever the environment changes.

## Host PC
- OS: Ubuntu 24.04
- Native tools: git, VS Code (+ Dev Containers extension), Docker, Lichtblick
  (`evo` lives in the dev container, not on the host)
- Docker: Docker CE 29.9.3 from Docker's official apt repo (**not** the snap; its
  confinement breaks bind mounts). User added to the `docker` group (log out/in after).
- Automated: `.devcontainer/setup-host.sh` installs Docker CE, adds the docker group,
  installs the Dev Containers extension, creates `../data`, pulls the pinned base,
  builds the image, and grants X11 access. It can be re-run and skips finished steps;
  after the docker-group step, log out/in and run it again.
- Lichtblick 1.30.0 (deliberately one release behind the newest, 1.31.0 from 2026-11-16):
  download `lichtblick-1.30.0-linux-amd64.deb` from the GitHub releases page, check
  sha256 `9ab2ce2a148886b7b92e2d43e5e841692192f677d1feae0df95f2b1ee388ab8e`, then
  `sudo apt install ./lichtblick-1.30.0-linux-amd64.deb`. It opens bags directly
  (Open local file) and connects live to `foxglove_bridge` (ws://<robot>:8765).

## ROS dev container (Humble)
- Files: `.devcontainer/Dockerfile`, `.devcontainer/devcontainer.json`
- Base image: `osrf/ros@sha256:fb07245b32187d74350be25323d8ad2f8ca5c25c325759911a1eff2267a49c1e`
  (`osrf/ros:humble-desktop` as of 2026-11-13). To update: pull the tag, get the new
  digest with `docker image inspect osrf/ros:humble-desktop --format '{{index .RepoDigests 0}}'`,
  change `FROM`, and log it in `decisions.md`.
- Image adds: user `ros` (UID/GID 1000, passwordless sudo), colcon, rosdep, git, nano;
  `/opt/ros/humble/setup.bash` sourced in `.bashrc`
- SLAM/replay tooling (added 2026-11-20): `rtabmap_ros`, `slam_toolbox`, `foxglove_bridge`,
  `rosbag2_storage_mcap`, `image_transport_plugins` (decodes `compressedDepth`), `tf2_tools`,
  `rqt_tf_tree`. apt versions aren't pinned, so the ones installed are listed in
  [dev-env-packages.txt](dev-env-packages.txt). Regenerate it after any rebuild that changes them.
- Nav2 (added 2026-11-28): `navigation2`, `nav2_bringup`, Smac, RPP, MPPI, collision monitor, for
  planning tests on saved maps. Container has 1.1.20, the robot 1.1.18 (same Humble line).
  Neither has Smac's `debug_visualizations` (search expansions).
- `evo` 1.38.0 in its own venv (`/opt/evo`), linked onto PATH (`evo_ape`, `evo_rpe`,
  `evo_traj`, ...). It's kept out of the system Python so it can't replace the numpy that ROS's
  Python packages were built against.
- After changing the Dockerfile: in the container window, run "Dev Containers: Rebuild Container"
  (the Docker layer cache makes it quick if `docker build .devcontainer` already ran).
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
- Container shell from a host terminal (container must be running; run from the repo root):
  `docker exec -it -u ros -w /ws $(docker ps -qf "label=devcontainer.local_folder=$PWD") bash`
- Watching bag replays in Lichtblick/RViz: [bag-replay.md](bag-replay.md). The bridge needs
  `min_qos_depth:=10`, or the static TFs from the bags don't arrive.

## Robot (Jetson Orin Nano Super)
- Image: Yahboom factory image, pre-installed on the M.2 SSD (shipped in the box).
  Hostname `yahboom`, user `jetson`. JetPack 6.2 (L4T R36.4.3), Ubuntu 22.04,
  kernel 5.15.148-tegra. No NVIDIA L4T apt repo is configured, so `apt upgrade`
  does not touch the kernel or BSP.
- ROS: Humble **native** (`/opt/ros/humble`). Yahboom's docs say Orin boards don't
  use Docker (Docker is only for Nano/RPi), although Docker is installed.
  `rmw_cyclonedds_cpp` is installed (by Yahboom, 2025-12-05).
- ROS apt source: `repo.huaweicloud.com/ros2` (Yahboom's mirror).
- Factory state is the baseline: pending updates (1022 after `apt-get update` on
  2026-11-13, ~400+ `ros-humble-*`) are **deliberately not installed** until the
  factory stack has been checked. Log the date in `decisions.md` when they are applied.
- Installed/changed since factory: `/data` partition on the unused SSD space (2026-11-20);
  removed unused public Docker images (Dify, Open WebUI,
  Label Studio, etc.; kept Yahboom's private `ros2-kilted-release` image) and trimmed
  `/var/log/syslog` (2026-11-20; `logrotate` isn't installed, so it will grow again);
  joystick autostart disabled (2026-11-20); `nano` (2026-11-13); `ros-humble-twist-mux` + `-msgs` from apt
  (2026-11-29, after `apt-get update`; only these two packages); `RPLIDAR_TYPE=c1` in `~/.bashrc`
  (2026-11-13); IMU axis patch to `yahboomcar_bringup` (2026-11-14, see `imu-axis-tests.md`). The factory apt index was stale
  (404s), so run `sudo apt-get update` before any `apt install`. Yahboom masked
  `packagekit` (no background updates).
- Login: Yahboom default credentials (see Yahboom docs, "SSH remote login").
  Not changed yet, and Yahboom's own SSH key (`administrator@USER-20231007UV`) is
  still in `authorized_keys`. **TODO: change both** once bring-up is stable.
- Display: Yahboom's `/etc/X11/xorg.conf` forces a headless virtual DP-1 (custom
  EDID) so remote desktop works without a monitor. **A physical DP monitor goes dark
  once the desktop starts**; use remote desktop instead (below).
- Desktop: GDM autologin as `jetson` on X11. ibus Pinyin removed from the input
  sources (US keyboard only). Locale formats and timezone are still zh_CN / UTC+8.
- Remote desktop: gnome-remote-desktop, VNC on 5900 (and RDP on 3389), same
  password as the login. Remmina profiles per network and the stale-session fix:
  [networking.md](networking.md) *SSH and remote desktop*.
- Factory teleop works out of the box (2026-11-13): see `hardware.md`.
- **Startup (since 2026-11-20):** Yahboom's `Handle_ctrl` joystick autostart is
  **disabled** (`~/.config/autostart/sh-1.desktop`, `X-GNOME-Autostart-enabled=false`;
  original kept as `.sh-1.desktop.orig-2026-11-20`). `Servo_Init` (camera servo
  centring + USB audio) stays enabled. The robot runs no ROS stack until started:
  - Desktop **Robot Bringup** button: full stack (`yahboomcar_nav laser_bringup_launch.py`)
    plus the camera (`ascamera hp60c.launch.py`) and `twist_mux` (owns `/cmd_vel`; joystick
    R2 toggle overrides Nav2, see `navigation.md`) in three terminal windows, using the
    `~/.bashrc` env (domain 62). It refuses to start if a chassis driver is already running.
  - Desktop **Robot Stop** button: clean shutdown of all of it (use this rather than just
    closing windows, which can leave nodes holding the serial port).
  - Scripts are versioned in `robot/desktop/` and installed to `~/a1-tools/` on the robot
    by `robot/desktop/install.sh` (run from the PC).
  - To restore Yahboom's behaviour: set `X-GNOME-Autostart-enabled=true` again.
- **Data partition (2026-11-20):** the 256 GB SSD had ~162 GB unallocated after the 93 GB system
  partition (Yahboom's image is sized for a smaller disk). New partition `nvme0n1p16` (label
  `a1data`, ext4, 150.7 GiB) is mounted at **`/data`** via `/etc/fstab` (UUID, `nofail`, 10 s
  device timeout, so boot never blocks on it). `~/bags` is a symlink to `/data/bags`.
  - The backup GPT at the end of the disk was stale (old disk GUID, bad CRC). It was rebuilt from the
    main table while adding p16; `sgdisk -v` now reports no problems.
  - Pre-change backups (main GPT via `sgdisk --backup`, first 1 MiB, `parted` layout) are in
    `~/Projects/a1/vendor/robot-disk-backup-2026-11-20/` on the PC and in `~` on the robot.
    `/etc/fstab.bak-2026-11-20` on the robot.
- Shutdown: desktop power menu or `ssh -t a1 sudo poweroff`; wait for the fan to
  stop before switching off main power.
- **Robot software setup for our stack** (in this order on a fresh factory image; all from 2026-11-29
  unless noted). Patches are in `docs/patches/`, each with apply steps in its header:
  1. IMU axes: `yahboomcar_bringup-imu-rep103.patch`, rebuild `yahboomcar_bringup` (2026-11-14).
  2. Sensor extrinsics (camera fixed joint, lidar yaw 178.55°): `yahboom-a1-extrinsics.patch`,
     rebuild `yahboomcar_description` + `yahboomcar_nav`.
  3. EKF yaw from the IMU only, `/odom` at 30 Hz, no wheel-speed rejection gate (2026-12-01):
     `robot_localization-ekf-a1-imu-yaw.patch` in
     `~/yahboomcar_ros2_ws/software/library_ws/src/robot_localization`, then copy
     `params/ekf_A1.yaml` into that workspace's `install/robot_localization/share/robot_localization/params/`
     (or `colcon build --packages-select robot_localization`). Editing only `src/` has no effect.
     Check: `ros2 topic hz /odom` ≈ 30, and `ros2 param get /ekf_filter_node odom0_twist_rejection_threshold`
     prints 1.797e+308 (no gate). A YAML typo makes the EKF exit silently: no `/odom`, no `ekf_filter_node`.
  4. Joystick into twist_mux, `xspeed_limit` 0.6 (2026-12-01) and `yspeed_limit` 0.225 (proportional
     low-gear steering, 2026-12-04): `yahboom-joy-cmd-vel-joy.patch`, rebuild `yahboomcar_bringup`.
     Check after a fresh Robot Bringup: `ros2 param get /joy_ctrl xspeed_limit` → 0.6,
     `ros2 param get /joy_ctrl yspeed_limit` → 0.225.
  5. This repo: `rsync -a --exclude build/ --exclude install/ --exclude log/ ./ a1:~/a1-robotics-ws/`
     from the PC (no GitHub login on the robot), then on the robot
     `cd ~/a1-robotics-ws && colcon build --packages-select a1_nav --symlink-install`.
     Config edits on the PC take effect after the same rsync (symlink install).
     One-way and no delete: edits made on the robot get overwritten, and files removed on the PC
     stay on the robot. Edit on the PC only; add/remove files in `a1_nav` → rebuild there. Note the
     synced commit (`git rev-parse --short HEAD`) in the run's `run_log.md` entry.
  6. twist_mux: `sudo apt-get update && sudo apt install ros-humble-twist-mux-msgs`, then
     `bash ~/a1-robotics-ws/robot/setup/build-twist-mux.sh` (builds twist_mux 4.3.0 from source in
     `~/a1_deps_ws`). **Not the apt `ros-humble-twist-mux`**: that binary needs
     `libdiagnostic_updater.so`, which the robot's `diagnostic_updater` 4.0.3 doesn't have, and
     upgrading diagnostic_updater would touch Nav2 and RTAB-Map. (The apt twist_mux was
     installed first and is still there, unused: the workspace overlay shadows it.)
  7. Desktop buttons: `robot/desktop/install.sh` from the PC (Bringup now opens Bringup,
     Camera and Mux windows).
  Each Yahboom file patched keeps a `.orig` copy in `~` on the robot.
- TODO: foxglove_bridge install

## Networking
All of it (travel router, home Wi-Fi, Ethernet, robot hotspot, SSH aliases, Remmina
profiles, the ROS link and CycloneDDS settings, measurements) is in
[networking.md](networking.md). In short: demos and field tests use the travel router
(robot `192.168.8.121`, `ssh a1-router`); in a container shell,
`source /ws/robot/robot-link.sh` joins the robot's ROS graph.

## Data storage
- Bags: `~/Projects/a1/data/` (sibling of this repo) on the PC (~100 GB free recommended).
  In the dev container it's `/data`.
- Robot → PC copy: `scripts/robot-sync.sh` (run on the host):
  - `space`: robot disk space + bag folder size
  - `bags`: robot `~/bags/` → `~/Projects/a1/data/bags/`
  - `vendor`: snapshot of Yahboom URDF/launch/params + robot env and package list →
    `~/Projects/a1/vendor/yahboom-<date>/`
  - `-n` for a dry run. It never deletes, and partial copies resume.
- Backup: a copy of the bags is on a USB drive (since 2026-11-26).
- Vendor snapshots: `~/Projects/a1/vendor/` (outside git; reference them by date in `run_log.md`).

## Eval notebook environment (host)

Jupyter is not in the dev container. The metric notebook
(`projects/slam-comparison/eval/metrics_walkthrough.ipynb`) runs in a host venv, outside git:
```
python3 -m venv ~/Projects/a1/venvs/eval
~/Projects/a1/venvs/eval/bin/pip install -r projects/slam-comparison/eval/requirements-notebook.txt
```
In VS Code pick `~/Projects/a1/venvs/eval/bin/python` as the notebook kernel. To re-run it headless:
`~/Projects/a1/venvs/eval/bin/jupyter nbconvert --to notebook --execute --inplace metrics_walkthrough.ipynb`
(from `projects/slam-comparison/eval/`). It reads the pipeline outputs in `~/Projects/a1/data/eval/`.

## Report build (LaTeX, host)

The report source is `projects/slam-comparison/paper/` (IEEEtran). It needs TeX Live on the host
(not in the dev container):
```
sudo apt install latexmk texlive-latex-extra texlive-publishers texlive-science
projects/slam-comparison/paper/build.sh     # -> paper/main.pdf
```
`pandoc` (optional) converts it to .docx or Markdown (`paper/README.md`, "Switching").

## Change log
| Date | Change |
|---|---|
| 2026-11-11 | File created |
| 2026-11-13 | Docker CE install, Humble dev container (pinned digest), setup-host.sh |
| 2026-11-13 | Robot: first boot, Wi-Fi, SSH aliases, remote desktop, headless display notes |
| 2026-11-13 | nano added to the dev container image and installed on the robot |
| 2026-11-20 | SLAM/replay tooling + evo in the container; Lichtblick on the host; robot-sync.sh |
| 2026-11-20 | Robot: 150 GB `/data` partition for bags (backup GPT repaired); Wi-Fi 5 GHz preference |
| 2026-11-20 | Robot: Yahboom joystick autostart disabled; Robot Bringup/Stop desktop buttons; unused public Docker images removed and syslog trimmed (6→18 GB free) |
| 2026-11-26 | bag-replay.md (Lichtblick/RViz replay; bridge `min_qos_depth:=10`); bags backed up to a USB drive |
| 2026-11-26 | `docker exec` one-liner for a container shell from a host terminal |
| 2026-11-28 | Nav2 (Smac, RPP, MPPI, AMCL, collision monitor) in the container |
| 2026-12-02 | Robot hotspot priority back to −10 (home Wi-Fi first); CycloneDDS multicast on the hotspot explained; built-in Ethernet port notes |
| 2026-12-02 | CycloneDDS `AllowMulticast spdp` applied: robot `~/.bashrc` (backup `.bashrc.bak-2026-12-02`) + `robot-link.sh`; two-links-up discovery note |
| 2026-12-02 | Networking moved to `networking.md`; travel router set up (robot `192.168.8.121`, `a1-router`) |
| 2026-12-04 | Host venv `~/Projects/a1/venvs/eval` (numpy, matplotlib, pandas, Jupyter kernel) for the eval notebook |
| 2026-12-05 | Report build: TeX Live packages on the host for `paper/` (IEEEtran) |
