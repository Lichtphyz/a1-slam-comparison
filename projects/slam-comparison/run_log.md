# Run log

Commit IDs in this log are from before the repo moved here; [docs/commit-ids.txt](../../docs/commit-ids.txt) has the new ones.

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

## 2026-12-14: video course runs (Nav2 on the robot, live SLAM, Lichtblick on the laptop)

Filmed for a project video; not part of the evaluated results. Config D live (`D_rtabmap_icp_rgbd.yaml`), M2 stack
(`stack:=hybrid sensors:=both localization:=external`, `extra_params` `demo_relaxed_depth.yaml`), started as
in `docs/demo.txt` step 5 (run by Claude over ssh). Robot clone at `35bc27e` plus `demo_relaxed_depth.yaml`
(same as the repo's, md5 checked); `send_goals.py` from `~/a1-tools/` (this repo's version with `--start`).
Home network, laptop on dock Ethernet; Lichtblick view `viz/lichtblick/demo_post.json`, screen and phone
video recorded by the user. New block obstacles around the course. Battery 11.3 V before, 11.0 V after.

| Run ID | Date | Scenario | Route | Bag file | Git commit | Notes |
|---|---|---|---|---|---|---|
| VID_0 (no bag) | 2026-12-14 17:31 | Video test | S → H1, H2, toward W3 | none | `35bc27e` (robot) | Stopped by the user after H2. An obstacle too close to H1 was hit. Many pauses near the doorway: Nav2's costmaps dropped ~5 sensor messages/s ("earlier than all the data in the transform cache"), caused by the laptop republishing `/tf_static` (`viz/static_tf_repeat.py`; 163 drops per 30 s with it, 0 without). Logs on the robot: `~/demo_logs_20261214_1733/` |
| NAV_VID_1 | 2026-12-14 17:45 | Video run, fresh map started on H2 | `--start H2:90 --marks H1:90 W1:90 W2:180 W3:180 S:0 H1:-90 H2:-90` | `NAV_VID_1_20261214_1745` (118 MB, 145.2 s; copied to the PC, md5 checked) | `35bc27e` (robot) | All 7 goals reached in 2 min 10 s (26.0, 11.1, 9.9, 10.7, 35.4, 22.3, 14.9 s). 0 costmap drops, 0 "collision ahead", 0 recoveries, SLAM never froze. **Leaving W3 in reverse** (blocks between W3 and S), a wheel lost traction and spun in the air for several seconds, then the robot carried on by itself: atypical, **cut it from the video**. Topics: the nav-trial list plus `/demo/rgb/compressed`, `/demo/depth/compressed` (~7 Hz), `/voltage`. Map `/data/rtabmap/DEMO_D_20261214_174332.db` (66 MB); logs `~/demo_logs_20261214_1745/` |
| NAV_VID_2 | 2026-12-14 18:04 | Video run, fresh map started on H2; **planner turning radius 0.42 m** (`src/a1_nav/config/stack_hybrid.yaml` as in this repo since 2026-12-14, copied into the robot clone) | same as NAV_VID_1 | `NAV_VID_2_20261214_1804` (117 MB, 142.3 s; copied to the PC, md5 checked) | `35bc27e` + the 0.42 m `stack_hybrid.yaml` (robot) | All 7 goals reached in 2 min 8 s (27.2, 11.9, 11.7, 14.2, 23.3, 29.2, 11.0 s). One stop on W2 → W3 (~18:05:17): "collision ahead" ×2, controller patience exceeded ×1, one plan failed ("Starting point in lethal space"); recovered by itself in ~8 s. 0 costmap drops, no backup/spin recoveries, SLAM never froze, no wheel spin. Battery 10.9 → 10.8 V. Map `DEMO_D_20261214_180304.db`; logs `data/bags/nav_logs_20261214/demo_logs_20261214_1804/`. User: much smoother than NAV_VID_1, no major issues, fewer re-adjustments. |

## 2026-12-04: final course bags R-A and R-B (laundry room + hallway)

Course, marks and protocol: `ground_truth/protocol.md`, `ground_truth/`
(marks on the 0.361 m tile grid, survey checks within 2 mm, pointer 0.133 m ahead of
`base_footprint`, stop sheets in `stops.csv`; scans of the sheets: `data/eval/stop_sheets_AB.pdf`).
Recorded by the user, teleop, low gear; robot repo at `9f17980` (main), fixed EKF (wheel-speed
gate off, `/odom` 30 Hz), joystick `xspeed_limit` 0.6. Obstacle: canopy bag with an item stacked
on top (~0.45 m, ends 0.23 m). Doors: laundry↔hallway fully open against the top wall, others
shut (**except RA_1: a door near W1 open**, visible on all maps). Operator mostly behind the
obstacle in R-A; in R-B in the hallway (on the steps where possible), mostly still while the
robot drives, moving during stops. Robot placed flush on S at every start. All bags: 16 topics,
camera 24.5–24.7 Hz, `/odom` 30.0 Hz, `/scan` 10.0 Hz, `/tf_static` 4 messages (checked with
`ros2 bag info`). Copied to the PC with md5 checks; R-A also on the USB drive (R-B USB pending: space).

| Run ID | Date | Scenario | Route | Bag file | Git commit | Notes |
|---|---|---|---|---|---|---|
| RA_1 | 2026-12-04 10:27 | Final course | R-A: S→W1→W2→W3→S, one CCW lap | `RA_1_20261204_1027` (7.7 GiB, 218.7 s) | `9f17980` | Door near W1 open (this take only). W3: stopped, reversed, re-parked. Battery 12.5 V before |
| RA_2 | 2026-12-04 10:34 | Final course | R-A | `RA_2_20261204_1034` (9.0 GiB, 254.2 s) | `9f17980` | W1 heading ~10° off |
| RA_3 | 2026-12-04 10:42 | Final course | R-A | `RA_3_20261204_1042` (7.9 GiB, 223.7 s) | `9f17980` | W1 and W2 small reverse to re-park; W3 off to one side (ring 2) |
| RB_1 | 2026-12-04 11:00 | Final course | R-B: S→H1→H2→3-pt turn→H1→W1→W2→W3→S | `RB_1_20261204_1100` (13.0 GiB, 366.5 s) | `9f17980` | Battery 12.1 V before, 12.0 after |
| RB_2 | 2026-12-04 11:10 | Final course | R-B | `RB_2_20261204_1110` (16.3 GiB, 459.7 s) | `9f17980` | Operator walked behind the robot near H1; on the steps at H2 |
| RB_3 | 2026-12-04 11:21 | Final course | R-B | `RB_3_20261204_1121` (14.7 GiB, 414.6 s) | `9f17980` | Front-right wheel locked (scrubbed) in the right turn into the hallway, rear wheels kept driving (wheel speed from the rear motor encoder, yaw from the IMU, so little effect expected); 3-point turn the other way; W3 turn too tight. Battery 11.8 V after → charged |

