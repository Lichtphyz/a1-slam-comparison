#!/bin/bash
# Live demo in Lichtblick: run INSIDE the dev container (docs/demo_lichtblick.txt, step L1).
# Joins the robot's ROS graph, draws the camera wedge, and starts foxglove_bridge on
# ws://localhost:8765 (the container uses the host network).
#
# Only the topics below are offered to Lichtblick. The camera images are left out on purpose:
# raw images do not fit through the robot's Wi-Fi (2.4 GHz on 12-08) and a saturated link
# stalls the robot's own TF (12-08, 12:19). /goal_pose is how the 3D panel sends Nav2 goals.
# /demo/rgb and /demo/rgbd_cloud are small streams made on the robot by viz/demo_rgbd.py (optional).
# min_qos_depth 10: keeps every latched /tf_static message (docs/bag-replay.md, Gotchas).
source /ws/robot/robot-link.sh
python3 /ws/viz/camera_wedge.py &
W=$!
python3 /ws/viz/goal_relay.py &   # goals from a panel that follows the robot
G=$!
# static_tf_repeat.py is OFF: republishing /tf_static onto the robot's graph made Nav2's costmaps
# drop ~5 sensor messages/s ("earlier than all the data in the transform cache"; 12-14: 163 per
# 30 s with it, 0 without), likely why the robot kept pausing. A1_TF_REPEAT=1 turns it back on.
R=
if [ "${A1_TF_REPEAT:-0}" = 1 ]; then python3 /ws/viz/static_tf_repeat.py & R=$!; fi
trap 'kill $W $G $R 2>/dev/null' EXIT
TOPICS='["^/map$", "^/scan$", "^/tf$", "^/tf_static$", "^/plan$",
 "^/local_costmap/costmap$", "^/global_costmap/costmap$", "^/local_costmap/published_footprint$",
 "^/demo/camera_view$", "^/ascamera_hp60c/camera_publisher/depth0/camera_info$",
 "^/demo/rgb/compressed$", "^/demo/depth/compressed$", "^/demo/rgbd_cloud$", "^/ascamera_hp60c/camera_publisher/rgb0/camera_info$",
 "^/a1_nav/depth_cloud$", "^/cmd_vel$", "^/diagnostics$", "^/odom$", "^/mapPath$", "^/goal_pose$", "^/clicked_point$", "^/robot_description$"]'
ros2 launch foxglove_bridge foxglove_bridge_launch.xml min_qos_depth:=10 \
  topic_whitelist:="$(tr '\n' ' ' <<< "$TOPICS")"
