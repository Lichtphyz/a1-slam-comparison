#!/bin/bash
# Install the Robot Bringup / Robot Stop desktop buttons on the robot.
# Run from the PC (host terminal):  robot/desktop/install.sh
# Copies the scripts to ~/a1-tools/ on the robot, creates the desktop launchers,
# and marks them trusted so double-click works without "Allow Launching".
set -euo pipefail
ROBOT="${ROBOT:-a1}"
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

ssh "$ROBOT" 'mkdir -p ~/a1-tools'
scp -q "$HERE/robot-bringup.sh" "$HERE/robot-stop.sh" "$HERE/../rviz/drive_test.rviz" "$HERE/../config/twist_mux.yaml" "$ROBOT:a1-tools/"
ssh "$ROBOT" bash -s <<'EOF'
set -e
chmod +x ~/a1-tools/robot-bringup.sh ~/a1-tools/robot-stop.sh
cat > ~/Desktop/robot-bringup.desktop <<D
[Desktop Entry]
Type=Application
Name=Robot Bringup
Comment=Start chassis, odometry/EKF, lidar, TF and camera
Exec=/home/jetson/a1-tools/robot-bringup.sh
Terminal=false
Icon=media-playback-start
D
cat > ~/Desktop/robot-stop.desktop <<D
[Desktop Entry]
Type=Application
Name=Robot Stop
Comment=Stop everything Robot Bringup started
Exec=/home/jetson/a1-tools/robot-stop.sh
Terminal=true
Icon=media-playback-stop
D
chmod +x ~/Desktop/robot-bringup.desktop ~/Desktop/robot-stop.desktop
export DBUS_SESSION_BUS_ADDRESS=unix:path=/run/user/$(id -u)/bus
for f in ~/Desktop/robot-bringup.desktop ~/Desktop/robot-stop.desktop; do
  gio set "$f" metadata::trusted true 2>/dev/null || echo "note: right-click $f > Allow Launching"
done
echo "installed: ~/a1-tools/{robot-bringup,robot-stop}.sh, drive_test.rviz, twist_mux.yaml, and two desktop buttons"
EOF