## 2026-12-04 afternoon: fast-turn (FT) and tower (TW) bags

Same course, marks and stop-sheet protocol as R-A (laundry loop), loop obstacle in place for FT,
replaced by the tower row for TW. **From FT_L on: proportional low-gear steering** (`yspeed_limit`
0.225, in the bringup launch since 14:35; decisions 2026-12-04); R-A/R-B used full-lock steering.
Robot repo `9f17980`. Stop sheets: `data/eval/stop_sheets_FT.pdf`, `stop_sheets_TW.pdf` (TW_2 only; TW_1 rows filled in but the bag is discarded) →
`ground_truth/stops.csv`. Copied to the PC over the home-LAN Ethernet (robot `192.168.4.43`,
24–53 MB/s) with md5 checks; not yet on the USB drive (space).

| Run ID | Date | Scenario | Route | Bag file | Git commit | Notes |
|---|---|---|---|---|---|---|
| FT_L (discarded) | 2026-12-04 14:44 | Fast turns | R-A | `FT_L_20261204_1444` (4.9 GiB, 139 s) | `9f17980` | **Not used:** a door open, and driven too fast. Not copied |
| FT_L | 2026-12-04 14:47 | Fast turns: low gear, ~45% throttle, proportional steering | R-A loop, stops W1–W3 | `FT_L_20261204_1447` (8.6 GiB, 242.9 s) | `9f17980` | **Wheel odometry failed** at this crawl speed (1.8 m off at the end; B1/D within 2 cm of every mark). Stop matching uses D's pose since |
| FT_P | 2026-12-04 14:53 | Fast turns: low gear, full throttle, proportional | R-A | `FT_P_20261204_1453` (5.8 GiB, 164.1 s) | `9f17980` | |
| FT_H1 | 2026-12-04 14:59 | Fast turns: high gear, ~half throttle (full lock in turns) | R-A | `FT_H1_20261204_1459` (5.6 GiB, 158.6 s) | `9f17980` | Left W3 too fast by accident (near FT_H2 speed at first). W1 miss 3.1 cm |
| FT_H2 | 2026-12-04 15:04 | Fast turns: high gear, more throttle | R-A | `FT_H2_20261204_1504` (4.7 GiB, 135.8 s) | `9f17980` | Hard to control; ruler-measured misses W1 8 / W2 4 / W3 4 cm; final S dy 2.3 cm |
| TW_1 (discarded) | 2026-12-04 17:06 | Towers, loop | TW route | `TW_1_20261204_1706` (64 MiB, 527 s) | `9f17980` | **No camera data:** the camera driver had stopped publishing (node alive, 0 Hz) some time after 15:04. Fixed by Robot Stop + Bringup. Not copied |
| TW_S1 | 2026-12-04 17:20 | Towers, square-on approach | Parked ~3 tiles beside the row, facing it; slow approach to ~20 cm, back away | `TW_S1_20261204_1720` (1.8 GiB, 54.2 s) | `9f17980` | Box moved temporarily for this take. Camera 23.6 Hz |
| TW_2 | 2026-12-04 17:31 | Towers, loop (redo of TW_1) | S→W1→W2→W3→S CCW, 3-point turn past W1, W3→W2→W1 CW, park on S | `TW_2_20261204_1731` (15.6 GiB, 439.6 s) | `9f17980` | Towers T0–T6 (3.5–24.5 cm, 7×7 cm) on the x = −1 tile line, forward +2.0…−1.0 in half tiles (`objects.csv`). Long straight approaches to the row instead of tight turns. Operator on a stool in the inside corner behind-right of S |

## 2026-12-04 evening: nav trials B1 vs D (Nav2 on the robot, live SLAM)

Protocol: decisions.md 2026-12-04 (nav trials) and `docs/navigation.md` ("SLAM-comparison nav trials").
M2 stack (`stack:=hybrid`); fresh live SLAM per run, started with the robot placed on S (carried, not
driven, from D_1 on); goals `send_goals.py --marks H1:-90 H2:-90 W3:-90 S:0 --wait --pass-through H1`
(full output per run: `ground_truth/nav_send_goals_20261204.txt`); tape dx/dy at H2, W3, S on the nav sheet
(`ground_truth/nav_sheet.pdf`; transcribed 12-05 to `ground_truth/nav_trials.csv`). Robot on the travel router;
from 0c on run over plain ssh with the long-running nodes detached (`setsid nohup`), no remote desktop.
Bags: no camera images; costmaps recorded from D_1 on. Copied to the PC (`data/bags/`, RTAB-Map
databases in `data/rtabmap/`, node logs in `data/bags/nav_logs_20261204/`) over the travel router, md5 checked.

**Camera:** dropped off the robot's USB hub at ~20:2x (not in `lsusb`); robot rebooted, camera moved from
the hub to a Jetson USB port directly: 24 Hz after. (Second camera failure of the day: TW_1, 17:06.)

