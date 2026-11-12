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
- Wireless gamepad; receiver plugged into the Jetson

## TODO during bring-up
- [ ] Confirm topic names and rates for every sensor
- [ ] Confirm depth is registered to the RGB frame
- [ ] Record the TF tree
- [ ] Measure the minimum turning radius
