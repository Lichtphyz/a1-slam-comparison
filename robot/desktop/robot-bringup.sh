#!/bin/bash
# Robot Bringup: start the full robot stack in two terminal windows.
#   Window "Bringup": yahboomcar_nav laser_bringup_launch.py (chassis driver, wheel
#                     odometry, Madgwick, EKF, robot model, joystick, lidar, static TFs)
#   Window "Camera":  ascamera hp60c.launch.py (depth camera)
# Both run in interactive shells, so ~/.bashrc supplies the ROS env (domain 62,
# CycloneDDS, RPLIDAR_TYPE=c1, CAMERA_TYPE=nuwa, INIT_SERVO_*, Yahboom workspaces).
#
# Stop with the "Robot Stop" desktop button (or Ctrl+C in each window).
# Installed on the robot by: <repo>/robot/desktop/install.sh

msg() {  # show a message in a small terminal window and wait for a key
  gnome-terminal --title="Robot Bringup" -- bash -c "echo; echo '  $1'; echo; read -n1 -s -p '  Press any key to close'"
}

# Only one chassis driver may own the control board's serial port.
if pgrep -f "[A]ckman_driver_A1" >/dev/null; then
  msg "The robot stack (chassis driver) is already running. Use Robot Stop first."
  exit 0
fi

gnome-terminal --title="Bringup" -- bash -ic \
  "ros2 launch yahboomcar_nav laser_bringup_launch.py; echo; echo '[bringup stopped]'; exec bash"
sleep 2
gnome-terminal --title="Camera" -- bash -ic \
  "ros2 launch ascamera hp60c.launch.py; echo; echo '[camera stopped]'; exec bash"