| Run ID | Time | Config | Towers | Bag | Robot commit | Result | Notes |
|---|---|---|---|---|---|---|---|
| NAV_D_0 (shakedown) | 20:46 | D | T0–T6 row | `NAV_D_0_20261204` (143 MiB) | `19ab826` | H1 ✓, H2 ✗ | H2 "Goal pose is out of costmap!" ×3 (global costmap sized to D's live map; slow reverse = recovery); controller missed 20 Hz ×126. → rolling 10 × 10 m global costmap, controller 10 Hz (`24a4847`) |
| NAV_D_0b (shakedown) | 20:54 | D | T0–T6 row | `NAV_D_0b_20261204` (133 MiB) | `24a4847` | H1 ✗, H2 ✗ (stopped 2.25 tiles short) | Remmina remote desktop open: gnome-remote-desktop ~60 % CPU; 312 missed loops, 80 "collision ahead", "start in lethal space". → plain ssh, detached nodes |
| NAV_D_0c (shakedown) | 21:04 | D | T0–T6 row | `NAV_D_0c_20261204` (475 MiB) | `24a4847` | H1 ✓, H2 ✓ (14 cm short), W3 ✗, S ✓ (11 cm short) | W3: stopped at the hallway doorway (28 "collision ahead", patience exceeded; a floor shadow there); 16 map → odom "extrapolation into the future". → `transform_tolerance` 0.5 s, costmaps in the bag (`22137a7`) |
| **NAV_D_1** | 21:18 | D | T0–T6 row | `NAV_D_1_20261204` (426 MiB) | `22137a7` | 4/4 | H1 26.9 s, H2 15.2 s, W3 119.9 s (~25 s repositioning over W3), S 21.5 s. No transform errors; 37 "collision ahead"; 581 missed 10 Hz loops. Much smoother than the shakedowns, some overshoot at goals |
| **NAV_B1_1** | 21:30 | B1 | T0–T6 row | `NAV_B1_1_20261204` (412 MiB) | `09571af` | 4/4, **drove through the tower row** | H1 21.5 s, H2 8.6 s (20 cm short), W3 51.5 s, S 12.9 s. "Very confident"; 0 "collision ahead", 338 missed loops. Phone video of the collision |
| **NAV_D_2** | 21:47 | D | T2, T5, T6 only | `NAV_D_2_20261204` (306 MiB) | `09571af` | 4/4, **went around (left), no contact** | H1 20.5 s, H2 12.6 s, W3 86.0 s, S 35.3 s |
| **NAV_B1_2** | 21:55 | B1 | T2, T5, T6 only | `NAV_B1_2_20261204` (200 MiB) | `09571af` | 4/4, **avoided T5/T6, hit T2** | H1 16.9 s, H2 8.7 s, W3 46.3 s, S 16.8 s. Phone video of the contact |
| **NAV_D_3** (extra, low barriers) | 22:10 | D | 3 low barriers placed to force detours, incl. on D_2's path (layout: user's photos, to add) | `NAV_D_3_20261204` (261 MiB) | `09571af` | 4/4, **2 clips + drove through the last barrier** | H1 23.3 s, H2 11.3 s, W3 78.2 s, S 18.0 s. Avoided some barriers; clipped the first on the way back from H2 (tight turn), a wheel lightly near W3, drove through the barrier near S after slowing. 15 "collision ahead", 498 missed loops, local costmap cleared 5× and global 3× by recoveries. Bag check: before the clears at ~22:12:50 and ~22:13:38 the depth marks of a barrier next to the robot were in the local costmap, after the clear they were gone (camera can't see it at the side or close up); near S no clear, the barrier stayed marked |
| NAV_D_4 (extra, low barriers, VoxelLayer) | 22:32 | D | same as D_3 (reset) | `NAV_D_4_20261204` (27MiB) | `f6266c0` | ✗ (H1, H2 failed; stopped) | Depth layer as 3D VoxelLayer + near-robot recovery clears. Two phantom blobs at the robot's nose from the first second (low depth noise the 3D rays never clear; not in D_3), 53 "collision ahead", 121 missed loops, crept ~16 cm; back-up recovery reversed into the barrier behind S. → depth layer back to 2D |
| **NAV_D_5** (extra, low barriers) | 22:40 | D | same as D_3 (reset; all barriers > 7 cm) | `NAV_D_5_20261204` (161 MiB) | `35bc27e` | 4/4, **1 contact** (a barrier near W3); went around the barrier behind S | 2D depth layer + recovery clears keep 1.5 m around the robot (only change vs D_3). H1 21.7 s, H2 11.6 s, W3 78.0 s, S 65.6 s (D_3: 18.0 s straight through). 46 "collision ahead", 673 missed loops, 10 near-robot clears, 1 wait, 1 back-up (~47 s into the W3 leg), 1 "start in lethal". Marks near the robot survived the clears. Contact was driving forward on the approach to W3 (not during the back-up), with the barrier marked near the robot; cause to check (approach to a goal near a barrier, as at S in D_3?). Phone video of most of the run |

Robot commits: `22137a7` → `09571af` changed only `send_goals.py`'s exit (no nav config change), so all four
trials ran the same nav config. Pair 2 layout: T2 (forward +1.0 tile), T5 (−0.5), T6 (−1.0) on the x = −1 tile
line as in `objects.csv`, other towers removed; same for D_2 and B1_2. "Missed loops" = controller_server
"Control loop missed its desired rate" warnings; they occur with B1 too, so not only D's load (to investigate).
Phone clips: times/names to add.

## 2026-11-21: mock-up driving bags

Common to all rows below unless noted: Yahboom factory stack via Robot Bringup (IMU axis patch,
factory wheelbase 0.25, factory camera TF, camera tilt 8.5° down); raw images, no `/points`; same
16 topics as S01; sqlite3; recorded to robot `/data/bags`, copied over Ethernet 2026-11-21 (md5 verified).
Lighting: relatively low warm overhead light, other lights off to the side (indirect), except H01.
Steering: Yahboom default (full-lock-or-nothing) for D01; from L01 on, the joystick node was restarted
with `yspeed_limit 0.225` (proportional 0–45° at slow gear only).

| Run ID | Date | Scenario | Route | Bag file | Git commit | Notes |
|---|---|---|---|---|---|---|
| D00 | 2026-11-21 18:55 | Distance scale | 2 m line | `2m_LINE_TEST20261121_1855` | `3f9594e` | **Discarded, deleted.** Test went wrong, and Ctrl+C didn't reach the recorder (stopped remotely, 179 s) |
| D01 | 2026-11-21 19:04 | Distance scale | Straight 2 m along a tape line | `2m_LINE_TEST20261121_1904` (925 MiB, 27.4 s) | `3f9594e` | Brief pause at ~1.9 m; final 2.00 m ±1–2 cm. Cam 22.9 Hz |
| L01 | 2026-11-21 19:30 | Loop | One lap, start/end on X | `loop1_20261121_1930` (1.5 GiB, 45.3 s) | `3f9594e` | End ≈ 5–6 cm to the side of X (estimate, heading not measured). Cam 23.6 Hz |
| L02 | 2026-11-21 19:34 | Loop | Two laps (attempt) | `LOOP_220261121_1934` (1.1 GiB, 34.2 s) | `3f9594e` | **Aborted attempt, kept**, not part of the planned set |
| L03 | 2026-11-21 19:36 | Loop | Two laps, start/end on X | `LOOP_2a20261121_1936` (2.1 GiB, 60.8 s) | `3f9594e` | End ≈ 2.5 cm from start. Cam 23.7 Hz |
| F01 | 2026-11-21 19:40 | Figure-8 | Around 2 small obstacles | `FIGURE_820261121_1940` (3.6 GiB, 104.2 s) | `3f9594e` | End within ~10 cm of start (no mark). Recording ran on after the drive (stopped remotely). Cam 24.3 Hz |
| T01 | 2026-11-21 19:49 | Low obstacles | Slow approach 1.5 → 0.2 m to a row of 6 block towers | `TOWERS_A20261121_1949` (2.0 GiB, 58.3 s) | `3f9594e` | Towers 7.0 / 10.5 / 14.0 / 17.5 / 21.0 / 26.25 cm (3.5 cm blocks: 2,3,4,5,6,7.5), shortest on the right, tallest on the left. Lidar plane 17.0 cm, so 3 below, 1 borderline. Photos taken (to add). Cam 23.8 Hz |
| T02 | 2026-11-21 19:56 | Low obstacles | Driving around the towers | `TOWERS_B20261121_1956` (2.0 GiB, 57.9 s) | `3f9594e` | Start ≠ end (no drift ground truth). Cam 23.7 Hz |
| H01 | 2026-11-21 20:04 | Hallway / dead end | Slow forward into a ~2×1 m dead-end hallway, then reverse out | `HALL_SHORT20261121_2004` (2.3 GiB, 65.6 s) | `3f9594e` | Closest < 8 cm to the end wall (inside the depth minimum). **Brighter lighting.** Cam 23.9 Hz |
| X01 | 2026-11-21 20:11 | Freeform | Freeform driving | `FREE_120261121_2011_recovered` (2.3 GiB, 66.1 s) | `3f9594e` | **Robot hang during recording; robot kept driving (no command timeout).** Original db3 corrupt; **recovered, partial** (last ~14 s lost), see RECOVERY_NOTES.md in the bag folder. Voltage 11.6 → 11.4 V; faster gear with full-lock bursts, so a brownout is likely. Not part of the planned set |

## 2026-11-29: first Nav2 robot runs

Robot stack: Robot Bringup + extrinsics patch (camera fixed joint, lidar yaw 178.55°).
Map `nav_test_1` (slam_toolbox, driven by the user, not recorded). Details and analysis in
`docs/navigation.md`, "Robot runs". Bags copied to `data/bags/` (not md5-checked).

| Run ID | Date | Scenario | Bag file | Git commit | Notes |
|---|---|---|---|---|---|
| LOC_1 | 2026-11-29 14:24 | AMCL localization test, joystick driving | `LOC_1_20261129_1424` (70 MB, 260 s) | `982856d` | Factory EKF: `/odom` yaw jumps ±40° |
| NAV_1a | 2026-11-29 14:38 | M1 + AMCL, EKF patched | `NAV_1_20261129_1438` (151 s) | `982856d` | Joystick still running (sent 0.02 m/s); stall at full right lock 65–79 s |
| NAV_1b | 2026-11-29 14:55 | M2 + live slam_toolbox | `NAV_1_20261129_1455` (297 s) | `aa4dcee` | Works; reverses 37% of moving time |

## 2026-11-30: camera test bag (Config C bring-up)

Robot stack: Robot Bringup with the EKF yaw fix and the extrinsics patch, so the bag's
`/tf_static` has the calibrated camera pose (`base_link → camera_link` 0.114 / 0 / 0.108 m,
pitch 8.5°); replays need **no** TF fix. Repo on the robot at `800ab03`. Topics: the
KeyCommands camera set (scan, tf, tf_static, robot_description, joint_states, odom, odom_raw,
vel_raw, imu raw + filtered + mag, voltage, RGB + depth raw with camera_info); sqlite3.
Remote (joystick) driving. Area: today's test area (bare floor + carpets, better lit than
the 11-21 bags). Copied to `data/bags/` with `scripts/robot-sync.sh` (not md5-checked).

