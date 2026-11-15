# a1-robotics-ws

ROS 2 workspace and project hub for a Yahboom ROSMASTER A1 Ackermann robot.
The repo root is a colcon workspace: shared packages live in `src/`, and
individual projects live in `projects/`.

## Platform

| Component | Details |
|---|---|
| Robot | Yahboom ROSMASTER A1 (Ackermann steering, 520 encoder drive motor, steering servo) |
| Compute | NVIDIA Jetson Orin Nano Super 8GB |
| LiDAR | Slamtec RPLIDAR C1 (2D, 360°) |
| Depth camera | Nuwa-HP60C (structured light, RGB-D) on pan-tilt mount |
| IMU | 9-axis, on Yahboom ROS expansion board |
| ROS | ROS 2 Humble (robot: Yahboom image; dev PC: Docker on Ubuntu 24.04) |

See [docs/hardware.md](docs/hardware.md) for details.

## Layout

```
src/        shared ROS 2 packages (colcon builds from the repo root)
docs/       platform-wide docs: dev environment, hardware, calibration
projects/   one folder per project, each with its own plan, logs, results
```

## Projects

| Project | Status | Summary |
|---|---|---|
| [slam-comparison](projects/slam-comparison/plan.md) | Active | Lidar vs RGB-D vs fused SLAM on the A1 (grad course project) |

## Getting started

Setup is documented in [docs/dev-env.md](docs/dev-env.md). Useful links (Yahboom tutorials,
ROS 2 docs, REPs) are collected in [docs/references.md](docs/references.md).

```bash
# inside the Humble dev container, from the repo root
colcon build --symlink-install
source install/setup.bash
```

## Data

Recorded bags are **not** stored in git. They live in `~/Projects/a1/data/` (sibling of this repo) and are
referenced by name in each project's `run_log.md`.
