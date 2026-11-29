# Decision log

| Date | Decision | Why |
|---|---|---|
| 2026-11-11 | Use the A1's own ROS 2 stack instead of porting catvehicle | catvehicle is ROS 1 / Gazebo Classic simulation for a full-size car; no A1 support |
| 2026-11-11 | Project: lidar vs RGB-D vs fused SLAM comparison | All hardware already on the robot; bounded and measurable |
| 2026-11-11 | ROS 2 Humble everywhere; Humble in Docker on the 24.04 PC | Robot ships Humble; cross-distro live links are unsupported |
| 2026-11-11 | RTAB-Map for configs B–D, slam_toolbox as baseline | One framework for all sensor combinations; baseline checks configuration |
| 2026-11-11 | Low-cost ground truth (waypoints, loops, map geometry) | No motion capture lab; home project |
| 2026-11-11 | Foxglove or Lichtblick via foxglove_bridge for live viewing | Avoids DDS over Wi-Fi; data stays on the local network |
| 2026-11-11 | Teleop with speed cap and deadman button | Safety and better SLAM data |
| 2026-11-11 | Nav2 autonomous navigation is P2 | Fits only if time allows |
| 2026-11-11 | Cut ORB-SLAM3, radar, motion capture | ~10 focused days available |
| 2026-11-13 | Pin dev container base to `osrf/ros:humble-desktop` digest `sha256:fb07245b…49c1e` | Moving tags would silently change the environment between runs |
| 2026-11-13 | Docker CE from Docker's apt repo, not the snap | Snap confinement breaks bind mounts outside `$HOME` |
| 2026-11-13 | Keep the robot on Yahboom's factory image; defer the ~760 pending apt updates | Establish a working factory baseline first, so later breakage can be attributed |
| 2026-11-13 | Robot prefers home Wi-Fi; factory hotspot kept as a lower-priority fallback | Works on the home network, still reachable away from it |
| 2026-11-14 | Fix IMU axes by patching Yahboom's `Ackman_driver_A1.py` in place (patch kept in `docs/patches/`) | Factory accel and gyro axes disagreed and weren't REP 103. Quickest fix that reaches every consumer (Madgwick, EKF). Move into our own package when building our bringup |
| 2026-11-20 | Record pre-trip bags on a mock-up loop by manual teleop, with a taped start/end mark; final-track bags after the trip | Lets the laptop-only travel week tune SLAM on replay; start = end gives drift ground truth without a survey |
| 2026-11-20 | Jetson stays home during the trip | Laptop replay covers all the trip work; onboard benchmarking can wait |
| 2026-11-20 | Disable Yahboom's joystick autostart; start the full stack with a desktop button instead | The full bringup contains its own chassis driver; two drivers on one serial port corrupt IMU/odometry. Starting deliberately also gives a known state for each recording session |
| 2026-11-20 | Live demo (planned): vSLAM/fused RTAB-Map **onboard** the Jetson, in an arm64 Humble container (`rtabmap_ros` + `foxglove_bridge`); only map/pose/compressed image go over Wi-Fi to Lichtblick. Build after the trip | Raw RGB-D is too heavy for Wi-Fi (~38 MB/s vs ~4 MB/s measured on 2.4 GHz); onboard keeps the demo independent of venue Wi-Fi (works on the robot hotspot). A container leaves Yahboom's factory packages untouched, and configs tuned on the laptop (same Humble) carry over. To watch: Jetson CPU (downscale images/rate), disk, battery |
| 2026-11-20 | Robot Wi-Fi prefers 5 GHz with 2.4 GHz fallback (two NM profiles), not a hard lock | The robot had drifted to 2.4 GHz (≈ 4 MB/s); its current spot only sees a 2.4 GHz mesh node, so a hard lock would drop it off Wi-Fi |
| 2026-11-20 | Record bags to a new 150 GB `/data` partition on the robot's SSD (unused space), not the system partition or a USB stick | ~70 min of raw RGB-D vs ~7 min before; NVMe is far faster than USB flash (raw needs ~38 MB/s sustained). A separate partition keeps a full disk from affecting the OS, and adding it didn't touch the system partition |
| 2026-11-26 | Config A (slam_toolbox) runs in **sync** mode (`online_sync_launch.py`); async only as a fallback if sync can't keep up | Sync processes every scan; async drops scans whenever the CPU falls behind, so two replays of the same bag could give different maps. Sync keeps results reproducible |
| 2026-11-26 | Config A params start from the stock `mapper_params_online_sync.yaml`, with `max_laser_range` 16.0 (lidar `range_max`) and `minimum_travel_distance`/`_heading` 0.2 m / 0.2 rad (stock 0.5 / 0.5) | The mock-up area is small; at 0.5 m too few scans would be added per lap. Everything else stays stock so the baseline is easy to describe |
| 2026-11-26 | SLAM configs live in our own package `src/a1_slam` (`config/`, launch files later); for now run with the stock launch file and `slam_params_file:=` pointing at `src/` | Versioned params for A–D in one place; no build step needed until we add our own launch files |
| 2026-11-28 | Promote Nav2 autonomous navigation from P2 to P1, evaluated with task metrics per SLAM config; skip image-only vSLAM | Monocular vSLAM: 3–5 days, likely poor on this camera (narrow FOV, forward motion, dim light, rolling shutter), and a confounded comparison. Nav2 is preinstalled on the robot, reuses calibration and waypoint work, and answers the depth question at the task level (low obstacles) |
| 2026-11-28 | Navigation order: baseline first, then car-aware (Smac Hybrid-A* + RPP/MPPI); custom planners are a stretch goal | The SLAM comparison mustn't depend on planner work; the A1 is Ackermann, so the planner needs the turning radius and reversing |
| 2026-11-28 | Navigation trials: each SLAM config localizes live on the Jetson with its own sensors (slam_toolbox / RTAB-Map localization mode), not AMCL on its map | AMCL is lidar-only, so it would put the lidar into the camera-only config C; this keeps B/C/D consistent within RTAB-Map. Needs Jetson capacity (to be benchmarked) |
| 2026-11-28 | Costmap obstacle sensing matched to each config (A/B lidar, C depth, D both); same sensing for all as an optional control | Answers what each sensor set can actually do; the control separates localization quality from obstacle sensing |