| Run ID | Date | Scenario | Route | Bag file | Git commit | Notes |
|---|---|---|---|---|---|---|
| V01 | 2026-11-30 17:31 | Camera / vSLAM test | One loop, then 2–3 figure 8s; each starts and ends within ~5 cm of the start point (except perhaps the last) | `C_TEST_20261130_1731` (4.0 GiB, 114.0 s) | `800ab03` | Still 0–16 s. First loop at **high speed** (16–22 s: up to 0.67 m/s, 1.55 rad/s); figure 8s from ~23 s at the remote's low speed (~0.2 m/s, turns 0.5–1.0 rad/s, near full lock). Cam ~25 Hz (RGB 2827 / depth 2796 frames) |
| V02 | 2026-11-30 18:05 | Camera / vSLAM test, slow | Two loops of the same room; turns tighter than wanted (little space) but driven slower than V01 | `C_TEST_20261130_1805` (4.4 GiB, 125.9 s) | `800ab03` | Slow throughout (~0.07–0.14 m/s, turns up to ~0.5 rad/s). Cam ~24 Hz (RGB / depth 3057 frames each). Used for C grid tuning and the first C/D replays (below) |
| V03 | 2026-11-30 21:47 | Camera / vSLAM test, slow, **/odom 30 Hz** | One slow loop | `C_TEST_20261130_2147r` (2.3 GiB, 67.1 s, **recovered**) | `800ab03` + EKF `predict_to_current_time` | Robot rebooted (cause unknown; no persistent journal) while the bag was being finalized: `_0.db3` truncated (header 688151 pages, file 639513), no metadata. Recovered on the PC by setting the header page count to the file size and copying all readable rows (21031 messages, last ~5 s lost) into `C_TEST_20261130_2147r`, then `ros2 bag reindex`. Original kept untouched as `C_TEST_20261130_2147`. `/odom` 30 Hz, cam 24 Hz |
| V04 | 2026-11-30 21:54 | Camera / vSLAM test, **/odom 30 Hz** | Slow large loop, then a faster loop | `C_TEST_20261130_2154` (5.8 GiB, 165.7 s) | `800ab03` + EKF `predict_to_current_time` | `/odom` 30.0 Hz (4970 msgs), cam 24.5 Hz (4060 RGB / depth), scan 10 Hz. **EKF glitch:** at 3.9–4.4 s a wheel slipped (pushing a paper marker); raw speed rose to 0.28 m/s and back to 0, but `/odom` kept accelerating to 0.62 m/s for 2 s, then jumped 0.64 m at 6.4 s. Smaller jumps 0.10 m at 155.9 s and 0.06 m at 159.0 s (fast loop; possibly a carpet corner). Suspect `odom0_twist_rejection_threshold: 1.542` (wheel readings rejected after the slip). Don't use paper markers under the wheels |

## 2026-11-30: Config C and D replay runs (desktop, dev container; run by Claude)

Replayed in the dev container (domain 78, localhost only) with the files at the commit
shown, no command-line parameter overrides. The V0x bags carry the calibrated
`/tf_static`, so no TF fix. Maps saved with `map_saver_cli` a few seconds **before** the bag
ends (rtabmap stops republishing `/map` after playback). Databases and logs outside git
under `/data/rtabmap/` (`gridtune/run/<run>/` for logs).

