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
- `features.csv`: map-geometry distances (measured at the lidar height, ~17 cm, where it applies).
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
