# Ground truth (final course)

Measured by hand for the final bags; layout and protocol in
[deliverables.md](../deliverables.md#course-and-protocol-laundry-room--hallway-r-a-r-b).
Read by the metric step.

- `marks.csv`: start mark, waypoints (later tower and nav-goal marks). `tile_right`/`tile_fwd`
  = position on the floor-tile grid as surveyed (tiles right of / along S's heading);
  `x_m`/`y_m` = the same in S's frame, ROS convention (origin = S pointer cross, x = S heading,
  y = left, metres; 1 tile = 0.361 m).
- `objects.csv`: course objects (loop obstacle) as approximate tile-grid rectangles.
- `plot_course.py` → `course.png`: the marks on the tile grid (draft of figure F3).
- `plot_layout.py` → `course_layout.png`: approximate walls, furniture and doors around the course (simple + detailed; ±0.5 tile, from photos). For diagrams, not ground truth.
- `features.csv`: map-geometry distances G1–G6, laser meter at the lidar height (~17 cm), 2026-12-05. `line_axis`/`line_value_m` = the tile line the reading was taken on, in S's frame ('x', v: a line along y at x = v; 'y', v: a line along x at y = v); the map distance is taken on the same line.
- `feature_regions.csv`: per feature, a box around each of the two surfaces (wall a, wall b) that holds their occupied cells on the maps (read by `eval/map_measure.py`; `eval/feature_plan.py` draws them on a map).
- `setup.csv`: tile pitch, survey check distances (all within 2 mm of the grid), pointer offset.
- `make_targets.py` → `waypoint_targets.pdf`: printable 8 × 8 cm waypoint targets (S, W1–W3, H1, H2 + 2 blanks; print at 100%, check the 10 cm bar). The printed set used on 2026-12-03.
- `make_stop_sheet.py` → `stop_sheet.pdf`: printable stop sheet (R-A and R-B ×3, stops and marks pre-filled; shaded cells normally empty).
- `stops.csv`: one row per stop, all bags in one file. `bag` = bag directory name; `stop` = order
  within the bag (1 = first stop), matching the pipeline's `stops.csv` order; a mark can recur
  (R-B: H1 twice, S first and last); unplanned stops (e.g. a long 3-point-turn cusp) get a row
  with mark `-`. `ring_cm` = the pin's estimated distance from the cross in cm as written on the sheet (0, 0.5, 0.8, 1, 2: often finer than the 1/2/3 rings); dx/dy (cm, along/left of the
  target arrow) only when outside 2 cm. The final S stop: dx/dy read precisely, plus heading from
  the tyre-line tape: `tyre_front_mm`, `tyre_rear_mm` = gap from the tape edge to the front and
  rear tyre on the tape side, **+ = gap (away from the tape), − = tyre over the tape**. Heading offset = atan((front − rear) / 0.1935 m). The gaps were read on the robot's RIGHT side (all bags):
  front > rear means the nose is turned LEFT (positive yaw). 1 mm ≈ 0.3°. The robot is placed flush on S at the
  start of every take, so the first S stop needs no readings.
  Transcribed from the scanned sheets (`/data/eval/stop_sheets_AB.pdf`, `stop_sheets_FT.pdf`; not in git) on 2026-12-04. Values above 3 in `ring_cm` (fast-turn bags) were measured with a ruler from the cross centre: distance in cm, reliable to about ±1 cm.
- `make_nav_sheet.py` → `nav_sheet.pdf`: printable nav trial sheet (B1 and D, 2 runs each).
- `nav_trials.csv`: one row per nav goal (H2, W3, S; H1 was pass-through, no reading) for
  NAV_D_1, NAV_B1_1, NAV_D_2, NAV_B1_2. `reached` = Nav2 success with no intervention; `contact` =
  towers touched on the way to that goal; `dx_cm`/`dy_cm` = tape, pointer minus mark, along S heading /
  left, in the course (S) frame like every target sheet, not the robot's frame; `goal_yaw_deg` = the goal's
  heading (the car arrives driving that way: H2, W3 at −90°, S at 0°); `along_cm` = the same offset along the
  direction of travel (**− = stopped short**, + = past the mark), `left_cm` = to the left of it, `err_cm` =
  distance from the mark (at W3 the robot often arrived from other directions or after correction
  manoeuvres, so its `along_cm`/`left_cm` split is unreliable; use `err_cm` there); `time_s` = time to that goal from `nav_send_goals_20261204.txt`. Transcribed from the scanned
  sheet (`/data/eval/stop_sheets_Nav.pdf`, not in git) on 2026-12-05. On the sheet the two D blocks were
  relabelled by hand (the first block is D run 2, 3 towers); the CSV follows the corrected labels. The
  low-barrier runs NAV_D_3 to D_5 were not measured on the sheet.