| SLAM run | Date | Config | Bag (run ID) | Params (commit) | Output | Notes |
|---|---|---|---|---|---|---|
| C-V02-2 | 2026-11-30 | C: RTAB-Map 0.23.13, `rgbd_odometry` (guess from `/odom`) + `rtabmap` | V02 `C_TEST_20261130_1805` | `src/a1_slam/config/C_rtabmap_rgbd.yaml` @ `4ab3c07` | `results/C/V02_C.pgm/.yaml` (117×87 @ 0.05 m); db `data/rtabmap/C-V02-2.db` | Visual odometry tracked 92% of 1208 frames; one connected map (82 graph nodes), 12 visual + 4 local loop closures. Visual check: room outline recognisable, walls thicker than B1, low objects visible that B1 misses; centre of the loop unknown (camera faces forward only) |
| D-V02-1 | 2026-11-30 | D: RTAB-Map 0.23.13, `icp_odometry` (guess from `/odom`) + `rtabmap`, `Reg/Strategy` 2, grid from scan + depth | V02 `C_TEST_20261130_1805` | `src/a1_slam/config/D_rtabmap_icp_rgbd.yaml` @ `4ab3c07` | `results/D/V02_D.pgm/.yaml` (117×87 @ 0.05 m); db `data/rtabmap/D-V02-1.db` | ICP odometry 100% (mean inlier ratio 0.73); one connected map (78 graph nodes), 11 visual + 66 local (lidar) loop closures (unique pairs; the `Link` table stores each link in both directions). Visual check: B1's outline and free space plus low objects from the camera. Map rotated slightly relative to B1's on the same bag: align before measuring map error |
| C-V03-1 | 2026-11-30 | C (as C-V02-2) | V03 `C_TEST_20261130_2147r` | `src/a1_slam/config/C_rtabmap_rgbd.yaml` @ `4ab3c07` | `results/C/V03_C.pgm/.yaml` (92×122 @ 0.05 m); db `data/rtabmap/C-V03-1.db` | First bag with 30 Hz `/odom`: visual odometry processed **23.1 Hz** (vs 9.8 Hz on V02 with the same file), tracked 97.7%. 39-node connected graph, 2 visual loop closures. Clean single-loop map |
| C-V04-1 | 2026-11-30 | C (as C-V02-2) | V04 `C_TEST_20261130_2154` | `src/a1_slam/config/C_rtabmap_rgbd.yaml` @ `4ab3c07` | `results/C/V04_C.pgm/.yaml` (120×135 @ 0.05 m); db `data/rtabmap/C-V04-1.db` | 23.0 Hz, tracked 95.0%; 108-node connected graph, 10 visual + 2 local loop closures. Map has **doubled / misaligned walls**; suspected cause the bag's `/odom` glitch (see V04), not yet confirmed |
| D-V04-1 | 2026-11-30 | D (as D-V02-1) | V04 `C_TEST_20261130_2154` | `src/a1_slam/config/D_rtabmap_icp_rgbd.yaml` @ `4ab3c07` | `results/D/V04_D.pgm/.yaml` (88×124 @ 0.05 m); db `data/rtabmap/D-V04-1.db` | ICP odometry 100% (mean ratio 0.72); 110-node graph, 7 visual + 109 local loop closures. Doubled walls in one corner; same suspected cause |

About 36 nodes per database have no links. They are frames taken while the robot barely
moved; RTAB-Map keeps them in the database (`Mem/NotLinkedNodesKept`) but not in the map.

Earlier C runs that day (`C-L01-1`, `C-L02-1`, `C-H01-1`, `C-CT1-1`, `C-V02-1` and the
`diag-*` databases) used the uncommitted C file or command-line overrides while the config
was being set up. They are diagnostics only, not results. The grid settings were chosen by
rebuilding the `diag-V02-nonull` grid with `rtabmap-reprocess -g2 --Grid/<param> <value>`;
the two decisive changes were ray tracing (marks the floor free) and a flat ground cutoff
instead of normals segmentation.

Config C and D runs (same pattern as B1; D uses `icp_odometry` with `-r odom:=icp_odom`):

```
CAM=/ascamera_hp60c/camera_publisher
ros2 run rtabmap_odom rgbd_odometry --ros-args --params-file src/a1_slam/config/C_rtabmap_rgbd.yaml -r rgb/image:=$CAM/rgb0/image -r rgb/camera_info:=$CAM/rgb0/camera_info -r depth/image:=$CAM/depth0/image_raw -r odom:=vis_odom
ros2 run rtabmap_slam rtabmap -d --ros-args --params-file src/a1_slam/config/C_rtabmap_rgbd.yaml -p database_path:=/data/rtabmap/<run>.db -r odom:=vis_odom -r rgb/image:=$CAM/rgb0/image -r rgb/camera_info:=$CAM/rgb0/camera_info -r depth/image:=$CAM/depth0/image_raw
ros2 bag play /data/bags/<bag_dir> --clock
ros2 run nav2_map_server map_saver_cli -f projects/slam-comparison/results/C/<name>   # before the bag ends
```

## 2026-12-01: EKF rejection-gate replay check (desktop, dev container; run by Claude)

Why: V04's `/odom` jumped 0.64 m at 4–6 s. Method: each bag's `/odom_raw` and `/imu/data`
played (`--clock`) into `robot_localization` 3.5.5 (apt, in the container) with the robot's
`ekf_A1.yaml` as of the second patch hunk (`use_sim_time` true), plus the bag's
`base_footprint → base_link → imu_link` static TFs; the output was recorded and compared
with the bag's recorded `/odom` and the wheel speed. The robot config reproduces the recorded
`/odom` (V04 end pose within 4 mm, the same glitches), so the replay is faithful. A glitch =
EKF speed more than 0.05 m/s off the wheel speed for longer than 0.15 s. The lidar confirmed
the robot was standing still during V04's first glitch (scan-to-scan median change 1–2 mm).
Scripts were in the session scratchpad and are not kept.

| Bag | Wheel distance | Robot config (gate 1.542) | Wheel gate removed | Both gates removed |
|---|---|---|---|---|
| V04 `C_TEST_20261130_2154` | 16.02 m | 18.08 m, 3 glitches (max 0.62 m/s off, 0.94 m from the gate-free path) | 16.13 m, 0 | 16.10 m, 0; yaw up to 9.7° different |
| V01 `C_TEST_20261130_1731` | 16.39 m | 18.89 m, 7 glitches | 16.65 m, 1 short (0.2 s) | 16.58 m, 1; yaw up to 14.3° different |
| NAV_M2 `NAV_M2_20261130_1503` | 16.79 m | 17.13 m, 1 short | 17.02 m, 0 | 17.01 m, 0 |

V01 was recorded at 10 Hz `/odom` (before `predict_to_current_time`), so its replay with the
30 Hz config differs from the recorded `/odom` by up to 0.3 m; the gate effect is the same.
Result: the wheel gate removed on the robot (decisions.md 2026-12-01). **Bags recorded before
2026-12-01 ~13:00 carry the gated `/odom`**; replays of them inherit its glitches.

## 2026-12-07: two checks while editing the report
- **Config A's 197 cm on FT_L is not a valid result without a re-run.** That replay was starved (270 "message queue
  starved" warnings in `A/play.log`, pose gaps up to 2 s at about 47–70 s, marked LAGGED in `summary/table.md`), so the
  error can't be blamed on the gyro fault. It is not in the report. RA_1's A replay has the same warnings (289) but
  isn't flagged; its 3.2 cm is in the report's R-A average.
- **Nav2 controller rate in the trials:** set to 10 Hz, ran at 5.2–5.3 Hz in all four (B1_1 5.19, B1_2 5.29, D_1 5.34,
  D_2 5.32). Method: 1 / mean gap between `/cmd_vel_nav` messages (`cmd_t` in `data/eval/nav/NAV_*.npz`), leaving out
  gaps of 1 s or more. One-off calculation, not in an eval script.

## 2026-12-05: FT_L IMU-gate replay check (desktop, dev container; run by Claude, user's OK)

