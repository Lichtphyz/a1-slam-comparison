# Hardware

## Robot: Yahboom ROSMASTER A1 (Ultimate kit)
- Ackermann steering; 520 encoder drive motor; 20 kg digital steering servo
- Wheelbase 19.35 cm, track ≈ 17.4 cm, tyres 67 × 26 mm. Steering angle is reported by
  the control board (probably commanded, not measured)

## Compute
- NVIDIA Jetson Orin Nano Super 8GB

## Sensors
| Sensor | Model | Key specs | Notes |
|---|---|---|---|
| LiDAR | Slamtec RPLIDAR C1 (upgrade; Yahboom default is T-mini) | 2D 360°, ~12 m range, ~10 Hz | Needs `RPLIDAR_TYPE=c1` in robot `~/.bashrc` (factory value was `tmini`). `/dev/rplidar`. Mounted rotated 180°. Details below |
| Depth camera | Nuwa-HP60C (Angstrong) | Structured light (single IR camera), 0.2–4 m. Driver sets depth + RGB 640×480 @ 25 fps | **Fixed mount with a manual tilt hinge** (not the pan-tilt option); set to 8.5° down, don't touch. No IMU listed. Details below; extrinsics in `calibration.md` |
| IMU | 9-axis on Yahboom expansion board | | Chassis driver: `imu/data_raw`, `imu/mag`, 10 Hz, frame `imu_link`. Axes fixed to REP 103 by a driver patch; accel scale not yet calibrated |
| Wheel encoders | On drive motor | | `vel_raw` → `base_node_A1` → `/odom_raw` → EKF (+IMU) → `/odom`. See "Wheel odometry" below |
| Battery | (TODO: pack spec from label) | Probably 3S Li-ion | Chassis driver publishes `voltage`. 12.10 V on 2026-11-13 after a short drive. Desktop launcher "Battery Voltage" on the robot |

## Controller
- Wireless gamepad; receiver plugged into the Jetson (`/dev/input/js0`)
- Factory teleop: `ros2 launch yahboomcar_ctrl yahboomcar_joy_launch.py` (native on
  the Orin). Starts `joy_node`, `yahboom_joy_A1` and `Ackman_driver_A1`.
  Verified 2026-11-13: drive and steer work in low and high gears.
- Startup: controller on → START (buzzer beeps) → START again to silence it → R2 to
  unlock motion.

| Control | Action |
|---|---|
| START | Buzzer on/off; wake controller from sleep |
| R2 | Motion lock **toggle** (latching, *not* a deadman) |
| Left stick up/down | Forward / backward |
| Right stick left/right | Steer left / right |
| L3 (press left stick) | Gear down (slower) |
| R3 (press right stick) | Gear up (faster) |
| R1 | Center servos |
| D-pad left/right | Servo S1 (pan-tilt camera option; **no servo fitted on this kit**) |
| D-pad up/down | Servo S2 (pan-tilt camera option; **no servo fitted on this kit**) |

