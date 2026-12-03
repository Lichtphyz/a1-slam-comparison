# SLAM comparison: lidar vs RGB-D vs fused

Graduate course project. About 4 weeks at roughly half-time (~10 focused days).

## Question
How do 2D lidar SLAM, RGB-D visual SLAM, and fused lidar + RGB-D SLAM compare on
a small Ackermann robot in a home environment, and where does fusion help?

## Goals
- Course (ECEN 331): written report (Word or LaTeX), ≤ 10-minute talk in the class
  template, and code on GitHub, all due **2026-12-08**. Outlines, artifacts and
  schedule: [outline.md](outline.md); rubrics: [deliverables.md](deliverables.md).
- **Public repo:** a public repo with a README, figures (trajectory
  overlays, map gallery, results table) and a demo video. A blog post or a cleaned-up
  public repo may come later.
- *Open (draft 2026-11-28):* the framing. Candidates: "what does each sensor buy
  you?" (the question above), or "does better SLAM make the robot better at its job?"
  (once P2 Nav2 works).

## Configurations
| Config | Package | Odometry input | Exteroceptive sensor |
|---|---|---|---|
| A. Lidar baseline | slam_toolbox | wheel/IMU (`/odom`) | Lidar (scan-to-map matching) |
| B. Lidar | RTAB-Map | wheel/IMU (`/odom`) | Lidar (ICP odometry, `/odom` as the guess) |
| C. RGB-D | RTAB-Map | wheel/IMU (`/odom`) | RGB-D (visual odometry, `/odom` as the guess) |
| D. Fused | RTAB-Map | wheel/IMU (`/odom`) | Lidar + RGB-D |

**Hard requirement: every config gets the same odometry input** (the same wheel/IMU
`/odom`, from the same bag or the same EKF re-run). Only the exteroceptive sensor
differs, so the comparison is like for like. If the odometry input changes, it changes for all four.

slam_toolbox (A) is a sanity check on the RTAB-Map lidar configuration.
Record the odometry source for every configuration.

## Method
- Record bags once (MCAP, compressed images, 15 Hz), replay through every configuration offline.
  Depth must be lossless (raw or `compressedDepth` PNG), never JPEG.
- Scenarios: hallway, cluttered room, dim light, glass/mirrors (3–5 runs each).
- Teleop: controller with speed cap and deadman button.

## Ground truth (no motion capture)
- Surveyed floor waypoints (tape + laser distance meter)
- Return-to-start loops
- Map geometry checks against laser-measured room dimensions
- Optional: overhead webcam + AprilTag

## Metrics
*Draft 2026-11-28. Must-have / should-have split and headline table: [deliverables.md](deliverables.md#results-to-report).*
1. Pose error at surveyed waypoints on the final track (sparse ATE after alignment).
2. Map geometry vs tape measurements (per-distance error, scale factor).
3. Robustness on hard bags: tracking survived? correct loop closures? low obstacle mapped?
4. Onboard CPU/memory/real-time factor on the Jetson.
- Start/end drift on return-to-start loops: a quick check while tuning, not a primary
  metric. It can't see scale errors, and a loop closure at the end hides the drift
  along the way.
- With ORB-SLAM3 cut, there is no depth-on/depth-off contrast with the same
  algorithm; the depth question is C vs B and D. State it as a limitation.
- Navigation (now P1): task-level metrics (goal success, collisions, time) per SLAM config.

## Navigation evaluation design (decided 2026-11-28)
- **Localization: each config localizes with its own sensors, live on the Jetson**
  (A: slam_toolbox localization mode; B/C/D: RTAB-Map localization mode on that config's
  own map). C never uses the lidar. Depends on the Jetson having the capacity (check with
  the onboard CPU benchmark); AMCL is only scaffolding for the navigation bring-up.
- **Obstacle sensing matched to the config** (costmap obstacle layers): A/B lidar only,
  C depth only, D both. This answers "what can a robot with only these sensors do?";
  the low-tower course is the key depth-vs-lidar test.
- *Control, if time allows:* the same obstacle sensing (lidar + depth) for every config,
  to separate localization/map quality from obstacle sensing.
- Per config: a mapping run on the final track, then localization runs for the trials.
  A tracking loss that stops the robot counts as a result, not a rerun.
- Optional: reported uncertainty vs actual error (calibration plot)

## Demos
- Live map building in Foxglove/Lichtblick while driving by controller
- Low obstacle seen by the depth camera but missed by the lidar

## Schedule
**Final week: see [outline.md](outline.md#schedule-and-open-questions)** (freeze 12-06, due 12-08).
Travel week (laptop only, done): see [trip-plan.md](trip-plan.md).

| Week | Focus |
|---|---|
| 1 | Dev container, robot bring-up, learn Yahboom stack, foxglove_bridge, teleop. **Gate:** reliable topics by end of week |
| 2 | Calibration, recording pipeline, ground-truth marks, install SLAM packages |
| 3 | Data collection, offline runs |
| 4 | Evaluation, figures, write-up |

## Scope
- **P1:** configs A–D, metrics above, live-map demo
- **P1 (from 2026-11-28):** Nav2 goal navigation with task metrics. First a baseline
  (Yahboom defaults or NavFn + RPP), then a car-aware stack (Smac Hybrid-A* with
  Reeds-Shepp and the measured turning radius, RPP with reversing or MPPI Ackermann)
  with a camera obstacle layer
- **Stretch (maybe after the write-up):** advanced planners (custom plugin such as
  D* Lite, state lattice)
- **Cut:** ORB-SLAM3, radar, motion capture
