# Ground truth (final course)

Measured by hand for the final bags; layout and protocol in
[deliverables.md](../deliverables.md#course-and-protocol-laundry-room--hallway-r-a-r-b).
Read by the metric step.

- `marks.csv`: start mark, waypoints, tower and nav-goal marks, in S's frame
  (origin = S pointer cross, x = S heading, y = left, metres).
- `features.csv`: map-geometry distances (measured at the lidar height, ~17 cm, where it applies).
- `setup.csv`: pointer offset, survey check residual, re-park scatter.
- `stops_<bag>.csv`: one per bag, copied from `stops_TEMPLATE.csv`: which mark each stop
  was on and the pointer's offset from the cross (dx along x, dy along y, cm).
