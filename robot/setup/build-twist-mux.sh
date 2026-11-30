#!/bin/bash
# Build twist_mux from source on the robot, in its own workspace ~/a1_deps_ws.
# Run ON THE ROBOT (no sudo):  bash ~/a1-robotics-ws/robot/setup/build-twist-mux.sh
#
# Why from source: the apt binary (ros-humble-twist-mux 4.3.0, built 2026-11) needs
# libdiagnostic_updater.so, which the robot's diagnostic_updater 4.0.3 (header-only)
# doesn't have. Upgrading diagnostic_updater would touch packages Nav2 and RTAB-Map use,
# so we build twist_mux against what's installed instead (decisions.md, 2026-11-29).
# Needs ros-humble-twist-mux-msgs from apt (installed 2026-11-29).
# Robot Bringup's "Mux" window sources ~/a1_deps_ws/install/setup.bash.
set -eo pipefail
TAG=4.3.0          # = the humble branch head on 2026-11-29 (d929f1b)
WS=$HOME/a1_deps_ws
source /opt/ros/humble/setup.bash
mkdir -p "$WS/src"
if [ ! -d "$WS/src/twist_mux" ]; then
  git clone --depth 1 --branch "$TAG" https://github.com/ros-teleop/twist_mux.git "$WS/src/twist_mux"
fi
git -C "$WS/src/twist_mux" describe --tags
cd "$WS"
colcon build --packages-select twist_mux --cmake-args -DCMAKE_BUILD_TYPE=Release -DBUILD_TESTING=OFF
echo "built: source $WS/install/setup.bash, then: ros2 run twist_mux twist_mux"