Source: Yahboom "Handle control" (https://www.yahboom.net/study/ROSMASTER-A1/16410).
- **Safety gap:** no deadman and no speed cap beyond the gears. If the controller
  link drops, nothing stops the robot automatically. The project teleop (speed cap +
  deadman) replaces this before data collection.

## TODO during bring-up
- [ ] Confirm topic names and rates for every sensor (camera RGB + lidar done; depth/points, IMU, odom pending)
- [x] Confirm depth is registered to the RGB frame (`is_Registration 1`; all camera topics use `ascamera_hp60c_color_0`)
- [ ] Record the TF tree
- [x] Measure the minimum turning radius (full lock: rear-axle R ≈ 0.30 m left, 0.21 m right)

## Bring-up findings (phase 1, in progress)

### Power-on checklist
1. Wheels off the ground for any first test.
2. Main power on.
3. Gamepad on. Then double-click **Robot Bringup** on the robot desktop (the joystick
   autostart is disabled since 2026-11-20; see `dev-env.md`). **Robot Stop** before power-off.

### Software layout on the robot (factory)
- Yahboom workspaces: `~/yahboomcar_ros2_ws/yahboomcar_ws` (main) and
  `~/yahboomcar_ros2_ws/software/library_ws` (drivers such as `ascamera`).
- `~/.bashrc` sets `ROS_DOMAIN_ID=62`, `RMW_IMPLEMENTATION=rmw_cyclonedds_cpp`,
  `ROBOT_TYPE=A1`, `RPLIDAR_TYPE=c1` (changed from `tmini`, 2026-11-13),
  `CAMERA_TYPE=nuwa`, and sources both workspaces. New terminals print a summary line.
- **Autostart** (`~/.config/autostart`), *factory behaviour, `Handle_ctrl` disabled 2026-11-20*: `Handle_ctrl` runs
  `yahboomcar_joy_launch.py` at login, and `Servo_Init` runs `servo_init.sh`.
  The autostart does **not** read `~/.bashrc`, so the joystick/chassis driver runs on
  **domain 0 with the default DDS**, while terminals are on domain 62. Inspect it with
  `export ROS_DOMAIN_ID=0; unset RMW_IMPLEMENTATION`.
- `yahboomcar_nav/launch/laser_bringup_launch.py` includes the chassis bringup
  (`yahboomcar_bringup_A1_launch.py`) plus static TFs for the laser and camera. Stop the
  autostart before running it, or there are two chassis drivers on one serial port.

### USB devices (hub on)
| ID | Device | Probably |
|---|---|---|
| `1a86:7523` | CH340 serial | Yahboom control board (chassis, IMU, battery) |
| `10c4:ea60` | Silicon Labs CP210x | RPLIDAR C1 |
| `3482:6723` | Novatek "ASJ" | HP60C camera (libusb; no `/dev/video*`) |
| `1a86:7522` | CH34x serial | Voice module (`/dev/myspeech`) |
| `0d8c:0012` | C-Media USB audio | Speaker/mic |
| `0079:181c` | DragonRise | Gamepad receiver |

Serial ports show up as `/dev/ttyUSB0..2` in any order, but Yahboom's udev rules
(`/etc/udev/rules.d/`) add stable symlinks by USB ID. Use these:

| Symlink | Device |
|---|---|
| `/dev/rplidar` | CP210x `10c4:ea60` (lidar). A stray Yahboom rule also adds `/dev/ydlidar` for it |
| `/dev/myserial` | CH340 `1a86:7523` (control board) |
| `/dev/myspeech` | CH34x `1a86:7522` (voice module) |

### Depth camera (verified 2026-11-13)
- Launch: `ros2 launch ascamera hp60c.launch.py` (domain 62). Firmware V01.19, SDK v1.2.28.
- The harmless startup error `getMjpegSize … xu command failed` falls back to 640×480.

| Topic | Rate | frame_id |
|---|---|---|
| `/ascamera_hp60c/camera_publisher/rgb0/image` | ~23.5 Hz | `ascamera_hp60c_color_0` |
| `/ascamera_hp60c/camera_publisher/rgb0/camera_info` | TODO | |
| `/ascamera_hp60c/camera_publisher/depth0/image_raw` | TODO | `ascamera_hp60c_color_0` |
| `/ascamera_hp60c/camera_publisher/depth0/camera_info` | TODO | |
| `/ascamera_hp60c/camera_publisher/depth0/points` | TODO | `ascamera_hp60c_color_0` |

- The RGB topic is `image`, not `image_raw`.
- `ascamera_hp60c_color_0` is an optical frame (z forward, x right, y down). It is not
  yet linked to `base_link` in the camera-only launch. RViz: set Fixed Frame to it.
- In Yahboom's full bringup the chain is `camera_link` → `ascamera_hp60c_camera_link_0`
  (rpy π/2, π, π/2) → `ascamera_hp60c_color_0` (identity). `camera_link` is expected from
  the robot model (TODO: confirm in the TF tree).

### Lidar (verified 2026-11-14)
- Lidar-only launch (no chassis driver): `ros2 launch sllidar_ros2 sllidar_c1_launch.py`,
  or `view_sllidar_c1_launch.py` (same plus RViz). Package is in `library_ws`.
- Driver defaults: `/dev/rplidar`, 460800 baud, `frame_id: laser`, `scan_mode: Standard`,
  `angle_compensate: true`.

| Field | Value | Notes |
|---|---|---|
| Topic | `/scan` | `sensor_msgs/LaserScan` |
| Rate | 10.0 Hz | Very steady (±1 ms). C1 spec 8–12 Hz; 10 Hz is the chosen operating point |
| frame_id | `laser` | |
| Angle range | −π … +π | Full 360° |
| angle_increment | 0.008739 rad (0.50°) | 720 bins from `angle_compensate`. The real sample rate is ~5 kHz, so ~500 measurements/rev (~0.72°) |
| range_min / range_max | 0.05 m / 16.0 m | Driver values. C1 rated ~12 m, so treat longer ranges as unreliable |
| Intensity | Yes | Shown by RViz's default LaserScan colouring |

- **Mounting:** the lidar is rotated **180°** (for cable routing). Its 0° faces the robot's
  back. Checked with a wall in front: nearest return at ±180° in `laser`, with off-axis
  ranges matching a flat wall. Running the lidar alone in RViz with Fixed Frame `laser`
  therefore shows the scene reversed.
- Yahboom's static TF in `laser_bringup_launch.py`: `base_link` → `laser` =
  x 0.0061, y 0, z 0.149, yaw 0, pitch π, roll π (= a 180° yaw). This matches the mount.
- **Scan seam (tabled):** the array wraps at ±180° (robot front), but the revolution most
  likely starts at the lidar's 0° (robot back), so motion discontinuities are probably
  already behind the robot. Re-check if per-point de-skewing is ever enabled (it assumes
  array order = time order). `sllidar_ros2` has no option to move the seam.

### IMU (tested 2026-11-14)
Full method, data, and conversion formulas: [imu-axis-tests.md](imu-axis-tests.md).
- `/imu/data_raw`: 10 Hz (driver's single 0.1 s timer), frame `imu_link`, no raw
  orientation, all covariances 0. Gyro noise at rest ≈ ±0.005 rad/s.
- **Axes (factory):** gyro x = left, y = back (+90° yaw); accelerometer x = left,
  y = forward (mirrored), so the two disagreed. **Fixed 2026-11-14** by a 6-line driver
  patch ([patch](patches/yahboomcar_bringup-imu-rep103.patch)): both are now REP 103,
  verified.
- **Gyro yaw scale ≈ 98%** (half-turn check). Yaw and the 2D EKF are probably fine.
- **Accelerometer reads 8–15% high when tilted** (scale/cross-axis error).
- Madgwick roll/pitch (`/imu/data`) should now have the right signs, but still carry the
  accelerometer scale error until calibration.
- Yahboom URDF: `imu_link` at `base_link` (−0.025, −0.034, −0.0165), rpy 0.
- Flat-offset/mounting question is open: inspect the expansion board in the lower compartment.

### Wheel odometry (tested 2026-11-14)
Full details, formulas, and data: [odometry-tests.md](odometry-tests.md).
- `/vel_raw` (10 Hz) is non-standard: `linear.x` = speed, **`linear.y` = steering angle in
  degrees**, `angular.z` = board estimate that Yahboom marks invalid (unused).
- `base_node_A1` integrates a bicycle model, `ω = v·tan(δ)/wheelbase`, into `/odom_raw`; the EKF
  fuses it with `/imu/data` into `/odom` + TF `odom → base_footprint`.
- Signs all correct (forward/reverse, left/right, reverse turns, steering only).
- **`wheelbase` is 0.25 in the factory config, but the measured value is 0.1935.** Turning circles
  give an **effective value ≈ 0.21 m** (both directions agree). The current setting under-reports
  turns by ≈ 16 %.
- Steering is asymmetric: effective ≈ 33° left vs ≈ 43° right (reported 35/45).
- Straight-line drift ≈ 11.5 cm left over 4 m, repeatable (≈ 0.16° steering bias).
- Steering holds its last angle and re-centres only when the drive wheels turn.

