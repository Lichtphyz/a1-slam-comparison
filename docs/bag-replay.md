# Watching a bag replay (container → Lichtblick or RViz)

Everything below runs inside the dev container unless it says "host". Open one
container shell per step (from the repo root on the host):

```bash
docker exec -it -u ros -w /ws $(docker ps -qf "label=devcontainer.local_folder=$PWD") bash
```

In every container shell, use the same isolated domain so replays never mix with
the robot or another session:

```bash
source /opt/ros/humble/setup.bash
export ROS_DOMAIN_ID=77 ROS_LOCALHOST_ONLY=1
```

## Lichtblick (via foxglove_bridge)

1. Shell 1, bridge:
   ```bash
   ros2 launch foxglove_bridge foxglove_bridge_launch.xml use_sim_time:=true min_qos_depth:=10
   ```
2. Shell 2, playback (no `--loop`, see below):
   ```bash
   ros2 bag play /data/bags/<bag_dir> --clock
   ```
3. Host: open Lichtblick → Open connection → Foxglove WebSocket → `ws://localhost:8765`.
4. 3D panel: display frame `odom`; turn on `/scan` (point size 3–5, decay time
   10–20 s for a trail). Camera: Image panel on
   `/ascamera_hp60c/camera_publisher/rgb0/image`, added with **Add panel**
   ("Change panel" shows Image grayed out in 1.30.0).

To replay again: Ctrl+C the playback and rerun it.

Saved layout: [viz/lichtblick/lichtblick_v0.json](../viz/lichtblick/lichtblick_v0.json)
(3D view following `odom` with `/scan` and the RGB image + an Image panel). Load it
with the layout menu → Import.

## RViz

1. Shell 1: `rviz2 -d /ws/robot/rviz/drive_test.rviz --ros-args -p use_sim_time:=true`
   (the window may open behind VS Code; use Alt+Tab)
2. Shell 2: the same `ros2 bag play ... --clock`.

## Gotchas

- **`min_qos_depth:=10` is required.** The bags hold four separate `/tf_static`
  messages (several publishers). When Lichtblick connects or the player restarts,
  the bridge subscribes late and, with the default depth of 1, receives only the
  last latched message (`base_link → laser`). `base_footprint → base_link` is
  lost and Lichtblick reports "missing transform from laser to odom". Found
  2026-11-26 with foxglove_bridge 3.6.3.
- **Avoid `--loop` in Lichtblick.** Each loop jumps sim time backwards; the 3D panel
  then clears its transforms and the static ones aren't re-sent.
- The camera TF in the bags is the Yahboom pan-tilt URDF value, not the real
  mount. See [calibration.md](calibration.md) for the corrected values.
