# Navigation (Nav2)

Status: planning. Order: baseline, then car-aware stack; advanced planners are a stretch
goal (see `projects/slam-comparison/decisions.md`, 2026-11-28).

## Vehicle constraints
| Constraint | Value | Source |
|---|---|---|
| Min turning radius, rear-axle centre | **left 0.300 m, right 0.208 m** | Floor full-lock circles, [odometry-tests.md](odometry-tests.md) |
| Planner turning radius | **0.35 m** | Smac takes one radius, measured at the robot frame origin (mid-wheelbase): left √(0.300² + 0.097²) = 0.315 m, plus margin. Right turns can't use their tighter radius |
| Steering limits (reported) | **+35° left, −45° right** | Wheels-up sweep below; the floor gives ~33° / ~43° achieved |
| Wheelbase | 0.1935 m geometric; 0.21 m effective for odometry | odometry-tests.md |
| Rotation in place | **Impossible** (`v = 0` ignores `ω`) | Sweep below; disable Spin recovery and rotate-to-heading |
| Footprint | See below | Tape, 2026-11-28 |
| Speed limits | **0.20 m/s forward, 0.10 m/s reverse** (starting values) | = full / half stick in the joystick's low gear, the speed of the good 11-21 bags; brownout risk at higher load |
| Acceleration limits | TODO | |

### Footprint
Frame: `base_footprint` (x forward, y left). **Its origin is mid-wheelbase**, not the rear
axle: the URDF puts the rear axle at x = −0.097 and the front at +0.097.

| Point | From rear axle | x / y in `base_footprint` |
|---|---|---|
| Front bumper | +24.5 cm | x = +0.148 (+0.150 used: steered tyres reach ~+0.15) |
| Rear of frame / rear tyre edge | −3.0 / −3.35 cm | x = −0.127 / −0.131 |
| Cord loops (body width 12.5 cm, not past the tyres) | −9.0 cm | x = −0.187, y = ±0.0625 |
| Tyre outer edges | | y = ±0.100 (±0.110 used: steered tyre corners swing out about 1 cm; pivots at y = ±0.055, wheel 3.2 cm outboard) |
| Frame width | | 12.5 cm (+8 mm at the charging port), inside the tyres |

```yaml
footprint: "[[0.150, 0.110], [0.150, -0.110], [-0.131, -0.110], [-0.187, -0.065], [-0.187, 0.065], [-0.131, 0.110]]"
```
Convex: a rectangle over the tyres with a chamfered tail that covers the cord loops (so
reversing doesn't snag them). No padding included; set `footprint_padding` separately.

## `cmd_vel` → steering (wheels-up sweep, 2026-11-28)
Script: `robot/tests/steer_map.py` (chassis driver only; holds each (v, ω) for 1.5 s and averages
the last 0.5 s of `/vel_raw`). Battery 12.5 V.

- The driver passes `angular.z` straight to the board (`set_car_motion`). The **firmware uses
  a bicycle model**: δ = atan(ω·L/v) with **L ≈ 0.19 m**. The reported δ matches that within
  1–2°, in integer degrees.
- **Hard clamp at +35° / −45°**, so curvature commands beyond the lock saturate silently and
  asymmetrically.
- **Reverse is handled correctly**: +ω while reversing steers right (REP 103 yaw rate).
- **`v = 0`, `ω ≠ 0`: no steering response.**
- Firmware L ≈ 0.19 but effective L ≈ 0.21 on the floor (the wheels achieve ~2° less than
  reported), so the **robot turns ~10% less than commanded** in the linear range. Closed-loop
  path tracking absorbs this; an open-loop model (MPPI) should use the effective value.
- Reported wheel speed tracks the command (free-spinning; at saturation it reads a bit high).

| v (m/s) | ω (rad/s) | δ reported | δ bicycle, L = 0.1935 |
|---|---|---|---|
| 0.10 | ±0.2 | ±21° | ±21.2° |
| 0.10 | +0.4 / −0.4 | +35° (clamp) / −37° | ±37.7° |
| 0.20 | ±0.2 | ±10° | ±11.0° |
| 0.20 | ±0.7 | ±34° | ±34.1° |
| 0.20 | −1.0 | −44° | −44.1° |
| any | larger ω | +35° / −45° | — |

## Planned stack (car-aware)
- Planner: Smac Hybrid-A\* (`minimum_turning_radius: 0.35`; Dubins first, then Reeds-Shepp with a reverse penalty).
  Smac State Lattice as a second option (generate primitives for 0.30 m; the installed
  samples are only 0.5 m and 1 m at 5 cm).
- Controller: Regulated Pure Pursuit (`allow_reversing`, no rotate-to-heading); MPPI
  Ackermann as the alternative.
- Installed on the robot (Humble 1.1.18): Smac 2D/Hybrid/Lattice, RPP, MPPI, DWB, collision
  monitor, waypoint follower. **TEB is not** (only in Yahboom's Kilted container), so the
  factory `navigation_teb_launch.py` won't run as-is. **Smac `debug_visualizations`
  (search expansions) is not in 1.1.18.**
