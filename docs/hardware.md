# Hardware

## Robot: Yahboom ROSMASTER A1 (Ultimate kit)
- Ackermann steering; 520 encoder drive motor; 20 kg digital steering servo
- Steering angle is probably commanded, not measured (TODO: confirm)

## Compute
- NVIDIA Jetson Orin Nano Super 8GB

## Sensors
| Sensor | Model | Key specs | Notes |
|---|---|---|---|
| LiDAR | Slamtec RPLIDAR C1 (upgrade; Yahboom default is T-mini) | 2D 360°, ~12 m range, ~10 Hz | Needs `RPLIDAR_TYPE=c1` in robot `~/.bashrc` (factory value was `tmini`). USB: CP210x `10c4:ea60`. Not yet tested |
| Depth camera | Nuwa-HP60C (Angstrong) | Structured light (single IR camera), 0.2–4 m. Driver sets depth + RGB 640×480 @ 25 fps | Pan-tilt mount: lock during runs. No IMU listed. Details below |
| IMU | 9-axis on Yahboom expansion board | | Published by the chassis driver: `imu/data_raw`, `imu/mag` (TODO: rate, frame) |
| Wheel encoders | On drive motor | | Chassis driver publishes `vel_raw`, `joint_states` (TODO: odometry topic, fusion with IMU?) |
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
| D-pad left/right | Servo S1 (probably camera pan) |
| D-pad up/down | Servo S2 (probably camera tilt). Don't use during SLAM runs |

Source: Yahboom "Handle control" (https://www.yahboom.net/study/ROSMASTER-A1/16410).
- **Safety gap:** no deadman and no speed cap beyond the gears. If the controller
  link drops, nothing stops the robot automatically. The project teleop (speed cap +
  deadman) replaces this before data collection.

## TODO during bring-up
- [ ] Confirm topic names and rates for every sensor
- [x] Confirm depth is registered to the RGB frame (`is_Registration 1`; all camera topics use `ascamera_hp60c_color_0`)
- [ ] Record the TF tree
- [ ] Measure the minimum turning radius

## Bring-up findings (phase 1, in progress)

### Power-on checklist
1. Wheels off the ground for any first test.
2. Main power on.
3. **USB hub switch on** (switch on the side of the hub). If it's off, the camera and
   lidar don't appear in `lsusb` and their drivers wait forever.
4. Gamepad on. Yahboom's autostart is already running the joystick driver (see below).

### Software layout on the robot (factory)
- Yahboom workspaces: `~/yahboomcar_ros2_ws/yahboomcar_ws` (main) and
  `~/yahboomcar_ros2_ws/software/library_ws` (drivers such as `ascamera`).
- `~/.bashrc` sets `ROS_DOMAIN_ID=62`, `RMW_IMPLEMENTATION=rmw_cyclonedds_cpp`,
  `ROBOT_TYPE=A1`, `RPLIDAR_TYPE=c1` (changed from `tmini`, 2026-11-13),
  `CAMERA_TYPE=nuwa`, and sources both workspaces. New terminals print a summary line.
- **Autostart** (`~/.config/autostart`): `Handle_ctrl` runs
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
| `1a86:7522` | CH34x serial | Unknown, maybe the voice module |
| `0d8c:0012` | C-Media USB audio | Speaker/mic |
| `0079:181c` | DragonRise | Gamepad receiver |

Serial ports show up as `/dev/ttyUSB0..2`, and their order can change between boots.
TODO: check for Yahboom udev symlinks (e.g. `/dev/rplidar`).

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

