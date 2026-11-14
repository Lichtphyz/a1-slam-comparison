# Hardware

## Robot: Yahboom ROSMASTER A1 (Ultimate kit)
- Ackermann steering; 520 encoder drive motor; 20 kg digital steering servo
- Steering angle is probably commanded, not measured (TODO: confirm)

## Compute
- NVIDIA Jetson Orin Nano Super 8GB

## Sensors
| Sensor | Model | Key specs | Notes |
|---|---|---|---|
| LiDAR | Slamtec RPLIDAR C1 | 2D 360°, ~12 m range, ~10 Hz | |
| Depth camera | Nuwa-HP60C | Structured light (single IR camera), depth 640×480 @ 20 fps, 0.2–4 m | Pan-tilt mount: lock during runs. No IMU listed |
| IMU | 9-axis on Yahboom expansion board | | TODO: topic name, rate |
| Wheel encoders | On drive motor | | TODO: odometry topic, fusion with IMU? |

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
- [ ] Confirm depth is registered to the RGB frame
- [ ] Record the TF tree
- [ ] Measure the minimum turning radius
