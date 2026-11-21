# Calibration

Shared across projects. Record method, date, and results for each item.
Detailed test write-ups live in their own docs (linked below).

## Wheel odometry
- Method: wheels-up sign checks, full-lock turning circles, 4 m straight runs (2026-11-14).
  See [odometry-tests.md](odometry-tests.md).
- Results: measured wheelbase 19.35 cm. **Effective wheelbase for `base_node_A1` ≈ 0.21 m**
  (both directions agree; the factory default is 0.25). Straight drift ≈ 11.5 cm left over 4 m.
- Still to do: set the wheelbase in our own launch; 2 m distance test for `linear_scale_x`.

## IMU
- Method: static tilts + slow rotations against REP 103 (2026-11-14).
  See [imu-axis-tests.md](imu-axis-tests.md).
- Results: factory axes were wrong. **Fixed by the driver patch** (verified). Gyro yaw scale ≈ 98%.
  The accelerometer reads 8–15% high when tilted (not calibrated yet).

## TF tree and sensor extrinsics (2026-11-20)
Checked with the full bringup (Robot Bringup button: `laser_bringup_launch.py` + camera).

**Tree:** `view_frames` shows one connected tree: `odom → base_footprint → base_link`, with
`laser`, `imu_link` and the camera chain under `base_link`. No orphans, no frame with two parents.
- `base_link → laser` is published twice (a fixed joint in the URDF and a static TF in
  `laser_bringup_launch.py`), with identical values. Harmless.
- Model file: `yahboomcar_description/urdf/yahboomcar_A1.urdf.xacro` (chosen because
  `CAMERA_TYPE=nuwa`). Snapshot: `~/Projects/a1/vendor/yahboom-2026-11-20/`.

**Lidar:**
| | URDF / TF | Measured |
|---|---|---|
| `base_link → laser` | (0.006, 0, 0.149), yaw 180° | 180° mount confirmed by wall test (2026-11-14) |
| Scan height above floor | 0.0215 + 0.149 = **17.0 cm** | **17.0 cm** (±2 mm; the scan plane isn't visible, so this was measured to the window) |

→ Lidar extrinsics OK as-is.

**Depth camera (HP60C): URDF is wrong for this kit.** The URDF models the *pan-tilt* camera
option (revolute `camera_joint`, fed only by `joint_state_publisher` defaults). This robot has
the **fixed HP60C on a manual tilt hinge** (no servos). The RGB, IR and projector windows lie
in one plane (±1 mm).

| | URDF / TF | Measured |
|---|---|---|
| Lens height above floor | 11.8 cm | **13.0 cm** (±2 mm) |
| Lens ahead of lidar spin axis | 7.6 cm | **10.8 cm** |
| Pitch | 0° (level) | **8.5° down** (±0.5°, phone level on casing). Image-geometry estimate ≈ 11° |
| Yaw / roll | 0 | straight ahead (by eye) |

Corrected `base_link → camera` position (lens): **x ≈ 0.114 m, y 0, z ≈ 0.1085 m**
(z above `base_link`, which is 0.0215 m above the floor), pitch ≈ 8.5° down.
- Recorded bags carry the **factory (wrong) camera TF**. When replaying, publish the corrected
  static transform and ignore the recorded camera one.
- **Refine the pitch (and height) from data:** fit a plane to the open floor in the static
  bag's depth point cloud. That's more accurate than the casing measurement. The 8.5° vs ~11°
  gap suggests the casing isn't exactly parallel to the optical axis.
- Field of view (estimated): at level, the floor is visible from 27 cm ahead of the lens,
  so vertical FOV ≈ 51°. At the current tilt, the floor is visible from ≈ 14.5 cm ahead of the
  frame front (≈ 18 cm from the lens, ≈ 0.22 m slant range, right at the 0.2 m depth minimum).
  The horizon is ≈ 70% up the image.
- **Don't touch the hinge** after this, and note any change in `run_log.md`. Moving it once
  knocked the camera off USB (2026-11-20); the cable needs slack/strain relief.

**Fit-together test** (RViz, Fixed Frame `odom`, drive a slow circle; walls should stay still):
*pending*. Layout: `rviz2 -d ~/a1-tools/drive_test.rviz` on the robot (versioned in
`robot/rviz/drive_test.rviz`). It keeps a 20 s scan trail in `odom`, so good odometry gives crisp
walls and heading/scale errors show as smeared or doubled walls.

## Camera intrinsics (HP60C)
- Factory values vs. measured: TODO (use `camera_info` from the bags as the factory reference).

## Log
| Date | Item | Notes |
|---|---|---|
| 2026-11-14 | IMU axes | Driver patch; see imu-axis-tests.md |
| 2026-11-14 | Wheel odometry | Effective wheelbase ≈ 0.21 m; see odometry-tests.md |
| 2026-11-20 | TF tree / extrinsics | Tree OK; lidar OK; camera URDF wrong for the fixed-HP60C kit; camera set to 8.5° down |
