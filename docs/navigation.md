# Navigation (Nav2)

Status: **Nav2 config and launch ready in `src/a1_nav`, tested in simulation, on bag
replay and on the robot (navigation trials 2026-12-04).** Order: baseline, then car-aware stack; advanced planners
are a stretch goal (see `projects/slam-comparison/decisions.md`, 2026-11-28).

- [Milestones](#milestones) · [Running it](#running-it) · [The stacks](#the-stacks-algorithms-io-limits)
  · [Obstacle sensing](#obstacle-sensing) · [Simulation results](#simulation-results-2026-11-28)
  · [Before the first robot run](#before-the-first-robot-run)

## Vehicle constraints
| Constraint | Value | Source |
|---|---|---|
| Min turning radius, rear-axle centre | **left 0.300 m, right 0.208 m** | Floor full-lock circles, [odometry-tests.md](odometry-tests.md) |
| Planner turning radius | **0.42 m** (0.35 until 2026-12-14) | Smac takes one radius, at the robot frame origin (mid-wheelbase). Full lock on the floor: left √(0.300² + 0.097²) = 0.315 m. Driven at 0.2 m/s under Nav2 (NAV_VID_1, lidar odometry, tightest 2%): **left 0.39 m, right 0.34 m**; 0.42 = left + margin. Right turns can't use their tighter radius |
| Steering limits (reported) | **+35° left, −45° right** | Wheels-up sweep below; the floor gives ~33° / ~43° achieved |
| Wheelbase | 0.1935 m geometric; 0.21 m effective for odometry | odometry-tests.md |
| Rotation in place | **Impossible** (`v = 0` ignores `ω`) | Sweep below; disable Spin recovery and rotate-to-heading |
| Footprint | See below | Tape, 2026-11-28 |
| Speed limits | **0.20 m/s forward, 0.10 m/s reverse** (starting values) | = full / half stick in the joystick's low gear, the speed of the good 11-21 bags; brownout risk at higher load |
| Acceleration limits | TODO | |

### Footprint
Frame: `base_footprint` (x forward, y left). **Its origin is mid-wheelbase**, not the rear
axle: the URDF puts the rear axle at x = −0.097 and the front at +0.097.

| Point | From rear axle | x / y in `base_footprint` |
|---|---|---|
| Front bumper | +24.5 cm | x = +0.148 (+0.150 used: steered tyres reach ~+0.15) |
| Rear of frame / rear tyre edge | −3.0 / −3.35 cm | x = −0.127 / −0.131 |
| Cord loops (body width 12.5 cm, not past the tyres) | −9.0 cm | x = −0.187, y = ±0.0625 |
| Tyre outer edges | | y = ±0.100 (±0.110 used: steered tyre corners swing out about 1 cm; pivots at y = ±0.055, wheel 3.2 cm outboard) |
| Frame width | | 12.5 cm (+8 mm at the charging port), inside the tyres |

```yaml
footprint: "[[0.150, 0.110], [0.150, -0.110], [-0.131, -0.110], [-0.187, -0.065], [-0.187, 0.065], [-0.131, 0.110]]"
```
Convex: a rectangle over the tyres with a chamfered tail that covers the cord loops (so
reversing doesn't snag them). No padding included; set `footprint_padding` separately.

## `cmd_vel` → steering (wheels-up sweep, 2026-11-28)
Script: `robot/tests/steer_map.py` (chassis driver only; holds each (v, ω) for 1.5 s and averages
the last 0.5 s of `/vel_raw`). Battery 12.5 V.

- The driver passes `angular.z` straight to the board (`set_car_motion`). The **firmware uses
  a bicycle model**: δ = atan(ω·L/v) with **L ≈ 0.19 m**. The reported δ matches that within
  1–2°, in integer degrees.
- **Hard clamp at +35° / −45°**, so curvature commands beyond the lock saturate silently and
  asymmetrically.
- **Reverse is handled correctly**: +ω while reversing steers right (REP 103 yaw rate).
- **`v = 0`, `ω ≠ 0`: no steering response.**
- Firmware L ≈ 0.19 but effective L ≈ 0.21 on the floor (the wheels achieve ~2° less than
  reported), so the **robot turns ~10% less than commanded** in the linear range. Closed-loop
  path tracking absorbs this; an open-loop model (MPPI) should use the effective value.
- Reported wheel speed tracks the command (free-spinning; at saturation it reads a bit high).

| v (m/s) | ω (rad/s) | δ reported | δ bicycle, L = 0.1935 |
|---|---|---|---|
| 0.10 | ±0.2 | ±21° | ±21.2° |
| 0.10 | +0.4 / −0.4 | +35° (clamp) / −37° | ±37.7° |
| 0.20 | ±0.2 | ±10° | ±11.0° |
| 0.20 | ±0.7 | ±34° | ±34.1° |
| 0.20 | −1.0 | −44° | −44.1° |
| any | larger ω | +35° / −45° | — |

## Planned stack (car-aware, as of 2026-11-28 planning)
- Planner: Smac Hybrid-A\* (`minimum_turning_radius: 0.35`, 0.42 since 2026-12-14; Dubins first, then Reeds-Shepp with a reverse penalty).
  Smac State Lattice as a second option (generate primitives for 0.30 m; the installed
  samples are only 0.5 m and 1 m at 5 cm).
- Controller: Regulated Pure Pursuit (`allow_reversing`, no rotate-to-heading); MPPI
  Ackermann as the alternative.
- Installed on the robot (Humble 1.1.18): Smac 2D/Hybrid/Lattice, RPP, MPPI, DWB, collision
  monitor, waypoint follower. **TEB is not** (only in Yahboom's Kilted container), so the
  factory `navigation_teb_launch.py` won't run as-is. **Smac `debug_visualizations`
  (search expansions) is not in 1.1.18.**

## Milestones
| | Scope | Status |
|---|---|---|
| **M1** | Baseline: NavFn + RPP forward-only, AMCL on a saved map, lidar costmaps | **Dropped 2026-11-30** (not car-aware; kept in the repo as the naive example). Sim: 6/6 positions, headings ignored. Robot (11-29): stalls at full right lock, then gets lost |
| **M2** | Car-aware: Smac Hybrid-A\* (Reeds-Shepp) + RPP with reversing | Sim: 5/6 (fails in the tightest corner). Robot (11-29): **works** with live slam_toolbox, 5 min multi-room, no stalls |
| **M3** | MPPI Ackermann alternative; config-matched obstacle sensing (depth layer); `localization:=external` for the SLAM configs | Sim: MPPI 6/6. Depth layer verified on the T01 bag. Robot: TODO |

## Running it
Package `src/a1_nav` (config, launch, behaviour trees; no compiled code). Build once:
`colcon build --packages-select a1_nav --symlink-install`, then `source install/setup.bash`.

```bash
# On the robot (or with bag replay), AMCL on a saved map (scaffolding):
ros2 launch a1_nav nav.launch.py stack:=hybrid sensors:=lidar localization:=amcl \
    map:=/ws/projects/slam-comparison/results/A/L01_A1.yaml
# With a SLAM node in localization mode already publishing /map and map->odom:
ros2 launch a1_nav nav.launch.py stack:=mppi sensors:=both localization:=external
```

| Argument | Values | Default |
|---|---|---|
| `stack` | `baseline` (M1), `hybrid` (M2), `mppi` (M3) | `hybrid` |
| `sensors` | `lidar` (A, B), `depth` (C), `both` (D) | `lidar` |
| `localization` | `amcl` (needs `map:=`), `external` | `amcl` |
| `initial_pose` | `"x,y,yaw"` for AMCL; empty = set it with RViz's 2D Pose Estimate | empty |
| `extra_params` | overlay YAMLs loaded last, comma-separated (`config/` names or paths): `mppi_lite.yaml`, `mppi_visualize.yaml` | empty |
| `use_sim_time` | `true` for bag replay | `false` |

Parameters load in layers: `config/nav2_common.yaml`, then `stack_<stack>.yaml`, then
`sensors_<sensors>.yaml`, then any `extra_params`; a later file overrides an earlier one. Goals: RViz "Nav2 Goal",
or `ros2 run a1_nav send_goals.py x,y,yaw [x,y,yaw ...]` (prints the result and time per goal).
Watch in RViz with `/opt/ros/humble/share/nav2_bringup/rviz/nav2_default_view.rviz`.

**Simulation without the robot:** `ros2 launch a1_nav sim.launch.py map:=<map.yaml> x:= y:= yaw:= stack:=hybrid`
starts `scripts/fake_a1.py`, a kinematic stand-in that reproduces the measured chassis:
the firmware's bicycle model (L 0.19 m, clamp +35/−45°, `v = 0` ignores ω), the ~10% turn
shortfall (L_eff 0.21 m), no command timeout, a ray-cast 720-beam `/scan` from the map, and
optional odometry noise. It counts footprint collisions with the map and publishes the true
pose on `/fake_a1/ground_truth`. It has no depth camera and no dynamics (instant speed changes, no slip).

**Map loading gotcha (handled in the launch file):** our saved maps store unknown cells as
grey 205 (occupancy p = 0.196) but their YAMLs say `free_thresh: 0.25`, so `map_server` loads
**every unknown cell as free** (measured on L01: 20,983 cells) and the planner can route
through unexplored space. `nav.launch.py` loads a temporary copy with `free_thresh: 0.19` and
logs that it did; the map files themselves are unchanged.

**Safety:** Nav2 publishes `/cmd_vel`. Don't run a joystick node that publishes `/cmd_vel`
at the same time. The velocity smoother sends zero after 0.5 s without commands, but the board
itself has no timeout (2026-11-21 incident): if the Jetson or Nav2 dies mid-command, the robot
keeps going. Keep a hand on the power switch until a watchdog exists.

## The stacks: algorithms, I/O, limits
All stacks share the behaviour tree, costmaps, footprint, speed limits and recoveries.

**Behaviour tree** (`behavior_trees/navigate_to_pose_car.xml`): Nav2's standard tree, replanning
at 1 Hz, with the **Spin recovery removed** (impossible on this robot). Recoveries: clear
costmaps, wait 3 s, back up 0.2 m. *Tried and rejected:* replanning only when the path is
blocked. A car that arrived off-heading then sat at the goal until timeout, because nothing
produced a correction path. The goal checker is **not stateful**: position (0.15 m) and heading
must hold at the same time, otherwise a correction manoeuvre that drives away from the goal
could "succeed" on heading alone.

**Velocity smoother:** limits 0.20 m/s forward, 0.10 m/s reverse; acceleration 0.4 / −0.6 m/s²
(**starting values, not measured**). `scale_velocities: true` scales v and ω together when a
limit bites, so the commanded **curvature is preserved** (clipping ω alone would straighten
the arc). Example: RPP asks −0.2 m/s in reverse and the smoother sends −0.1 m/s with half the ω.

### Baseline (M1): NavFn + Regulated Pure Pursuit, forward only
- **NavFn** (Dijkstra on the costmap grid). In: global costmap, start, goal. Out: a path of
  grid positions. It knows nothing about heading or turning radius, so the path can contain
  corners and spins the car can't drive, and it ignores the goal heading.
- **Regulated Pure Pursuit (RPP).** In: path, robot pose, local costmap. Out: (v, ω). Each
  cycle it picks a "carrot" on the path at the lookahead distance (0.25–0.7 m, scaled with
  speed), and steers on the arc through it: curvature κ = 2y / L² (y = carrot's sideways offset,
  L = its distance), ω = v·κ. It slows down on tight arcs (radius < 0.6 m: v scaled by r/0.6,
  which works out to a constant ω = 0.2/0.6 = 0.33 rad/s), near the goal, and stops when a
  collision is predicted within 1.5 s.
- **Limits:** tight NavFn corners become wide loops (U-turns at ~0.35 m radius in the sim). The
  goal heading is not checked (`yaw_goal_tolerance` 2π): the baseline only reaches positions.

### Car-aware (M2): Smac Hybrid-A\* + RPP with reversing
- **Smac Hybrid-A\*.** In: global costmap, footprint, start pose, goal pose. Out: a path of
  poses that a car can drive. It searches over (x, y, heading in 72 bins of 5°) by expanding
  short motion primitives: straight, and arcs at the minimum turning radius 0.35 m, forward and
  (Reeds-Shepp) reverse. Costs: path length; ×2 for reversing (`reverse_penalty`); ×1.2 for
  turning; a cost-map term that keeps it away from walls. The heuristic is the larger of a
  Reeds-Shepp distance (ignores obstacles) and a 2D grid distance (ignores kinematics). Near
  the goal it tries to connect with an analytic Reeds-Shepp curve. Collision checks use the
  real footprint polygon at each heading. A smoother then rounds the result. Planning time on
  these maps in the container: well under 1 s; capped at 3 s for the Jetson.
- **RPP with `allow_reversing`.** As above, plus: it finds cusps (direction changes) in the path,
  shortens the lookahead so the carrot stops at the cusp, and drives backward whenever the
  carrot is behind the robot. `use_rotate_to_heading` must be `false` (Humble defaults it to
  `true` and then silently turns reversing off).
- **Limits (seen in the sim):** pure pursuit cuts the final curve, because once the goal is within
  the lookahead it steers at the end *point* and not the end heading: arrivals were 13–29°
  off, so `yaw_goal_tolerance` is 0.5 rad (29°) for this stack. With a cusp right at the
  robot's position, RPP can chatter forward/back with zero steering (the carrot flips sides);
  this caused the one failure (goal 6, a tight corner).

### MPPI alternative (M3): Smac Hybrid-A\* + MPPI (Ackermann)
- **MPPI (Model Predictive Path Integral).** In: path, robot pose and speed, local costmap.
  Out: (v, ω). Each cycle (20 Hz) it samples 1000 noisy control sequences over a 2.8 s horizon,
  simulates each with an Ackermann model (any sample tighter than r = 0.35 m is rejected), scores
  every rollout with weighted critics, and sends the softmax-weighted average of the first
  control. Critics: stay in limits; costmap cost incl. footprint collisions; distance to goal;
  goal heading; stay on and aligned with the path; prefer forward.
- **Humble-specific settings that matter:** `enforce_path_inversion: true` treats each cusp as an
  intermediate goal; `PathAngleCritic.forward_preference: false` stops it penalising the planned
  reverse segments. Without these two, MPPI stalled near cusps (1/6 goals).
- **Limits:** slower than RPP here (17–83 s per goal vs 9–29 s) and much heavier on CPU:
  check the Jetson load before trusting results. The rollout model is ideal; the real robot
  turns ~10% less than commanded, and the 0.35 m radius is the margin for that. It has **no
  minimum speed**: near goals and cusps it may command speeds the A1 doesn't move at.
- **Overlays:** `mppi_lite.yaml` (500 samples, 2.0 s horizon) if the Jetson misses the 20 Hz
  loop; `mppi_visualize.yaml` publishes the rollouts (`/trajectories`) and the tracked path
  segment for RViz.

## Obstacle sensing
`sensors_*.yaml` set the costmap layers. Lidar and depth are **separate layers on purpose**:
in one shared layer, the lidar's clearing rays pass over a low obstacle (the lidar is 17 cm up)
and erase the cells the depth camera just marked. With separate layers the costmap takes the
maximum, so each sensor only clears its own marks.

- **Lidar layer:** `/scan`, marks up to 2.5 m, clears up to 3 m (no-return beams clear too).
- **Depth layer:** `rtabmap_util/point_cloud_xyz` turns `depth0/image_raw` into a cloud
  (every 4th pixel, 2 cm voxels, 0.15–2.5 m) on `/a1_nav/depth_cloud`; points between 3 and
  35 cm above the floor mark, up to 2 m. **Needs the calibrated camera pose:** the bags have
  `base_link → camera_link` with zero pitch while the camera points ~8.5–11° down, which puts
  the floor 1 m ahead at ~17 cm and marks it as an obstacle.

**Bag check (T01, `TOWERS_A`, 2026-11-28):** replayed with the camera pitch replaced by an
approximate 0.17 rad (via `tf_filter_relay.py`, see [bag-replay.md](bag-replay.md)). The depth
layer marked the whole row of six towers (7–26 cm); the lidar layer only the tallest end of the
row; `both` kept the full row (the lidar did not clear the depth marks). No floor false positives
at that pitch. The cloud ran at the camera rate (~23 Hz) in the container.

## Simulation results (2026-11-28)
Fake A1 on map `results/A/L01_A1.yaml`, AMCL with 2% odometry noise, start (−1.94, −0.38, 0),
six goals in a row around the partitioned test area, including a tight corner (goal 6) and
heading reversals. Position errors are true errors (AMCL error included).

| Stack | Goals reached | Time per goal | Final heading error | Collisions |
|---|---|---|---|---|
| baseline | 6/6 (position only) | 8–43 s | up to 159° (not checked) | 0 |
| hybrid (RPP) | 5/6; goal 6 timed out (cusp chatter) | 9–29 s | 13–29° | 0 |
| mppi | 6/6 | 17–83 s | 5–20° | 0 |

These are sanity checks of the configs, not results: a kinematic model, no dynamics, one map.

## Robot runs (2026-11-29)
First Nav2 runs on the robot. Map `~/maps/nav_test_1` (slam_toolbox, multi-room, about
21 × 16 m; copy in `data/maps/`). Bags in `data/bags/`.

| Bag | Setup | Result |
|---|---|---|
| `LOC_1_20261129_1424` | M1 + AMCL, joystick driving (localization test) | AMCL lost; **`/odom` yaw jumped ±40° (453 jumps)**: the EKF fused two disagreeing absolute yaws |
| `NAV_1_20261129_1438` | M1 + AMCL, EKF fixed | Fine for about 60 s (scan-to-map 92% within 10 cm), then **stalled 15 s at full right lock** (wheels 0.08 m/s, gyro ≈ 0); odometry counted ~1 m that didn't happen → lost (10%) |
| `NAV_1_20261129_1455` | **M2 + live slam_toolbox** (`localization:=external`) | **Works.** 5 min across rooms; no sustained stalls; map → odom corrections ≤ 0.26 m. Reversed 37% of moving time; many small steering corrections |

**Problems found and fixed:**
- *EKF yaw* (robot): `ekf_A1.yaml` fused absolute yaw from both `/odom_raw` and the IMU.
  Now wheel odometry gives forward speed only: `docs/patches/robot_localization-ekf-a1-imu-yaw.patch`.
- *Joystick fights Nav2*: Robot Bringup (Yahboom's `laser_bringup_launch.py`) starts
  `joy_node` + `yahboom_joy_A1`, which publish `/cmd_vel` all the time (0.02 m/s here, which the
  A1 ignores: it only steers). Fixed with `twist_mux` (below).
- *Full right lock at crawl speed stalls* (−45°: front wheels scrub; left lock +35° is fine).
  Plain pure pursuit (M1) asks for it on tight corners; Hybrid-A\* (M2) plans ≥ 0.35 m radius.
- *Minimum speed*: the A1 doesn't move at 0.02 m/s; RPP minimums are 0.08 m/s.
- *AMCL* `alpha1` back to 0.2 once the EKF was fixed.
- Robot extrinsics patch (camera fixed joint, lidar yaw 178.55°) applied before these runs
  (`docs/patches/yahboom-a1-extrinsics.patch`).

**Open:** reverse_penalty 2.0 still gives a lot of reversing (raise to ~4?); small steering
oscillations (RPP lookahead); M2 + AMCL on the static map not retried; `/odom` only reaches
~16 Hz with Nav2 + RViz on the Jetson (move RViz to the PC: needs the DDS link).

### Robot bring-up sequence for a Nav2 run
After the Robot Bringup button (wait ~15 s), each in its own robot terminal:
```bash
# 1. check that twist_mux owns /cmd_vel (Robot Bringup starts it in its "Mux" window)
ros2 topic info /cmd_vel -v | grep "Node name"     # twist_mux + driver_node only
# 2. SLAM (fresh map from where the robot stands)
ros2 launch slam_toolbox online_async_launch.py slam_params_file:=$HOME/a1-robotics-ws/src/a1_slam/config/A_slam_toolbox.yaml
# 3. Nav2
source ~/a1-robotics-ws/install/setup.bash
ros2 launch a1_nav nav.launch.py stack:=hybrid sensors:=lidar localization:=external
# 4. RViz (Nav2 Goal: the arrow is the final heading)
rviz2 -d /opt/ros/humble/share/nav2_bringup/rviz/nav2_default_view.rviz
# 5. bag
cd ~/bags && ros2 bag record -o NAV_$(date +%Y%m%d_%H%M) /scan /tf /tf_static /odom /odom_raw \
  /vel_raw /imu/data /imu/data_raw /amcl_pose /particle_cloud /map /initialpose /cmd_vel \
  /cmd_vel_nav /plan /local_plan /goal_pose /joint_states
```
**Manual override: R2 on the controller.** It toggles Yahboom's joystick control: ON, the
joystick wins over Nav2 at once (centred sticks = stop; cancel the goal too); OFF, Nav2
drives again. Who drives is decided by `twist_mux` (`robot/config/twist_mux.yaml`):
joystick `/cmd_vel_joy` (priority 100) over Nav2 `/cmd_vel_auto` (priority 10), output
`/cmd_vel`. Needs `docs/patches/yahboom-joy-cmd-vel-joy.patch` on the robot.

**B1 (RTAB-Map ICP) instead of slam_toolbox in step 2** (first run 2026-12-01, working): two
terminals, then Nav2 unchanged (`localization:=external`). `use_sim_time:=false` because the
config is set up for bag replay. rtabmap's `/map` is reliable + transient-local, and map → odom
resolves through map → icp_odom → odom. Its map grows only as the robot moves.
```bash
ros2 run rtabmap_odom icp_odometry --ros-args --params-file ~/a1-robotics-ws/src/a1_slam/config/B1_rtabmap_icp.yaml -p use_sim_time:=false -r odom:=icp_odom
mkdir -p /data/rtabmap && ros2 run rtabmap_slam rtabmap -d --ros-args --params-file ~/a1-robotics-ws/src/a1_slam/config/B1_rtabmap_icp.yaml -p use_sim_time:=false -p database_path:=/data/rtabmap/LIVE_B1_$(date +%Y%m%d_%H%M).db -r odom:=icp_odom
```
For a bag, add `/icp_odom /odom_info` to step 5. No camera image views in RViz while the robot
is on its hotspot (CycloneDDS multicast throttles the camera; see run_log 2026-12-01).

For AMCL on a saved map instead of 2: `localization:=amcl map:=$HOME/maps/nav_test_1.yaml`, then
set the 2D Pose Estimate. Shutdown: bag, Nav2, SLAM, then Robot Stop.

## SLAM-comparison nav trials: B1 vs D (from 2026-12-04)
Protocol: `projects/slam-comparison/ground_truth/protocol.md`, sheet `projects/slam-comparison/ground_truth/nav_sheet.pdf`.
M2 stack (`stack:=hybrid`), live SLAM started fresh with the robot **parked on S**, goals sent as
course marks. Route S → H1 (pass-through) → H2 → W3 → S: `send_goals.py --marks H1:-90 H2:-90 W3:-90 S:0 --wait --pass-through H1`. H1 is there because D maps only 3 m and H2 (3.2 m from S) may be off its map at the start (Nav2 rejects goals outside the map). `--wait` holds the robot at each goal until Enter (tape reading) (headings as driven
on R-A/R-B: −90° = facing a quarter turn right of S's heading; the planner makes the 3-point turn
after H2 itself, `allow_reversing`). The map frame starts at the odometry origin, not at S, so
`--marks` reads the robot's map pose at launch and converts each mark; it prints the start pose and
the goals (copy that output into the run log).

Per run (robot terminals, after Robot Bringup):
```bash
# 0. checks: clock (no RTC: after a reboot without NTP it starts at 1970) and camera
date
ros2 topic hz /ascamera_hp60c/camera_publisher/rgb0/image   # ~24 Hz; 0 Hz or "not published" = camera
#    driver stalled (Camera window: Ctrl-C, relaunch) or the camera dropped off USB (not in lsusb:
#    reseat the cable / power cycle). Without it D's rtabmap never starts: no map frame, Nav2 waits
# SLAM, B1 (as in the bring-up sequence above), or D: same two nodes with the D params + camera remaps
CAM=/ascamera_hp60c/camera_publisher
P=~/a1-robotics-ws/src/a1_slam/config/D_rtabmap_icp_rgbd.yaml
ros2 run rtabmap_odom icp_odometry --ros-args --params-file $P -p use_sim_time:=false -r odom:=icp_odom
ros2 run rtabmap_slam rtabmap -d --ros-args --params-file $P -p use_sim_time:=false \
  -p database_path:=/data/rtabmap/NAV_D_$(date +%Y%m%d_%H%M).db -r odom:=icp_odom \
  -r rgb/image:=$CAM/rgb0/image -r rgb/camera_info:=$CAM/rgb0/camera_info -r depth/image:=$CAM/depth0/image_raw
# Nav2: sensors:=lidar for B1, sensors:=both for D
ros2 launch a1_nav nav.launch.py stack:=hybrid sensors:=both localization:=external
# Jetson load
tegrastats --interval 1000 --logfile ~/bags/<bag name>_tegra.log
# bag (no camera images: Jetson load; the trial metrics come from the live poses)
cd ~/bags && ros2 bag record -o NAV_<B1|D>_$(date +%Y%m%d_%H%M) /scan /tf /tf_static /odom /odom_raw \
  /vel_raw /imu/data /map /icp_odom /odom_info /info /cmd_vel /cmd_vel_nav /cmd_vel_auto /cmd_vel_joy \
  /plan /local_plan /goal_pose /rosout /local_costmap/costmap /global_costmap/costmap
# goals (robot on S, SLAM + Nav2 up)
ros2 run a1_nav send_goals.py --marks H1:-90 H2:-90 W3:-90 S:0 --wait --pass-through H1
```
**Shakedown NAV_D_0 (2026-12-04 20:46, D):** H1 reached; H2 failed 3× with "Goal pose is out of costmap!"
(the global costmap was sized to D's live map, which didn't reach H2 yet; the slow reverse was the
recovery between attempts), and the controller missed its 20 Hz rate 126 times. Changed for all trials
(`nav2_common.yaml`): global costmap = rolling 10 × 10 m window around the robot (static layer copies the
map in; unknown stays plannable), controller 10 Hz.
**Shakedowns NAV_D_0b (20:54) and NAV_D_0c (21:04), D:** 0b ran with the Remmina remote desktop open
(gnome-remote-desktop ~60 % CPU on the Jetson: 312 missed controller loops, phantom "collision ahead",
"start in lethal space"); run the robot over plain ssh from now on, long-running nodes detached with
`setsid nohup` (an ssh drop must not kill the driver or Nav2: the board has no command timeout).
0c: H1, H2 (14 cm short) and S (11 cm short) reached; W3 failed at the hallway doorway (28 "collision
ahead", controller patience exceeded; a shadow on the floor there) with 16 map -> odom "extrapolation
into the future" errors. Changed: `transform_tolerance` 0.5 s in the RPP controller and both costmaps,
and the bag now records both costmaps (to tell real from phantom obstacles).
**NAV_D_3 (22:10, extra run, 3 low barriers):** 4/4 goals but clipped two barriers and drove through the one
right behind S. Bag + photos: recovery `ClearEntireCostmap` erased barrier marks beside the robot that the camera
could not re-see, and the 2D depth layer's clearing rays to taller things behind a low barrier erased the barrier
itself. Changed after the trials: depth layer = `VoxelLayer` (3D clearing; `sensors_both/depth.yaml`), BT clears =
`ClearCostmapExceptRegion` 1.5 m (keeps marks near the robot). Re-run D on the same layout to verify.
**NAV_D_4 (22:32, VoxelLayer):** phantom marks at the robot's nose from the start (3D clearing never removes
low depth noise: the rays pass above it), "collision ahead" ×53, H1 and H2 failed; the back-up recovery reversed
into the barrier behind S (no low-obstacle sensing to the rear). Depth layer back to 2D; the 1.5 m recovery clear stays.

At each goal: tape dx/dy of the pointer from the mark on the sheet, even when Nav2 reports success
(it stops anywhere within 15 cm). D live on the Jetson has not been run before 12-04: check
`ros2 topic hz /icp_odom` (~10 Hz) and controller rate warnings before the first trial.

## M3 robot test (next run, planned 2026-11-30)
Goal: decide between M2 (RPP) and M3 (MPPI) as the one controller for the SLAM trials,
then stop maintaining the other. **Only the controller changes**: same Hybrid-A\* planner
settings, same goals, same sensors (`lidar`), same live slam_toolbox. `reverse_penalty` is a
separate, later change (the planner itself asks for the reversing, see below).

**Checked without the robot:** every MPPI parameter we set exists in Nav2 1.1.18 (the robot's
version; read from the 1.1.18 source), incl. `enforce_path_inversion`, `CostCritic` and
`PathAngleCritic.forward_preference`.

**Before it, on the robot:** sync the merged repo (dev-env.md step 5, rsync), then
`cd ~/a1-robotics-ws && colcon build --packages-select a1_nav --symlink-install`. The rebuild
is needed because new files (overlays, `nav_run_stats.py`) are only linked into `install/` by a build.

**Phase 1: shakedown (M3 only, ~10 min).** Bring-up as in the sequence above, with Nav2 started as
```bash
ros2 launch a1_nav nav.launch.py stack:=mppi sensors:=lidar localization:=external
```
plus, in another robot terminal, `tegrastats --interval 1000 --logfile ~/bags/<bag name>_tegra.log`.
Short goals first (1–2 m, same room), then a three-point-turn goal, then multi-room. Watch for:
- `Control loop missed its desired rate` from controller_server: Jetson too slow → relaunch with
  `extra_params:=mppi_lite.yaml` (500 samples, 2.0 s horizon). Note which one was used.
- creeping: MPPI has no minimum speed; the A1 ignores 0.02 m/s (0.08 m/s works). `nav_run_stats.py` reports the share of commands under 0.06 m/s.
- cusps: it should stop, switch direction, and go on (`enforce_path_inversion`).
- To look at the rollouts in RViz on the PC (`/trajectories`), add `mppi_visualize.yaml` for a
  few goals only (CPU + Wi-Fi). Not during the A/B runs.

**Phase 2: A/B tour (M2 vs M3).** Tape a start mark (position + heading). Each run: robot on
the mark, **fresh slam_toolbox** (so the map frame = the start pose and goal coordinates
repeat), then
```bash
ros2 run a1_nav send_goals.py <x,y,yaw> <x,y,yaw> ...   # 4-5 goals picked from phase 1
```
Order M2, M3, M2, M3 if the battery allows (alternating evens out battery sag and SLAM luck).
Same goal list every time; pick goals from phase 1's `/goal_pose` (or the `/plan` end poses).

**Bag topics** (adds `/cmd_vel_auto`, `/cmd_vel_joy`, `/rosout` to the earlier list):
```bash
cd ~/bags && ros2 bag record -o NAV_<M2|M3>_$(date +%Y%m%d_%H%M) /scan /tf /tf_static /odom \
  /odom_raw /vel_raw /imu/data /imu/data_raw /map /cmd_vel /cmd_vel_nav /cmd_vel_auto \
  /cmd_vel_joy /plan /local_plan /goal_pose /joint_states /rosout
```

**Compare** with `ros2 run a1_nav nav_run_stats.py <bags...>` plus `send_goals.py`'s output:
goals reached, time per goal, final heading error; reverse share and direction switches;
steering flips per metre; crawl share; turn stalls; rate warnings; Jetson CPU (tegrastats).
And joystick takeovers (R2), noted by hand. **Pick M3** if it reaches the goals at least as
reliably and steers more smoothly without overloading the Jetson; otherwise stay on M2.

### `nav_run_stats.py` on the 11-29 bags
| | NAV_1_1438 (M1) | NAV_1_1455 (M2) |
|---|---|---|
| moving / distance | 57 s / 5.7 m | 193 s / 27.1 m |
| reverse share (driven) | 8% | 36% |
| planned reverse share | n/a (NavFn paths carry no headings) | 42% |
| direction switches | 2 | 19 |
| steering flips per metre | 1.4 | 3.2 |
| turn stalls | 3, 19.5 s (one of 14 s at full right lock) | 3, 3.5 s (all ≤ 1.5 s) |

The M2 reversing comes from the **planner** (42% of the planned path length is reverse), not
from RPP. So `reverse_penalty` (and the goal headings asked for) is where to cut it: a
planner change, done after the controller choice.

## Done before the first robot runs (2026-11-29)
- ~~MPPI parameters on 1.1.18~~: checked in the source (2026-11-30). `rtabmap_util point_cloud_xyz`
  on the robot: still to check before a `depth`/`both` run.
- ~~Repo on the robot~~: rsync'd to `~/a1-robotics-ws`, `a1_nav` built (2026-11-29).
- Measure acceleration limits; set them in `nav2_common.yaml` (velocity smoother). **Still open.**
- ~~Apply the calibrated camera pose~~ done 2026-11-29 (extrinsics patch).
- ~~Stop the joystick node~~: twist_mux (2026-11-29).
