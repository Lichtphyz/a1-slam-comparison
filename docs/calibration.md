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
| Pitch | 0° (level) | **8.5° down** (±0.5°, phone level on casing). Image-geometry estimate ≈ 11° (wrong; 8.5° confirmed 2026-11-29) |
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

**Fit-together test** (RViz, Fixed Frame `odom`, drive slow circles; the walls in a 20 s scan
trail should stay put), 2026-11-20:
- At rest, walls are thin. While driving, there's some fanning. **In circles the walls drift
  noticeably**, which points to a heading error.
- Likely cause: `ekf_A1.yaml` fuses an absolute yaw from `/odom_raw` (bicycle model with the
  wrong 0.25 m wheelbase, so turns are ~16% low) together with the IMU yaw. The filter blends two
  disagreeing headings. See [odometry-tests.md](odometry-tests.md).
- Fix (planned, at replay): effective wheelbase ≈ 0.21 m and/or IMU-only yaw in the EKF.
  The bags record the raw inputs (`/vel_raw`, `/odom_raw`, `/imu/data_raw`, `/imu/data`) so the
  EKF can be re-run offline.
- Layout used: `robot/rviz/drive_test.rviz` (and the user's own `~/.rviz2/A1_lidar_v0.rviz`).

**Camera vs lidar overlay** (RViz: live `/scan` and live depth `/points`, both Decay Time 0,
top-down; robot facing a flat wall ≈ 0.5–0.8 m away), 2026-11-20:
- **Offset ≈ 3.3 cm**: the camera's wall sits toward the robot. This matches the tape-measured
  URDF error (camera actually 3.2 cm further forward than modelled).
- **Camera wall band ≈ 3.8 cm thick**, from the unmodelled 8.5° pitch: a vertical wall maps to
  a slanted surface.
- **Rotation ≈ 4° between camera and lidar**, seen consistently live (the earlier, larger
  impression came from comparing against the drifting 20 s lidar trail).
- **Attribution test**, with the robot squared to the wall by tape (front-wheel distances equal):
  the odom heading was −8.3°, so the expected wall lean on screen is 8.3°. Read from a screenshot
  (≈ ±1° each):

  | Sensor | Wall vs square-to-robot |
  |---|---|
  | Lidar | ≈ −1.7° |
  | Camera | ≈ +2.1° |
  | Camera − lidar | ≈ 3.8° |

  So **both sensors look ~2° off, in opposite directions**. The exact split needs a precise fit.
  The camera mount looks firm and square by eye (4° is only ~3 mm across the bracket). The
  lidar's 0° depends on how the C1 sits on its mount and its internal zero, so its exact
  180° in the URDF is unverified.
- Field of view (estimated from the overlay): horizontal ≈ 60°.
- Impact: small for lidar-only SLAM (A, B). For fused (D) and camera overlays, ~4° is ~14 cm at 2 m,
  so correct it at replay together with the camera offset and pitch.
- **To do (from bags):** record a static bag with the robot squared to a flat wall, then fit wall
  lines in `base_footprint` for both sensors to get each yaw error, and fit the floor plane for
  the camera pitch/height.
- Screenshots: robot-side captures in the session scratchpad; save the "before" images for the
  write-up.

## Extrinsics test: camera pitch/roll/height and camera + lidar yaw (planned 2026-11-28)
Goal: replace the rough values above (pitch 8.5° vs ≈ 11°; yaw split ≈ ±2° from a screenshot)
with fitted ones, to about **±0.3°** and **±5 mm**. S01 works but is limited: the wall is only
0.68 m away, so the floor strip for the plane fit is short, and squaring by two tyre distances
is good to about ±0.5°.

**How it's fitted (analysis is the user's):**
- *Camera pitch, roll, height*: fit a plane to the open floor in the depth cloud. Its normal
  gives pitch and roll; its distance gives the camera height. The floor is the reference for
  `base_footprint`.
- *Yaw, each sensor separately*: with the robot's x-axis exactly perpendicular to a flat wall,
  fit a line to the wall in the lidar scan, and to the wall in the depth cloud (after the
  pitch/roll correction). Each line's angle from perpendicular is that sensor's yaw error.
  This also tests the lidar's assumed 180° mount.
