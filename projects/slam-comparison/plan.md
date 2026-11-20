# SLAM comparison: lidar vs RGB-D vs fused

Graduate course project. About 4 weeks at roughly half-time (~10 focused days).

## Question
How do 2D lidar SLAM, RGB-D visual SLAM, and fused lidar + RGB-D SLAM compare on
a small Ackermann robot in a home environment, and where does fusion help?

## Configurations
| Config | Package | Inputs |
|---|---|---|
| A. Lidar baseline | slam_toolbox | Lidar + wheel/IMU odometry |
| B. Lidar only | RTAB-Map | Lidar scan matching |
| C. Vision only | RTAB-Map | RGB-D visual odometry |
| D. Fused | RTAB-Map | Lidar + RGB-D (+ wheel/IMU) |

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
- ATE / RPE (`evo`), loop-closure drift, map geometry error
- Onboard CPU/memory (brief)
- Optional: reported uncertainty vs actual error (calibration plot)

## Demos
- Live map building in Foxglove/Lichtblick while driving by controller
- Low obstacle seen by the depth camera but missed by the lidar

## Schedule
Travel week (laptop only): see [trip-plan.md](trip-plan.md).

| Week | Focus |
|---|---|
| 1 | Dev container, robot bring-up, learn Yahboom stack, foxglove_bridge, teleop. **Gate:** reliable topics by end of week |
| 2 | Calibration, recording pipeline, ground-truth marks, install SLAM packages |
| 3 | Data collection, offline runs |
| 4 | Evaluation, figures, write-up |

## Scope
- **P1:** configs A–D, metrics above, live-map demo
- **P2:** Nav2 goal navigation with camera obstacle layer (Smac Hybrid-A*, RPP or MPPI)
- **Cut:** ORB-SLAM3, radar, motion capture
