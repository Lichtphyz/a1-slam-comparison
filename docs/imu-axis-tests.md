# IMU axis and scale tests

Supplement to [hardware.md](hardware.md) → "IMU". Tests run 2026-11-14, first on the
factory Yahboom driver (results below), then again after the axis fix. Rerun them after
any IMU driver or remap change, as the acceptance check.

**Status: axes FIXED 2026-11-14** (driver patch, see "Fix applied" at the end).
Accelerometer scale is not fixed yet.

## Setup
- Source: `/imu/data_raw` from `Ackman_driver_A1` (Yahboom autostart, so **domain 0**):
  ```bash
  export ROS_DOMAIN_ID=0; unset RMW_IMPLEMENTATION
  ros2 topic echo /imu/data_raw --field linear_acceleration   # or angular_velocity
  ```
- Reference: REP 103 body axes, **x forward, y left, z up**. Rotations are
  counter-clockwise positive (right-hand rule).
- "Left/right" = the robot's own sides (driver's-seat view).
- Rate is 10 Hz, so make tilts and turns slowly (~1 s or more) and hold still for static reads.

## Expected signs (REP 103)
| Pose / motion | Accelerometer (static) | Gyro (while moving) |
|---|---|---|
| Flat | z ≈ +9.8, x ≈ y ≈ 0 | ≈ 0 |
| Nose down | x − | y + |
| Right side down | y + | x + |
| Counter-clockwise from above | — | z + |

(The accelerometer measures the support force, so whichever axis tips **up** reads positive.)

## Results

### Accelerometer (static, hands-off where noted)
| Pose | x | y | z | \|a\| |
|---|---|---|---|---|
| Flat (dining table) | −0.10 | +0.11 | 9.96 | 9.96 |
| Nose down (propped) | −0.1 | **−2.79** | 10.39 | **10.76** |
| Right side down | **+2.69** | +0.10 | 10.34 | 10.69 |
| Left side down | **−2.85** | +0.09 | 10.37 | 10.75 |

Confirmed again in a second run with nose down held through a turn: y ≈ −2.8 to −3.0;
right side down x up to +2.94; left side down x down to −3.80.

So the **accelerometer is x = left, y = forward, z = up** (mirrored relative to REP 103).

### Gyro (peak values during motion)
| Motion | Measured | Integrated angle |
|---|---|---|
| Counter-clockwise half turn | z + (peak 2.59) | ≈ 177° for ~180° (scale ≈ 98%) |
| Nose down | **x +** (peak 0.31–0.51) | ≈ 19° |
| Right side down | **y −** (peak −0.46 / −0.58) | ≈ 21° |
| Left side down | **y +** (peak 0.77) | |
| Clockwise half turn, rear lifted ~19° | z − (peak −2.38) | ≈ 172° (expected 180°·cos 19° ≈ 170°) |

So the **gyro is x = left, y = back, z = up**: a proper +90° yaw rotation.

## Findings
1. **Gyro and accelerometer axes disagree.** Both share x = left and z = up, but
   accelerometer y = forward while gyro y = back. One chip can't do that, so
   the driver or `Rosmaster_Lib` applies an inconsistent sign. No single TF rotation
   fixes both.
2. **Accelerometer scale/cross-axis error.** Flat |a| ≈ 9.96, but tilted ~16–17° the
   magnitude is 10.7–10.8 (z rises instead of falling to ~9.4). Moving peaks reach ~11.4.
3. **Gyro yaw scale is good** (≈ 98%). Noise at rest ≈ ±0.005 rad/s, values rounded to 0.001.
4. **Flat offset inconclusive.** On the counter, y ≈ +0.6 (and it stayed after a 180° turn);
   on the dining table, y ≈ +0.1. So it can't be attributed to mounting yet. Inspect the
   expansion board mounting before calibrating.

## Conversion to REP 103 (for a remap node / driver fix)
```
gyro:   ω_x = −ω_y_raw    ω_y = ω_x_raw    ω_z = ω_z_raw
accel:  a_x =  a_y_raw    a_y = a_x_raw    a_z = a_z_raw
```
Checked against every test above. After remapping, `imu_link` can stay aligned with
`base_link` (rpy 0), as Yahboom's URDF already assumes.

## Impact
- **2D (EKF two_d_mode, yaw-rate driven):** fine; yaw axis and scale were correct even before the fix.
- **Madgwick roll/pitch (`/imu/data`) and anything 3D (RGB-D, RTAB-Map 3D):** were unreliable
  with the factory axes. Axes are now fixed; the accelerometer scale error remains until calibrated.

## To do (week 2)
- ~~Fix the axes/signs~~ Done 2026-11-14 (below). Run the full sheet again after any driver change.
- Multi-position accelerometer calibration (bias + scale per axis): flat, nose up/down,
  left/right side down, ideally upside down.
- Consider a faster IMU rate (the driver uses one 0.1 s timer for everything).
- Set sensible covariances (all 0 now) and `orientation_covariance[0] = -1` on the raw topic.

## Fix applied (2026-11-14)
- **Where:** Yahboom's driver on the robot (outside this repo):
  `~/yahboomcar_ros2_ws/yahboomcar_ws/src/yahboomcar_bringup/yahboomcar_bringup/Ackman_driver_A1.py`,
  IMU block around line 143. The original is kept next to it as `Ackman_driver_A1.py.orig`.
- **Patch (versioned here):** [patches/yahboomcar_bringup-imu-rep103.patch](patches/yahboomcar_bringup-imu-rep103.patch)
- **Change** (driver variables → REP 103):
  `accel = (-ay, ax, -az)`, `gyro = (-gy, gx, gz)`.
- **Build:** the package is **not** a symlink install, so after editing run
  `cd ~/yahboomcar_ros2_ws/yahboomcar_ws && colcon build --packages-select yahboomcar_bringup`,
  then reboot so the autostarted driver reloads it.
- **Re-apply after a factory image restore:** `patch -p1 < <repo>/docs/patches/yahboomcar_bringup-imu-rep103.patch` from `.../yahboomcar_ws/src`
  (or copy the six lines by hand), then build as above.
- **Verification:** front-right down / back-left up (nose down + right side down):
  - static: accel x −1.58 / y +1.22 (moderate tilt), x −2.7 / y +3.6 (larger tilt). Both match REP (x−, y+).
  - while tilting: gyro x + (to 0.35) and y + (to 0.22) together. Matches REP.
  - Accel magnitude still high (≈10.4 at moderate tilt, ≈12 at ~25°), as expected, since the scale error isn't fixed.
- **Downstream:** only Madgwick and the EKFs consume the IMU. Yaw (z) is unchanged, so
  joystick driving and 2D odometry are unaffected. Roll/pitch should now be meaningful
  (scale error aside).

