# Evaluation pipeline (replay → per-run logs → per-bag summary)

One step per bag: `run_bag.sh` replays a bag through configs A, B1, C, D and builds the
summary table, stop list and figures, without measuring anything by hand in RViz.
This is **plumbing**: it extracts poses and stats. The error metrics against ground truth
(waypoint error, return-to-start, map geometry) are computed separately from its CSVs.

## Usage (inside the dev container)

```
projects/slam-comparison/eval/run_bag.sh <bag_dir> [out_root] [configs...]
#   e.g. run_bag.sh C_TEST_20261130_2154                 -> /data/eval/C_TEST_20261130_2154/
#        run_bag.sh C_TEST_20261130_2154 /data/eval/dryrun A C
projects/slam-comparison/eval/replay_one.sh <config> <bag_dir> [out_root]   # one config
projects/slam-comparison/eval/summarize.py /data/eval/<bag>                  # rebuild summary
```

- Real-time replay, configs one after another: about (bag duration + 20 s) per config.
- Each run uses ROS domain 79 (override with `ROS_DOMAIN_ID`) and `ROS_LOCALHOST_ONLY=1`,
  so nothing reaches the robot. Don't run two replays at once in the same domain.
- Params come from `src/a1_slam/config/<config>` as committed; `meta.txt` records the
  commit and flags uncommitted changes under `src/a1_slam`. Outputs (databases, maps,
  CSVs) stay under `/data`, outside git. Copy the final summaries into `results/` when frozen.

## Per-run outputs: `<out_root>/<bag>/<config>/`

| File | Content |
|---|---|
| `traj.csv` | `t, map_x, map_y, map_yaw, odom_x, odom_y, odom_yaw`: the config's live estimate `map → base_footprint` and the bag's EKF `odom → base_footprint`, sampled at 20 Hz sim time (`src/a1_slam/scripts/pose_logger.py`). t = bag time (s) |
| `odom_info.csv` | RTAB-Map configs: one row per odometry update: `t, lost, inliers, matches, features, time_s`, and from 2026-12-04 `icp_inliers_ratio, icp_structural_complexity, icp_correspondences` (lidar ICP odometry quality, B1/D; 0 for C). Runs before that have only the first six |
| `slam_info.csv` | RTAB-Map configs: one row per graph update: `t, ref_id, loop_closure_id, proximity_id` (>0 = closure accepted at that update) |
| `optimized_poses.txt` | RTAB-Map configs: final optimized graph poses after the whole bag (TUM format: `stamp x y z qx qy qz qw`, ROS frame), evo-compatible. Sparse (one per graph node) |
| `cpu.csv` | `wall_t, n_procs, cpu_pct, rss_mb` of the config's processes, once per second (`proc_monitor.py`; 100 % = one core) |
| `map.pgm`, `map.yaml` | Occupancy grid saved ~4 s before the bag ends |
| `rtabmap.db` | RTAB-Map database |
| `meta.txt`, `*.log` | Config, param-file hash, bag, commit, package versions, start/end time; node logs |

## Per-bag summary: `<out_root>/<bag>/summary/`

