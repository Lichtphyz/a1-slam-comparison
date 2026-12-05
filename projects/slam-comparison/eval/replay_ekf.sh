#!/bin/bash
# Replay a bag's /odom_raw + /imu/data (+ static TFs) through robot_localization's ekf_node with a given
# config and record its output (/odom_replay) to OUT_DIR. Run in the dev container (robot_localization 3.5.5 apt).
#   replay_ekf.sh BAG CONFIG.yaml OUT_DIR
# Config used on 2026-12-05 (FT_L IMU-gate check): the robot's ekf_A1.yaml, i.e. Yahboom's copy
# (vendor/yahboom-2026-11-21/.../robot_localization/params/ekf_A1.yaml) + docs/patches/robot_localization-ekf-a1-imu-yaw.patch,
# with use_sim_time true; the "no gate" variant also comments out imu0_twist_rejection_threshold.
# Domain 99, localhost only, so nothing reaches the robot.
set -e
source /opt/ros/humble/setup.bash
export ROS_DOMAIN_ID=99 ROS_LOCALHOST_ONLY=1
BAG=$1; CFG=$2; OUT=$3
rm -rf "$OUT"
ros2 run robot_localization ekf_node --ros-args --params-file "$CFG" -r odometry/filtered:=/odom_replay -r /tf:=/tf_replay > /tmp/ekf_node.log 2>&1 &
ros2 bag record -o "$OUT" /odom_replay > /tmp/rec.log 2>&1 &
REC=$!
sleep 3
ros2 bag play "$BAG" --clock --topics /odom_raw /imu/data /tf_static > /tmp/play.log 2>&1
sleep 2
kill -INT $REC; sleep 2
pkill -x ekf_node || true     # by exact process name (a pattern match would also hit the calling shell)
wait $REC 2>/dev/null || true
echo done "$OUT"
