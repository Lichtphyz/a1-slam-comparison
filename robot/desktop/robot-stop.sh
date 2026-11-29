#!/bin/bash
# Robot Stop: cleanly stop everything Robot Bringup started (and Yahboom's joystick
# autostart, if it's running). Closing a terminal window alone can leave nodes
# running that still hold the serial port, so use this instead.

LAUNCHES='laser_bringup_launch|hp60c\.launch|yahboomcar_joy_launch|yahboomcar_bringup_A1_launch'
NODES='Ackman_driver_A1|base_node_A1|ekf_node|imu_filter_madgwick|robot_state_publisher|joint_state_publisher|joy_node|yahboom_joy_A1|sllidar_node|ascamera|static_transform_publisher|twist_mux'

running() { pgrep -f "$1" | grep -v "^$$\$"; }

echo "Stopping robot stack..."
# 1. Ask the launch processes to shut down their nodes (like Ctrl+C).
pkill -INT -f "ros2 launch .*($LAUNCHES)" 2>/dev/null
for i in $(seq 1 10); do running "($NODES)" >/dev/null || break; sleep 1; done
# 2. Anything left over: SIGINT, then SIGTERM.
if running "($NODES)" >/dev/null; then pkill -INT -f "($NODES)"; sleep 3; fi
if running "($NODES)" >/dev/null; then pkill -TERM -f "($NODES)"; sleep 2; fi

if running "($NODES)" >/dev/null; then
  echo; echo "Still running (check manually):"; ps -o pid,args -p "$(running "($NODES)" | paste -sd,)" | cut -c1-100
else
  echo "All robot nodes stopped."
fi
echo; read -n1 -s -t 15 -p "Press any key to close (closes itself in 15 s)"
