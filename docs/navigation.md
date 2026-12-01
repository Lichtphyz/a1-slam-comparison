# Navigation (Nav2)

Status: **Nav2 config and launch ready in `src/a1_nav`, tested in simulation and on bag
replay; not yet run on the robot.** Order: baseline, then car-aware stack; advanced planners
are a stretch goal (see `projects/slam-comparison/decisions.md`, 2026-11-28).

- [Milestones](#milestones) · [Running it](#running-it) · [The stacks](#the-stacks-algorithms-io-limits)
  · [Obstacle sensing](#obstacle-sensing) · [Simulation results](#simulation-results-2026-11-28)
  · [Before the first robot run](#before-the-first-robot-run)

## Vehicle constraints
| Constraint | Value | Source |
|---|---|---|
| Min turning radius, rear-axle centre | **left 0.300 m, right 0.208 m** | Floor full-lock circles, [odometry-tests.md](odometry-tests.md) |
| Planner turning radius | **0.35 m** | Smac takes one radius, measured at the robot frame origin (mid-wheelbase): left √(0.300² + 0.097²) = 0.315 m, plus margin. Right turns can't use their tighter radius |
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
- Planner: Smac Hybrid-A\* (`minimum_turning_radius: 0.35`; Dubins first, then Reeds-Shepp with a reverse penalty).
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
| **M3** | MPPI Ackermann alternative; config-matched obstacle sensing (depth layer); `localization:=external` for the SLAM configs | **Parked 2026-11-30**: on the robot it stalls at cusps (see M3 robot test). **M2 is the trial stack.** Depth layer verified on the T01 bag |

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

For AMCL on a saved map instead of 2: `localization:=amcl map:=$HOME/maps/nav_test_1.yaml`, then
set the 2D Pose Estimate. Shutdown: bag, Nav2, SLAM, then Robot Stop.

## M3 robot test (2026-11-30)
Pick the trial controller: M2 (RPP) or M3 (MPPI). The planner, sensors (`lidar`) and live
slam_toolbox are the same in both; keep the winner only.

**Checked without the robot:** every MPPI parameter we set exists in Nav2 1.1.18 (the robot's
version; read from the 1.1.18 source), incl. `enforce_path_inversion`, `CostCritic` and
`PathAngleCritic.forward_preference`.

**On the robot first:** rsync the repo (dev-env.md step 5) and rebuild `a1_nav`. New files are
only linked into `install/` by a build.

**Run:** a few minutes of RViz waypoints in a new area with each stack, one bag per stack
(bring-up sequence above, `stack:=mppi` or `stack:=hybrid`; bag names `NAV_M3_...` / `NAV_M2_...`,
and add `/cmd_vel_auto /cmd_vel_joy /rosout` to the topic list). If controller_server keeps logging
`Control loop missed its desired rate`, relaunch M3 with `extra_params:=mppi_lite.yaml`.
`mppi_visualize.yaml` shows MPPI's rollouts (`/trajectories`) in RViz, at some CPU cost.

**Compare:** how it drove, plus `ros2 run a1_nav nav_run_stats.py <bags...>` (reverse share,
direction switches, steering flips per metre, crawl commands, turn stalls, rate warnings).

### Result (2026-11-30): M2 chosen, M3 parked
Same area (bare floor + carpets, many transitions, one door jamb), live slam_toolbox, RViz goals.

| | `NAV_M2_20261130_1503` | `NAV_M3_20261130_1444` |
|---|---|---|
| distance / duration | 16.8 m / 230 s | 11.5 m / 544 s |
| steering flips per metre | 4.3 | 7.3 |
| commands < 0.06 m/s | 10% | 70% |
| "Failed to make progress" aborts | rare | 7 |
| rate warnings (CPU) | 2 | 8 (CPU was not the problem) |

- **M3 stalls at cusps.** It parks near a forward/reverse switch commanding ~0 m/s: once 0.17 m / 24° from
  the cusp (outside its 0.15 m / 23° inversion tolerance), once right on it (inside the tolerance) for 50 s.
  Likely cause of the second: every 1 Hz replan gives a fresh Hybrid-A\* path that starts with a few-cm
  stub and a new cusp, so MPPI keeps chasing cusps next to itself. Seen by eye as tiny forward/reverse
  nudges that the A1 doesn't execute (moves at 0.01 m/s ~16% of the time, at 0.02 m/s ~50%).
- **M2** drove well, incl. several clean three-point turns, and slowed or stopped for new obstacles.
- **Tried in the sim and reverted** (same 4 goals incl. a 1 m pure reverse; single runs):

  | M3 variant | goals | direction switches | flips/m | cmds < 0.06 m/s |
  |---|---|---|---|---|
  | as committed | 4/4 | 15 | 6.8 | 46% |
  | + `VelocityDeadbandCritic` [0.06, 0, 0] | 3/4 | 8 | 13 | 60% |
  | + that, replanning at 0.2 Hz, inversion tolerances 0.25 m / 0.6 rad | 2/4 | 83 | 29 | 77% |

  The deadband critic is soft: MPPI sends the cost-weighted *average* of its samples, so near a cusp
  fast-forward and fast-reverse samples still average to ~0. Untried: a hard speed floor after the
  controller (raise 0 < |v| < 0.06 to 0.06, keeping curvature), which may turn dithering into
  ±0.06 m/s chatter instead. The fake A1 has no speed dead zone or steering lag, so it can rule
  changes out but not confirm them.

### Steering lag (seen 2026-11-30, both M2 bags)
The planner's turns come out wider than planned and get replanned. The board reports the commanded
steering angle, but the gyro shows ~65% of the commanded curvature while driving, rising toward ~85%
when a command is held 1.5 s. So the steering takes over a second to arrive (slower still when the
robot barely moves: the servo doesn't set well standing still). Odometry is fine: wheel distance and
IMU yaw agree with slam_toolbox within 2–3%. The 11-14 turning circles (held at full lock) didn't
show this. **Open fixes for M2:** planner `minimum_turning_radius` 0.35 → ~0.45 m; RPP
`regulated_linear_scaling_min_radius` 0.6 → ~0.9 (slower in tight curves, so the lag costs less
distance); back-up recovery speed 0.05 → 0.08 m/s (0.05 is near the dead zone). A steering step test
would measure the lag directly.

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