Why: FT_L's `/odom` heading ended 41° off D (107° at worst); hypothesis was the EKF's IMU rejection gate. Method:
`eval/replay_ekf.sh` played FT_L's `/odom_raw` + `/imu/data` + static TFs (`--clock`) through robot_localization 3.5.5
with the robot's `ekf_A1.yaml` (vendor copy + `docs/patches/robot_localization-ekf-a1-imu-yaw.patch`,
`use_sim_time` true), once as is and once without `imu0_twist_rejection_threshold`; outputs in
`data/eval/odom_check/FT_L_ekf_{gate,nogate}` (bags) and `FT_L_ekf_replays.npz`. Heading sources from the bag:
`eval/imu_dump.py` (also FT_P, FT_H1, RA_1). Analysis: `fast_turn_analysis.ipynb`, "FT_L heading loss".

| Source | Max error vs D | End error vs D |
|---|---|---|
| Recorded `/odom` | 107.2° | −41.2° |
| EKF replay, gate (robot config) | 107.2° (within 0.3° of recorded) | −41.2° |
| EKF replay, no IMU gate | 107.2° (within 1° of gated) | −41.2° |
| Raw gyro integral | 107.1° | −40.9° |
| Wheel model (`/odom_raw`) | 9.2° | −1.8° |

Result: the gate is not the cause; nothing changed on the robot. The raw gyro picks up an offset equal to minus the
true turn rate during slow steady turns (automatic zero-rate calibration upstream of ROS; firmware or
`Rosmaster_Lib`, not confirmed). First no-gate attempt discarded: the gated run's EKF node was still running and
published into it (cleanup fixed in the script).

## 2026-12-01: live sensor and SLAM diagnostics at the university (robot; run by Claude)

**Diagnostics, not project data.** Robot static in a university room, on its hotspot (5 GHz ch 36),
PC on it through the USB Wi-Fi dongle; Robot Bringup + Camera + Mux restarted 18:4x after a USB
reseat; speech module unplugged 18:47. Robot repo at `8633d49`. Configs live with
`use_sim_time:=false`, otherwise the same nodes/params/remaps as `eval/replay_one.sh`. Bags in
`/data/bags/` and outputs in `/data/eval/live_20261201_*/` **on the robot only (not yet copied)**.

| Run ID | Time | What | Bag | Result |
|---|---|---|---|---|
| DX01 | 18:46 | No SLAM, 30 s, standard topic list | `NETTEST_NOSLAM_20261201_1846` (969 MiB, 29.2 s) | Cam **22.6 Hz** (658 RGB / 658 depth), `/odom` 30.0, scan 10.0, IMU 10.0 Hz; 0 USB errors; CPU 20–35 %/core |
| DX02 | 18:50 | **B1 live** + 30 s bag (adds `/icp_odom`, `/odom_info`, `/map`) | `LIVE_B1_20261201_1850` (29.3 s) | `/icp_odom` **10.0 Hz** (294), cam 23.0 Hz (673), `/odom` 30.0 Hz; 0 USB errors; CPU 30–45 %/core |
| DX03 | 18:51 | **C live** + 30 s bag (adds `/vis_odom`, `/odom_info`, `/map`), facing a blank wall | `LIVE_C_20261201_1851` (29.3 s) | **Cam 4.0 Hz** (117 RGB / 117 depth) for every subscriber, `/vis_odom` 4.0 Hz (PC saw 4.3 Hz); `/odom` 30.0 Hz. C's processing only 74 ms/frame (max 122), frame age 308 ms; CPU 13–38 %/core |
| DX04 | ~19:3x (robot clock: 1969-12-31 16:12) | Manual joystick circuit of the classroom, camera bag (KeyCommands topic list) | `Classroom_19691231_1612` (1.2 GiB, 311.2 s) | **Camera 2.6 Hz** (812 RGB / 805 depth): a `ros2 topic hz` on `rgb0/image` was still running, so 2 camera subscribers → multicast throttle. scan 10 Hz (3114), `/odom` 30 Hz (9337), IMU 10 Hz. **Timestamps wrong:** the robot had restarted ~18 min before (cause unknown, user to confirm) and came up at the 1970 epoch (no RTC time, no NTP on the hotspot). Lidar/odometry usable for A/B1 replay only |

**Why C was slow (tested afterwards, no SLAM, robot facing a pillar):** with 0 extra subscribers the
camera ran at 24.9 Hz and the robot's Wi-Fi sent 26 KiB/s; with **3 plain subscribers on the robot**
it fell to **2.8 Hz** while the Wi-Fi sent **~5 MB/s**. With more than one subscriber, CycloneDDS
multicasts the images, and the hotspot sends multicast over the air at its lowest rate. Camera and
TF timestamps were fine (≤ 5 ms old, TF 30 Hz). Bags with only the recorder subscribed are not
affected. Fix (CycloneDDS `AllowMulticast spdp`) planned for 12-02; until then, no camera image
views while recording.

Also seen: the robot's USB hub dropped the camera 3 times on 12-01 (15:50, 16:22, 18:25) and the
speech module repeatedly since 11-28, with no handling; and the RTL8822CE Wi-Fi driver dumps its
TX rings every 2 s in hotspot mode (since 15:29 on 12-01).

## 2026-12-02: DDS multicast and Jetson power-mode diagnostics (robot; run by Claude)

**Diagnostics, not project data.** Robot static at home, PC on the wired link; robot repo copy
`~/a1-eval` at `8633d49`; scripts and logs in `/tmp/ddstest/` on the robot (gone after reboot),
replay outputs in `/data/eval/clocks_*` and `/data/eval/power/` on the robot. Robot clock was ~1 day
behind at boot; set from the PC first.

**DDS (camera only, 3 extra image subscribers on the robot, CycloneDDS 0.10.5):**

| Robot network | `AllowMulticast` | Camera | IP multicast out | Cyclone's interface verdict |
|---|---|---|---|---|
| Home Wi-Fi (client) | default | 24.9 Hz | — (Wi-Fi TX 0) | `wireless`, "presumed flaky multicast, use for SPDP only" |
| Home Wi-Fi (client) | `spdp` | 24.9 Hz | — (Wi-Fi TX 0) | — |
| Hotspot (AP), no client | default | 24.8 Hz | **≈ 24 MB/s** | no `wireless` tag, "presumed robust multicast support, use for everything" |
| Hotspot (AP), no client | `spdp` | 24.9 Hz | 0 | — |

With no client the radio drops the multicast, so the camera isn't slowed; on 12-01 the PC's dongle
was associated and the AP sent it at its lowest rate (→ ~3 Hz). Not re-tested with a client (the PC's
only other link was its internet). Details: docs/networking.md *ROS link*.

**Power mode / clocks (replay of V04 `C_TEST_20261130_2154`, configs at `8633d49`):**

