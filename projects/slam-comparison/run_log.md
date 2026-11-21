# Run log

One row per recorded run. Bags live in `~/Projects/a1/data/` (sibling of this repo), not git.

| Run ID | Date | Scenario | Route | Bag file | Git commit | Notes |
|---|---|---|---|---|---|---|
| S01 | 2026-11-20 19:53 | Static calibration (mock-up, not final track) | Stationary, squared to flat wall | `static_wall_20261120_1953` (2.4 GB, 68.3 s, sqlite3) | `3f9594e` (main) | See notes below |

### S01 notes: static_wall_20261120_1953
- Purpose: calibration. Wall/floor fits for camera and lidar yaw, camera pitch and height; IMU at rest.
- Setup: robot squared to a flat wall. **Front wheels 683 mm from the wall** (measured 5 cm above
  the floor), right side possibly +1 mm (≈ 0.3° yaw). Open floor between robot and wall.
- Robot state: Yahboom factory stack via Robot Bringup (`laser_bringup_launch.py` + `hp60c.launch.py`),
  IMU axis patch applied, factory wheelbase 0.25 and factory camera TF (known wrong, see
  calibration.md). Camera tilt 8.5° down. Vendor snapshot: `vendor/yahboom-2026-11-20`.
- Raw images (no compression); `/points` not recorded (rebuild from depth + camera_info).
- Rates: scan 10.0 Hz, RGB/depth 24.0 Hz (no dropouts), IMU/odom 10 Hz. `/tf_static` and
  `/robot_description` captured.
- Conditions: warm artificial light, many sources. Charger not connected.
- Copied to laptop: `~/Projects/a1/data/bags/static_wall_20261120_1953/`.
