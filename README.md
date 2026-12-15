# What does each sensor buy? Lidar, RGB-D and fused SLAM on a small Ackermann robot

A ROS 2 workspace for a Yahboom ROSMASTER A1, a small car-like robot with a 2D lidar, a depth
camera and a Jetson Orin Nano. Its main project compares four SLAM setups on the same recorded
drives, then lets the robot drive itself to see whether the difference matters.

https://github.com/user-attachments/assets/b304b001-7fe9-4a6b-80c4-7c85273dbf34

*The robot builds its map from scratch while Nav2 drives it through seven waypoints (4× speed).
Inset: phone video. Main view: the live map, costmaps, lidar scan and plan in Lichtblick.*

**Short answer:** the lidar gives the accuracy, and the camera sees the obstacles the lidar misses.
Using both avoided every low tower in the navigation trials, where lidar alone hit five, but the
robot took 1.7–1.9 times as long.

## Results

Four configurations process the same sensor recordings with the same wheel/IMU odometry, so only the
SLAM package and its sensors change. Position error is measured against marks surveyed on a tiled
floor, which can be read to about 2 cm.

| Configuration | Room loop | Room + hallway | Towers mapped (of 7) |
|---|---|---|---|
| Wheel/IMU odometry only | 18.3 cm | 25.9 cm | – |
| **A** slam_toolbox, lidar | 2.4 cm | 7.0 cm | 2 |
| **B** RTAB-Map, lidar | 2.5 cm | 3.9 cm | 2 |
| **C** RTAB-Map, RGB-D camera | 101 cm | 312 cm | 5 |
| **D** RTAB-Map, lidar + camera | 2.4 cm | 3.9 cm | 4 |

*Waypoint RMS error, mean of three drives per route. The towers are 3.5–24.5 cm tall; the lidar scans at 17 cm.*

![Final maps and driven paths for the four configurations](projects/slam-comparison/paper/figures/f4_maps.png)

*Maps and estimated paths from one room-and-hallway drive. A, B and D agree; camera-only C loses
track in the turns.*

### Does it matter when the robot drives itself?

B and D then ran live on the robot with Nav2, on a course with low towers in the way. Each made two runs.

| | Goals reached | Towers hit | Time per run |
|---|---|---|---|
| **B** lidar only | 8 of 8 | 5 | 89–95 s |
| **D** lidar + camera | 8 of 8 | 0 | 154–184 s |

https://github.com/user-attachments/assets/8ad9da86-dd11-4fb2-9bfc-05897c45f87a

*First run of each (2× speed). B cannot see towers below its lidar's scan plane and drives into
them; D's depth camera marks them, and the planner goes around.*

![Costmaps from the navigation trials, with the plan and the driven path](projects/slam-comparison/paper/figures/f8_nav_costmaps.png)

*The lidar-only costmap shows only the towers that reach its scan plane, and the plan runs through
the rest. With the camera, the whole row is marked and the robot goes around.*

Follow-up runs with low barriers were harder for D. It could see a barrier but not always
*remember* it: the costmap's clearing and recovery steps erased obstacles that the forward-facing
camera could no longer see. That is the part I would work on next.

**The full write-up, with methods and limitations: [report (PDF, 9 pages)](projects/slam-comparison/report.pdf).**
Its LaTeX source is in [`projects/slam-comparison/paper`](projects/slam-comparison/paper).

## Watch it drive

One full run in real time (2 min 13 s): the robot starts with no map, builds it with RTAB-Map
(lidar + depth camera, configuration D) and drives a seven-waypoint route with Nav2 around block
obstacles. On the right: commanded and measured speed, the camera picture, and the depth picture.

https://github.com/user-attachments/assets/687d0b0b-4007-436a-acfc-778e8ed488ef

*Recorded in December 2026, after the trials above, with a slightly wider planner turning radius
(0.42 m instead of 0.35 m) to match how the robot actually turns at speed.*

## How it works

![System diagram: sensors, EKF, four SLAM configurations, Nav2](projects/slam-comparison/paper/figures/f2_system.png)

- **Record once, replay many times.** Each drive is one ROS 2 bag, replayed through all four configurations.
- **Ground truth without motion capture.** Surveyed floor marks, a pointer under the bumper, and laser-measured room dimensions.
- **Calibration and odometry first.** Camera and lidar mounting corrected, IMU axes fixed, and the vendor's EKF setup repaired.
- **Car-like navigation.** Nav2 with the Smac Hybrid-A* planner and Regulated Pure Pursuit, because the robot cannot turn in place.

## Try it without a robot

You need Linux with Docker and VS Code. `.devcontainer/setup-host.sh` installs Docker on Ubuntu and
builds the image; then choose "Dev Containers: Reopen in Container". Inside the container:

```bash
colcon build --symlink-install
source install/setup.bash

# Nav2 on a saved map, with a simulated A1 that has the real robot's steering limits
ros2 launch a1_nav sim.launch.py \
    map:=/ws/projects/slam-comparison/results/A/L01_A1.yaml \
    x:=-1.94 y:=-0.38 yaw:=0.0 stack:=hybrid

# In a second terminal (source install/setup.bash again): send a goal as x,y,yaw
ros2 run a1_nav send_goals.py -0.9,-0.38,0.0
```

The recorded bags are too large for git, so the SLAM replays cannot be rerun from this repo alone.
The configurations, evaluation scripts, ground-truth measurements and run log are all here.

## Hardware

![The robot, front and rear: lidar on top, RGB-D camera at the front, Jetson under the lidar](projects/slam-comparison/paper/figures/f1_robot.png)

| Part | Details |
|---|---|
| Robot | Yahboom ROSMASTER A1, Ackermann steering, 19.35 cm wheelbase |
| Computer | NVIDIA Jetson Orin Nano Super, 8 GB |
| Lidar | Slamtec RPLIDAR C1, 2D, 360°, 10 Hz |
| Depth camera | Angstrong Nuwa-HP60C, RGB-D, 640 × 480 at about 24 Hz |
| Software | ROS 2 Humble, on the robot and in the dev container |

## Find your way around

| Path | What is there |
|---|---|
| [`src/a1_slam`](src/a1_slam) | Parameter files for the four SLAM configurations |
| [`src/a1_nav`](src/a1_nav) | Nav2 configuration, launch files, behaviour trees and the simulated robot |
| [`projects/slam-comparison`](projects/slam-comparison) | The study: [evaluation scripts](projects/slam-comparison/eval), [ground truth](projects/slam-comparison/ground_truth), [run log](projects/slam-comparison/run_log.md), [decisions](projects/slam-comparison/decisions.md), report |
| [`docs`](docs) | [Calibration](docs/calibration.md), [odometry tests](docs/odometry-tests.md), [navigation](docs/navigation.md), [hardware](docs/hardware.md), [environment setup](docs/dev-env.md) |
| [`robot`](robot) | Scripts and settings that run on the robot |

## About

Built by Daniel Licht, fall 2026.

**Use of AI:** Claude (Anthropic) set up the Docker and network infrastructure, configured parts of
Nav2 under my direction, wrote evaluation and figure scripts to my specification, and helped draft the
report and this page. The robot bring-up, calibration, odometry, SLAM configuration and tuning, data
collection and evaluation design are my own work. Later, in December 2026, Claude also set the planner's
turning radius from logged runs and edited the project videos from my recordings.

Code is under the [MIT License](LICENSE).