| Setting | C rate | C lost | C VO time (median) | D rate / lost | Board power (VDD_IN avg) |
|---|---|---|---|---|---|
| MAXN_SUPER (default governor) | 7.3–7.4 Hz | 7.1–7.6 % | 66 ms | 10.0 Hz / 0 % | 6.2 W |
| MAXN_SUPER + `jetson_clocks` | 8.8 Hz | 6.1 % | 57 ms | — | — |
| 25W | 6.8 Hz | 7.9 % | — | 10.0 Hz / 0 % | 6.1 W |
| 15W | 7.1 Hz | 7.3 % | — | 10.0 Hz / 0 % | 6.1 W |

The robot was already in MAXN_SUPER (mode 2). Power modes cap peak clocks and this load never
reaches the caps, so rates and power barely change. C's visual odometry needs only ~66 ms/frame
(~15 Hz possible) yet outputs ~7 Hz in replay: about half the frames never reach it (bag playback +
RGB/depth sync on the Jetson), not CPU.

**Live C on top of Robot Bringup (no bag, robot static):** camera 24.9 Hz, `/odom` 30 Hz, C received
~16.6 frames/s (22 ms each), board power 5.5 W without C → 6.4 W with C, mean CPU ~36 %/core; same
in 15W. But **every frame was lost**: only 4–13 visual features (needs 20), so the robot faced a
blank wall or a dark room. Live tracking rate with a real scene is still to be measured.

