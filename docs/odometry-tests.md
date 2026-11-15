# Wheel odometry tests (factory stack)

Supplement to [hardware.md](hardware.md) → "Wheel odometry". Tests run 2026-11-14 on
the factory Yahboom stack (IMU axis patch already applied). These are week-1 checks; the
calibration itself is week-2 work.

## Pipeline (Yahboom `yahboomcar_bringup_A1_launch.py`)
```
Ackman_driver_A1 ──► /vel_raw ──► base_node_A1 ──► /odom_raw ─┐
                 └─► /imu/data_raw ──► imu_filter_madgwick ──► /imu/data ─┤
                                                                         ▼
                              ekf_node (robot_localization, ekf_A1.yaml, 30 Hz, two_d_mode)
                                   ──► /odom  +  TF odom → base_footprint
```
- `base_node_A1` params: `wheelbase` (default **0.25**, not overridden by the launch),
  `linear_scale_x` 1.0, `pub_odom_tf` false (the EKF publishes the TF).
- EKF inputs: `odom0: /odom_raw`, `imu0: /imu/data`; `base_link_frame: base_footprint`.
  Output `/odometry/filtered` is remapped to `/odom`.

## `/vel_raw` is not a standard Twist
Published at 10 Hz by `Ackman_driver_A1` (the same 0.1 s timer as the IMU).

| Field | Meaning | Source in driver |
|---|---|---|
| `linear.x` | Drive speed, m/s | `vx` from the board |
| `linear.y` | **Steering angle, degrees** (not lateral velocity) | `vy*1000` (commented `#steer angle`) |
| `angular.z` | Board's own turn-rate estimate. **Yahboom marks it invalid** (`#this is invalued`); `base_node` ignores it | `angular` |

The steering angle comes from the control-board firmware (`set_car_motion(vx, vy, angular)`
in, angle reported back). It is probably the *commanded* angle, not a measured one.

## How `/odom_raw` is computed (`base_node_A1.cpp`)
Bicycle model, integrated each `/vel_raw` message:
```
ω = v · tan(δ_deg · π/180) / wheelbase
heading += ω·dt;   x += v·cos(heading)·dt;   y += v·sin(heading)·dt
```
`odom_raw.twist.linear.y` is forced to 0.

## Sign checks (wheels off the ground)
| Input | Expected | Result |
|---|---|---|
| Forward / reverse | linear.x + / − | ✅ (≈ ±0.69 m/s free-spinning in the test gear) |
| Forward + left | δ +, turn + | ✅ δ = +35 |
| Forward + right | δ −, turn − | ✅ δ = −45 |
| Reverse + left | turn − | ✅ (the bicycle model handles reverse correctly) |
| Steering only, wheels still | turn 0 | ✅ |

Steering behaviour: the steering **holds its last angle** when the stick is released and only
re-centres once the drive wheels turn. R1 does nothing on its own.

## Measured dimensions
| Item | Value |
|---|---|
| Wheelbase (axle to axle) | **19.35 cm** |
| Length, tyre to tyre | 25.5 cm (frame overhangs the front tyres) |
| Width over tyres | 20.0 cm |
| Tyre width / diameter | 26 mm / 67 mm (circumference 210.5 mm) |
| Track (tyre centre to centre) | ≈ 17.4 cm (derived) |

## Turning circles (full lock, on the floor)
Measured as the diameter traced by the **inner edge of the inner front tyre**, then converted
to the rear-axle-centre radius used by the bicycle model:
`(R − track/2)² + L² = (r_inner_edge + tyre_width/2)²`, with L = 0.1935 m.

| | Inner-edge diameter | Rear-axle R | Effective δ = atan(L/R) | Reported δ |
|---|---|---|---|---|
| Left | 55 cm | ≈ 0.300 m | ≈ 32.8° | 35° |
| Right | 43 cm | ≈ 0.208 m | ≈ 42.9° | 45° |

- The left/right asymmetry is real (~10°), so right turns are tighter.
- The reported angles are ~2° (6–7 %) higher than what the wheels achieve.

### Effective wheelbase
The wheelbase value that makes `tan(δ_reported)/wheelbase` match the measured curvature:
`L_eff = R · tan(δ_reported)` → **left 0.210 m, right 0.208 m**. Both sides agree.

| `wheelbase` setting | Odometry turn rate vs measured |
|---|---|
| 0.25 (factory default, current) | ≈ 16 % too low |
| 0.1935 (measured geometry) | ≈ 8 % too high |
| **≈ 0.21 (effective)** | ≈ correct for both directions |

Measurement uncertainty is roughly ±1 cm on the diameters, so confirm 0.21 with a
return-to-start loop after changing it.

## Straight-line drift
Stick centred, 4 m run: **≈ 11.5 cm to the left**, repeated 3 times with about the same result,
so it's systematic. That's equivalent to a ≈ 0.16° steering bias (or a constant ~1.6° heading
offset). It's small, and SLAM corrects heading from the lidar anyway.

## Open items (week 2)
- Set `wheelbase` ≈ 0.21 for `base_node_A1` in our own versioned launch, then confirm with
  a return-to-start loop.
- 2 m straight-line distance test, to check `linear_scale_x` (tyre circumference vs driver).
- Check how `ekf_A1.yaml` weights `/odom_raw` vs IMU yaw (it may partly hide the wheelbase error).
- Steering centre trim, if the left drift matters.
- Full bringup: rates of `/odom_raw`, `/imu/data`, `/odom`; `tf2_echo odom base_footprint`;
  TF tree.