- `table.csv`, `table.md`: one row per config plus **Odometry only** (the bag's `/odom`).
  Columns: the three metric columns (empty, filled by the metric step), tracking losses
  (lost odometry updates / all), odometry rate, graph-update rate, loop closures,
  CPU mean/max, peak RAM, path length, map size, how long the pose was available.
- `stops.csv`: every stop of ≥ 1 s (bag odometry speed < 1 cm/s), with each config's pose at
  the end of the stop (median of the last 0.5 s). Stop on each taped waypoint mark during the
  final bags, and these rows are the input to the waypoint metric; the first and last stops
  are the input to return-to-start.
- `traj.png`: all trajectories in their map frames (all start at the bag's first odometry
  pose), stops numbered. `maps.png`: the maps side by side.

## Caveats

- **Desktop numbers.** Rates and CPU here come from the PC. The table's compute column needs
  the Jetson: run the config live there with `tegrastats` plus `proc_monitor.py`.
- **Live estimate, not the final graph.** `traj.csv` is what the robot would have used at each
  moment, including jumps at loop closures. RTAB-Map's final smoothed trajectory is
  `optimized_poses.txt`; slam_toolbox has no equivalent export here.
- **Path length** in the map frame includes jitter and loop-closure jumps, so it reads
  longer than the odometry path (V03: C 7.7 m vs odometry 4.5 m). Use it as a diagnostic only.
- **A (slam_toolbox)** has no tracking-loss or graph-update stats (scan matching doesn't
  report "lost"); those cells show —.
- Map frames differ per config (each starts at the robot's start pose). Metrics against the
  taped layout need a 2-D alignment per run (the metric step).

## Metric input (`metric_input.py`)

`python3 eval/metric_input.py [EVAL_ROOT] [BAG...]` joins each bag's `summary/stops.csv` with the
ground truth (`../ground_truth/`: marks, pointer offset, stop sheets) and writes
`summary/metric_input.csv` per bag plus `EVAL_ROOT/metric_input_all.csv`: one row per waypoint
visit with the surveyed mark (S frame, pointer position), the sheet readings and every config's
base_footprint pose. Waypoint stops are those >= 8 s (plus the start); each is assigned to the
nearest mark using config D's pose (fallback B1, then odometry; odometry alone failed on FT_L), repeats on one mark keep the last, and the sequence must equal the stop
sheet or the bag is reported as a mismatch. No alignment or error math: that is the metric step.

## Map geometry (`map_measure.py`)

`python3 eval/map_measure.py [EVAL_ROOT] [BAG...]` measures each feature in
`../ground_truth/feature_regions.csv` (two boxes per feature, one per wall, in S's frame: x = S
heading, y = left, m) on every config's map: the map is moved into S's frame with that config's
pose at the start stop (from `metric_input.csv`, so run that first), each box's occupied cells get
a line fit, and the distance between the two lines is reported with the angle between them (a
large angle = the box caught a corner or clutter). Writes `summary/map_features.csv` and
`summary/map_features.png` (maps in S's frame with the boxes and fits, to place and check the
boxes) per bag, plus `EVAL_ROOT/map_features_all.csv`; the measured distances from
`ground_truth/features.csv` are copied alongside. No error math. The boxes shipped on 2026-12-04
are placeholders from the approximate layout. R-A maps contain no hallway (F1 is R-B only).

## Aggregation (`aggregate.py`)

`python3 eval/aggregate.py [EVAL_ROOT] [ROUTE...]` combines the takes of each route (bag-name
prefix RA, RB, ...) into `EVAL_ROOT/aggregate/T2.md` / `T2.csv` (per route and config: mean
(min–max) over the takes) and `per_take.csv`. Pipeline stats come from each bag's
`summary/table.csv`; the metric columns from an optional `EVAL_ROOT/metrics.csv` written by the
metric step, one row per bag and config:
`bag,config,waypoint_err_cm,return_err_cm,return_err_deg,map_dim_err_pct` (config = odom, A, B1, C, D).

## Turn-rate figure (`fig_turns.py`, F7 draft)

`python3 eval/fig_turns.py EVAL_ROOT/<bag>` plots the yaw rate (from the bag odometry heading =
IMU yaw) against C's visual-odometry inliers, shading frames with < 15 inliers or lost and the
waypoint stops; writes `summary/turns.png` and `summary/turns.csv` (per C frame: yaw rate,
inliers, lost) for the analysis. Meant for the fast-turn bag; works on any bag that ran config C.

## Metrics (`metrics.py`) and the walkthrough notebook

`python3 eval/metrics.py [EVAL_ROOT]` computes waypoint error (anchored at S and best-fit, RMSE +
max over W/H visits) and return-to-start per bag and config from `metric_input_all.csv`; writes
`EVAL_ROOT/metrics.csv` (read by `aggregate.py`) and `metric_visits.csv`. Definitions:
`decisions.md` 2026-12-04. `metrics_walkthrough.ipynb` recomputes the same numbers step by step
with formulas, tables and plots, and asserts they match `metrics.py`. Environment:
`requirements-notebook.txt`, see `docs/dev-env.md` (Eval notebook environment).