**Live C re-run, room light on (same script, MAXN_SUPER only, robot static):** camera 24.9 Hz,
`/odom` 30 Hz, **C `vis_odom` 7.6 Hz, 0 of 304 frames lost**, VO time median 87 ms (p90 94 ms;
more features than the dark run, so slower per frame than the replay's 66 ms), board power
5.5 W → 7.3 W with C, mean CPU 41 %/core. So live C runs at about the replay rate on the Jetson.
Not yet measured while driving.

**DDS fix applied (user OK'd):** `AllowMulticast spdp` in the robot's `~/.bashrc` and in
`robot/robot-link.sh`; details and checks in docs/networking.md *ROS link*. Power mode left at
MAXN_SUPER (the default; the robot was in it before these tests).

## 2026-11-28: extrinsics calibration bags (camera pitch/roll/height, camera + lidar yaw)

Protocol: `docs/calibration.md`, "Extrinsics test". Robot facing a flat woodgrain wall, both
left tyres against a reference. Distances are front tyre (tread front) → wall surface
above the baseboard (baseboard 1.2 cm thick, < 8 cm tall, so below the lidar plane). Both
tyres read the same at every pose. Yahboom factory stack via Robot Bringup (same as 11-21:
factory camera TF, tilt 8.5° down, hinge untouched); camera warmed up ≥ 5 min. Topics: scan,
tf, tf_static, robot_description, joint_states, imu raw + filtered, voltage, RGB + depth raw
with camera_info; sqlite3; 25 s via `timeout -s INT`. Chair leg ≈ 75 cm right of centre,
15 cm from the wall (outside the camera view at C2/C3, at its edge at C1; visible to the
lidar). Battery 11.8 → 11.5 V, charger not connected. **Recorded by Claude at the user's
request** (the user placed and measured). Copied over Wi-Fi to `data/bags/`, md5 verified.

| Run ID | Date | Scenario | Route | Bag file | Git commit | Notes |
|---|---|---|---|---|---|---|
| C2 | 2026-11-28 20:10 | Extrinsics calibration | Static, 71.2 cm (70.0 to the baseboard face + 1.2) | `CALIB_C2_20261128_2010` (804 MiB, 24.3 s) | `e81510e` | Squared with the level, set with the carpenter's square flipped both ways (4 mm apart at 70 cm; midpoint used). Lidar ahead 0.830 m (expected 0.837) |
| C1 | 2026-11-28 20:18 | Extrinsics calibration | Static, 116.3 cm | `CALIB_C1_20261128_2018` (795 MiB, 24.2 s) | `e81510e` | Level too short to reach: **squared by matching the two tyre distances only** (robot turned slightly until equal). Lidar ahead 1.277 m (expected 1.288) |
| C3 | 2026-11-28 20:27 | Extrinsics calibration | Static, 91.3 cm, re-placed | `CALIB_C3_20261128_2027` (801 MiB, 24.3 s) | `e81510e` | Fresh placement against the level. First noted as 71.3 cm; lidar (1.034 m) showed ≈ 91 cm, re-measured 91.3 cm |

## 2026-12-01: Jetson compute replay (robot, no container; run by Claude)

`eval/run_bag.sh C_TEST_20261130_2154 /data/eval/jetson C D B1 A` on the robot (Jetson Orin
Nano Super, RTAB-Map **0.21.10** and slam_toolbox 2.6.10 from apt, Fast DDS, domain 79
localhost only), from a copy of `eval/pipeline` at `f9a16f2` in `~/a1-eval` (`REPO=~/a1-eval`),
nothing else running (fresh boot, no bringup). Bag V04 (166 s, real-time replay). Outputs and
`tegrastats_V04.log` in `/data/eval/jetson/` on the robot. CPU 100 % = one core (6 cores).

| Config | CPU mean / peak | Peak RAM | Odometry rate | Tracking lost | Closures (global + prox) |
|---|---|---|---|---|---|
| A | 7 % / 35 % | 56 MB | — | — | — |
| B1 | 43 % / 206 % | 387 MB | 10.0 Hz | 0 % | 0 + 98 |
| C | 85 % / 204 % | 591 MB | **7.4 Hz** (desktop 23.4) | **7.3 %** (desktop 3.4) | 8 + 9 |
| D | 63 % / 221 % | 545 MB | 10.0 Hz | 0 % | 5 + 99 |

C's visual odometry keeps up with only ~30 % of the ~24 Hz camera on the Jetson, so it tracks
worse than in the desktop replay; live C needs slow driving. Not yet separated: Jetson CPU vs
RTAB-Map 0.21 vs 0.23. The summary table's header line says "Desktop replay" (hard-coded);
these are Jetson numbers.

## 2026-12-01: evaluation pipeline dry run (desktop, dev container; run by Claude)

`eval/run_bag.sh <bag> /data/eval/dryrun` (all four configs, one after another) on V03, V02
and V04, at `ef673ab` (pipeline, eval/pipeline branch) with the configs as merged in #31/#32.
Purpose: test the one-step-per-bag plumbing before the final bags, not results. Outputs
under `/data/eval/dryrun/<bag>/` (summary/table.md, stops.csv, traj.png, maps.png).

| Bag | A path / CPU | B1 lost / closures | C lost / closures / rate | D lost / closures | Odometry path |
|---|---|---|---|---|---|
| V03 `C_TEST_20261130_2147r` (67 s) | 4.99 m / 2 % | 0 / 0 global + 30 prox | 1.7 % / 2 + 2 / 23.3 Hz | 0 / 2 + 30 | 4.51 m |
| V02 `C_TEST_20261130_1805` (126 s) | 10.76 m / 2 % | 0 / 0 + 70 | 3.9 % / 12 + 11 / 23.4 Hz | 0 / 12 + 68 | 9.28 m |
| V04 `C_TEST_20261130_2154` (166 s) | 20.57 m / 2 % | 0 / 0 + 86 | 3.4 % / 8 + 13 / 23.4 Hz | 0 / 7 + 88 | 18.07 m |

Desktop CPU (100 % = one core), mean: A ~2 %, B1 14–19 %, C 57–67 %, D 18–24 %; peak RAM
A 55 MB, B1 ~440 MB, C/D up to ~765 MB. Not Jetson numbers.

Findings (to look at before the final bags):
- **A on V02: doubled, rotated room** in the map (a second copy of the room at an angle).
  A on V03/V04 looks clean. Not yet known whether this is V02's tight turns, its 10 Hz
  `/odom` (pre-`predict_to_current_time`), or the replay setup.
- **C on V04 diverges** after the second loop (yaw ~50° off at the later stops; map doubled
  and star-shaped). V04 also has the EKF glitch at 4–6 s (fixed on the robot 12-01), so this
  bag can't separate the two causes.
- **B1/D jump the wrong way at V04's EKF glitch** (stop 1: B1/D y ≈ −0.55 m, A ≈ +0.03 m,
  odometry +0.39 m, true ≈ +0.06 m). The ICP odometry takes its guess from `/odom`.
- Map frames differ per config (slam_toolbox's map is rotated relative to RTAB-Map's),
  so trajectories overlay only after alignment; traj.png is a sanity view, not a figure.

## 2026-11-26: SLAM replay runs (laptop, dev container)

Replayed with `ros2 bag play <bag> --clock` (domain 77, localhost only), SLAM node
with `use_sim_time:=true`, viewed in Lichtblick (`viz/lichtblick/`). Maps saved with
`nav2_map_server map_saver_cli` into `results/<config>/`.

| SLAM run | Date | Config | Bag (run ID) | Params (commit) | Output | Notes |
|---|---|---|---|---|---|---|
| A-L03-1 | 2026-11-26 | A: slam_toolbox 2.6.10 (Humble apt), `online_sync_launch.py` | L03 `LOOP_2a20261121_1936` | `src/a1_slam/config/A_slam_toolbox.yaml` @ `a2f3165` | `results/A/LOOP_2a_A1.pgm/.yaml` (188×234 @ 0.05 m) | First clean run (fresh node, full bag). Visual check: walls single lines across both laps, corners square. Map rotated ~40° (map frame = start heading). Thin wedges are real gaps in the partitions around the test area (part of a larger room); speckle mostly clutter outside the partition. One "queue is full" scan drop at startup (TF not yet buffered); "min laser range 0.0" warning (defaults to the lidar's 0.1 m). Start/end drift not measured yet |
| A-L01-1 | 2026-11-26 | A: slam_toolbox 2.6.10 (Humble apt), `online_sync_launch.py` | L01 `loop1_20261121_1930` | `src/a1_slam/config/A_slam_toolbox.yaml` @ `a2f3165` | `results/A/L01_A1.pgm/.yaml` (220×138 @ 0.05 m) | Fresh node, full bag; map seen building up. Visual check: walls single lines; same room outline as A-L03-1 (rotated by the different start heading). Start/end drift not measured yet |
| A-F01-1 | 2026-11-26 | A: slam_toolbox 2.6.10 (Humble apt), `online_sync_launch.py` | F01 `FIGURE_820261121_1940` | `src/a1_slam/config/A_slam_toolbox.yaml` @ `a2f3165` | `results/A/F01_A1.pgm/.yaml` (161×190 @ 0.05 m) | Fresh node, full bag (saved after playback ended). Visual check: clean room outline; the two obstacles the 8 circles appear compact, not smeared; no split walls at the crossing despite turning both ways. Start/end drift not measured yet (F01 has no X mark, end within ~10 cm by eye) |
| B-L03-1 | 2026-11-26 | B1: RTAB-Map 0.23.13 (Humble apt), `icp_odometry` + `rtabmap` (`ros2 run`, see below) | L03 `LOOP_2a20261121_1936` | `src/a1_slam/config/B1_rtabmap_icp.yaml` @ `58309a6` | `results/B/LOOP_2a_B1.pgm/.yaml` (220×252 @ 0.05 m); db `data/rtabmap/B-L03-1.db` | First B1 run (fresh nodes, `-d`, full bag). 57 graph nodes, 29 proximity (lidar) loop closures, 0 visual (no camera: bag-of-words off by design). Visual check: same outline as A-L03-1, **noticeably less speckle**; map extent larger than A (11.0×12.6 m vs 9.4×11.7 m), not yet explained. Start/end drift not measured yet |
| B-L01-1 | 2026-11-26 | B1: RTAB-Map 0.23.13 (Humble apt), `icp_odometry` + `rtabmap` (`ros2 run`, see below) | L01 `loop1_20261121_1930` | `src/a1_slam/config/B1_rtabmap_icp.yaml` @ `58309a6` | `results/B/L01_B1.pgm/.yaml` (241×159 @ 0.05 m); db `data/rtabmap/B-L01-1.db` | Fresh nodes, full bag. ICP odometry steady: inlier ratio ~0.75–0.78, std dev ~5.5 mm / 0.0017 rad per step, 13–22 ms per scan. 43 nodes, 9 proximity closures. Visual check: like B-L03-1, much less noisy than A-L01-1; larger extent than A (241×159 vs 220×138). Start/end drift not measured yet |
| B-F01-1 | 2026-11-26 | B1: RTAB-Map 0.23.13 (Humble apt), `icp_odometry` + `rtabmap` (`ros2 run`, see below) | F01 `FIGURE_820261121_1940` | `src/a1_slam/config/B1_rtabmap_icp.yaml` @ `58309a6` | `results/B/F01_B1.pgm/.yaml` (176×214 @ 0.05 m); db `data/rtabmap/B-F01-1.db` | Fresh nodes, full bag. 97 nodes, 31 proximity closures. Visual check: like the other two B maps (clean, less noisy than A); larger extent than A (176×214 vs 161×190). Start/end drift not measured yet (no X mark) |

Config B1 runs (four container shells, bridge as above; database outside git under
`/data/rtabmap/`, `-d` starts it fresh):

```
ros2 run rtabmap_odom icp_odometry --ros-args --params-file src/a1_slam/config/B1_rtabmap_icp.yaml -r odom:=icp_odom
ros2 run rtabmap_slam rtabmap -d --ros-args --params-file src/a1_slam/config/B1_rtabmap_icp.yaml -p database_path:=/data/rtabmap/<run>.db -r odom:=icp_odom
ros2 bag play /data/bags/<bag_dir> --clock
ros2 run nav2_map_server map_saver_cli -f projects/slam-comparison/results/B/<name>
```