- *Camera x / lidar x check*: the fitted wall distance vs the taped distance.

**Finding 2026-11-28: no floor depth.** In C1–C3 (and S01) the lower half of the depth image
is almost empty (valid pixels ≈ 0–10% on the floor vs ≈ 97% on the wall). This floor returns
no depth at that grazing angle. **So use the wall plane instead of the floor:** with the wall
plumb, the depth wall-plane normal gives **pitch and camera yaw**, and its distance gives
**camera x**. Roll comes from the baseboard/wall-floor line in RGB; height stays the tape value
(13.0 cm) unless a pose is recorded with flat matte board on the floor. Check the wall's plumb
with the level, because any lean adds directly to pitch.
**Wall lean (checked with the level):** the lower ≈ 60 cm leans 3 mm, bottom further from
the robot than the top (the top overhangs toward the robot), ≈ 0.29°. The camera sees only
this part of the wall at C1–C3, so **true pitch = fitted pitch − 0.29°**. Yaw is unaffected. Depth format: `16UC1` mm, 640×480,
frame `ascamera_hp60c_color_0`, K fx 589.8 fy 589.6 cx 338.1 cy 238.1, no distortion.

**Setup**
- A **flat, plain wall at least 1.5 m wide** (it must fill the camera's ≈ 60° view at 1.2 m),
  with nothing in the lidar plane (17 cm height; a baseboard below that is fine). **Open, flat,
  matte floor** between robot and wall: no rug edges or cables.
- **Squaring reference:** a straight edge at least 0.5 m long (level, ruler, board), set
  perpendicular to the wall. Check it with a carpenter's square at the wall, or a 3-4-5 triangle
  taped on the floor (0.6 / 0.8 / 1.0 m). Tape it down.
- **Steering centred:** the steering holds its last angle, so drive straight forward about
  30 cm just before placing the robot.
- Place the robot so **both left tyres touch the straight edge** (sidewalls, no gap at the front
  tyre). 1 mm of gap over the 19.35 cm wheelbase ≈ 0.3°.
- Robot on its wheels on the floor, stack running (Robot Bringup), camera on for **≥ 5 min**
  first (depth warms up). **Don't touch the tilt hinge.** Battery ≥ 11.8 V.
- Nobody in the camera view; the robot stays still while recording.

**Poses** (about 20 s each; log every pose in `run_log.md`)
| Pose | Wall distance (front tyres) | Purpose |
|---|---|---|
| C1 | ≈ 1.2 m | Main: a long floor strip for the plane fit, plus the wall for yaw |
| C2 | ≈ 0.7 m | Consistency (the wall fills more of the view; same geometry as S01) |
| C3 | ≈ 1.2 m, **re-placed** (lift the robot away, square it again) | Repeatability of the squaring |

**For each pose, record:**
- Left and right **front tyre to the wall**: tread front at about axle height, square to the
  wall surface. **Distance = their average** (the tyre front is x = 0.1305 m in `base_footprint`,
  with the steering centred). **Squareness = their difference** (should be within about 1 mm).
- The floor material.
- Anything in view that isn't wall or floor.

**Record** (on the robot; `timeout` stops it cleanly after 25 s, so no Ctrl+C is needed):
```bash
cd ~/bags
timeout -s INT 25 ros2 bag record -o CALIB_C1_$(date +%Y%m%d_%H%M) \
  /scan /tf /tf_static /robot_description /joint_states \
  /imu/data_raw /imu/data /voltage \
  /ascamera_hp60c/camera_publisher/rgb0/image \
  /ascamera_hp60c/camera_publisher/rgb0/camera_info \
  /ascamera_hp60c/camera_publisher/depth0/image_raw \
  /ascamera_hp60c/camera_publisher/depth0/camera_info
```
(Change `C1` to `C2` and `C3`. About 0.8 GB per pose, raw.) The IMU is included as a
gravity-direction check on floor levelness.

## Extrinsics result: tape + visual overlay (2026-11-29)
**This replaces the fitted calibration above for now.** The plane/line fits were skipped:
lidar SLAM (A, B) doesn't notice errors this small, and the Nav2 depth layer has a height
margin. The C1–C3 bags stay on disk, so the fits can still be done later (e.g. for Config D).

**Method:** replay C2, then C3, with the corrected camera TF (see
[bag-replay.md](bag-replay.md#replacing-a-recorded-transform-camera-fix-b2)). In RViz, show
`/scan` (LaserScan) and the depth image (DepthCloud, coloured by height). Read point
coordinates with the Publish Point tool (hover, no click).
- *Yaw:* top-down (TopDownOrtho, Fixed Frame `base_link`). The robot was squared to the wall,
  so a correct sensor puts the wall at constant x. Read x at both ends of each wall line.
- *Pitch:* side view (TopDownOrtho with Fixed Frame `side_view`, a `base_link` child with roll
  90°). A correct pitch makes the wall vertical.
- *x:* the wall distance vs the tape (tyre-to-wall + 0.1305 m).

**C2 readings** (wall at 0.8425 m by tape):
| Wall line | x at y = +0.4 | x at y = −0.35 | Angle from square | x at y = 0 |
|---|---|---|---|---|
| Lidar | 0.826 | 0.846 | **1.45°** (CCW) | 0.837 (−5.5 mm) |
| Depth | 0.849 | 0.852 | 0.23° | 0.851 (+8.5 mm) |

C3 (re-placed and squared fresh) shows the same lidar tilt with a square depth wall, so the
lidar error is in its mount, not in how the robot was placed.

**C3 side view:** top and bottom of the depth wall agree to ≤ 0.5° (ignoring the baseboard).
The depth wall **bulges ≈ 1.3 cm away from the robot** mid-height at 0.9 m range (≈ 1.5%),
most likely depth-sensor error, not the wall.

| Item | Value | Uncertainty |
|---|---|---|
| `base_link → camera_link` | **x 0.114, y 0, z 0.1085 m; pitch 8.5° down (0.148 rad), yaw 0, roll 0** | |
| Camera pitch | 8.5° (tape value confirmed; the ≈ 11° image estimate was wrong) | ±0.5°; the 0.29° wall lean is inside this |
| Camera yaw | 0° | ±0.3° (squaring) |
| Camera x | tape value (depth wall reads +8.5 mm, within depth accuracy) | ±1 cm |
| Camera roll, height | not checked (roll assumed 0, height = tape) | |
| Lidar yaw (`base_link → laser`) | **≈ 178.55° (3.1162 rad)**, i.e. −1.45° from the URDF's 180° | ±0.3° |
| Lidar range | reads 5–10 mm short (C2 and the 11-28 readings) | |
| Depth flatness | ≈ 1.3 cm bulge on a flat wall at 0.9 m | |

- `camera_link → … → ascamera_hp60c_color_0` is a pure optical-frame rotation (zero
  translation, checked with `tf2_echo`), so the lens position goes straight into
  `base_link → camera_link`.
- **Not applied yet on the robot.** The camera pose is applied at replay only. The lidar yaw comes
  from `/tf_static`, which the replay relay can't replace, so it gets fixed in the robot's own
  launch (with the camera) before the Nav2 robot runs. A/B maps are unaffected.
- Screenshots: [C2 top-down](images/calib-c2-topdown.png) (lidar red, depth coloured by
  height), [C3 side view](images/calib-c3-sideview.png).

## Camera intrinsics (HP60C)
- Factory values vs. measured: TODO (use `camera_info` from the bags as the factory reference).

## Log
| Date | Item | Notes |
|---|---|---|
| 2026-11-14 | IMU axes | Driver patch; see imu-axis-tests.md |
| 2026-11-14 | Wheel odometry | Effective wheelbase ≈ 0.21 m; see odometry-tests.md |
| 2026-11-20 | TF tree / extrinsics | Tree OK; lidar height OK; camera URDF wrong for the fixed-HP60C kit; camera set to 8.5° down |
| 2026-11-20 | Overlay / drive test | Camera offset ≈ 3.3 cm confirmed; ≈ 4° camera–lidar yaw (≈ ±2° each, needs a precise fit); heading drift in circles (EKF/wheelbase) |
| 2026-11-29 | Extrinsics (overlay) | Camera pose confirmed: x 0.114, z 0.1085, pitch 8.5°, yaw 0 (C2/C3 overlay). Lidar yaw −1.45° (178.55°). Fits skipped |
