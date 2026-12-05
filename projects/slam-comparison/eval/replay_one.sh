#!/bin/bash
# Replay one bag through one SLAM config and log everything the evaluation needs.
# Run inside the dev container (repo at /ws, bags under /data/bags).
#
# usage: replay_one.sh CONFIG BAG_DIR [OUT_ROOT]
#   CONFIG    A | B1 | C | D   (files in src/a1_slam/config/)
#   BAG_DIR   bag directory name under /data/bags, or an absolute path
#   OUT_ROOT  default /data/eval   -> results in OUT_ROOT/<bag>/<CONFIG>/
#   PLAY_SECONDS (env, optional): stop playback after this many seconds (partial-bag runs;
#             Humble's bag play has no duration option). Use a separate OUT_ROOT for these.
#
# Output (see eval/README.md): traj.csv, odom_info.csv + slam_info.csv (RTAB-Map),
# cpu.csv, map.pgm/.yaml, optimized_poses.txt (RTAB-Map, TUM format), rtabmap.db,
# meta.txt, *.log. Uses its own ROS domain, localhost only, so nothing reaches the robot.
source /opt/ros/humble/setup.bash   # before set -u: setup.bash reads unset variables
set -u
CFG=$1; BAG=$2; OUT_ROOT=${3:-/data/eval}
case $BAG in /*) BAG_PATH=$BAG ;; *) BAG_PATH=/data/bags/$BAG ;; esac
BAG_NAME=$(basename "$BAG_PATH")
OUT=$OUT_ROOT/$BAG_NAME/$CFG
REPO=${REPO:-/ws}   # set REPO to run outside the container (e.g. on the robot)
CONF=$REPO/src/a1_slam/config
CAM=/ascamera_hp60c/camera_publisher
LIB=/opt/ros/humble/lib

export ROS_LOCALHOST_ONLY=1
export ROS_DOMAIN_ID=${ROS_DOMAIN_ID:-79}
export RCUTILS_COLORIZED_OUTPUT=0

[ -d "$BAG_PATH" ] || { echo "no bag at $BAG_PATH"; exit 1; }
rm -rf "$OUT"; mkdir -p "$OUT"   # fresh output dir, so rtabmap starts a new database

RGBD_REMAP="-r rgb/image:=$CAM/rgb0/image -r rgb/camera_info:=$CAM/rgb0/camera_info -r depth/image:=$CAM/depth0/image_raw"
PIDS=()
case $CFG in
  A)
    P=$CONF/A_slam_toolbox.yaml
    $LIB/slam_toolbox/sync_slam_toolbox_node --ros-args --params-file $P -p use_sim_time:=true \
      > "$OUT/slam.log" 2>&1 & PIDS+=($!)
    PATTERNS="sync_slam_toolbox_node"
    ;;
  B1|D)
    P=$CONF/$([ $CFG = B1 ] && echo B1_rtabmap_icp.yaml || echo D_rtabmap_icp_rgbd.yaml)
    EXTRA=$([ $CFG = D ] && echo "$RGBD_REMAP" || true)
    $LIB/rtabmap_odom/icp_odometry --ros-args --params-file $P -r odom:=icp_odom \
      > "$OUT/odom.log" 2>&1 & PIDS+=($!)
    $LIB/rtabmap_slam/rtabmap --ros-args --params-file $P -p database_path:=$OUT/rtabmap.db \
      -r odom:=icp_odom $EXTRA > "$OUT/slam.log" 2>&1 & PIDS+=($!)
    PATTERNS="rtabmap_odom/icp_odometry rtabmap_slam/rtabmap"
    ;;
  C)
    P=$CONF/C_rtabmap_rgbd.yaml
    $LIB/rtabmap_odom/rgbd_odometry --ros-args --params-file $P $RGBD_REMAP -r odom:=vis_odom \
      > "$OUT/odom.log" 2>&1 & PIDS+=($!)
    $LIB/rtabmap_slam/rtabmap --ros-args --params-file $P -p database_path:=$OUT/rtabmap.db \
      -r odom:=vis_odom $RGBD_REMAP > "$OUT/slam.log" 2>&1 & PIDS+=($!)
    PATTERNS="rtabmap_odom/rgbd_odometry rtabmap_slam/rtabmap"
    ;;
  *) echo "unknown config $CFG (A, B1, C, D)"; exit 1 ;;
esac

python3 $REPO/src/a1_slam/scripts/pose_logger.py --ros-args -p use_sim_time:=true \
  -p out_dir:=$OUT > "$OUT/logger.log" 2>&1 & LOGGER=$!
python3 $REPO/projects/slam-comparison/eval/proc_monitor.py "$OUT/cpu.csv" $PATTERNS & MON=$!

{
  echo "config: $CFG"
  echo "params: ${P#$REPO/} sha256 $(sha256sum $P | cut -c1-16)"
  echo "bag: $BAG_PATH"
  echo "repo commit: $(git -C $REPO rev-parse --short HEAD)$(git -C $REPO diff --quiet HEAD -- src/a1_slam || echo ' +UNCOMMITTED src/a1_slam changes')"
  echo "started: $(date -Iseconds)"
  echo "versions: slam_toolbox $(dpkg-query -W -f='${Version}' ros-humble-slam-toolbox 2>/dev/null), rtabmap_ros $(dpkg-query -W -f='${Version}' ros-humble-rtabmap-ros 2>/dev/null)"
} > "$OUT/meta.txt"

sleep 6
DUR=$(ros2 bag info "$BAG_PATH" | awk '/Duration/{print int($2)}')
${PLAY_SECONDS:+timeout -s INT $PLAY_SECONDS} ros2 bag play "$BAG_PATH" --clock > "$OUT/play.log" 2>&1 & PLAY=$!
# rtabmap stops republishing /map when playback ends, so save it a few seconds before.
sleep $((DUR > 10 ? DUR - 4 : DUR))
timeout 30 ros2 run nav2_map_server map_saver_cli -f "$OUT/map" \
  --ros-args -p save_map_timeout:=20.0 > "$OUT/mapsaver.log" 2>&1
wait $PLAY
sleep 3
kill -INT $LOGGER $MON "${PIDS[@]}" 2>/dev/null
sleep 5
kill -9 "${PIDS[@]}" $LOGGER $MON 2>/dev/null
wait 2>/dev/null

if [ -f "$OUT/rtabmap.db" ]; then
  rtabmap-export --poses --poses_format 10 --output optimized --output_dir "$OUT" "$OUT/rtabmap.db" \
    > "$OUT/export.log" 2>&1
  mv "$OUT"/optimized_poses.txt "$OUT/optimized_poses.txt" 2>/dev/null || true
fi
[ -n "${PLAY_SECONDS:-}" ] && echo "play_seconds: $PLAY_SECONDS (partial bag)" >> "$OUT/meta.txt"
echo "finished: $(date -Iseconds)" >> "$OUT/meta.txt"
echo "done $CFG $BAG_NAME -> $OUT ($(($(wc -l < "$OUT/traj.csv") - 1)) poses)"
