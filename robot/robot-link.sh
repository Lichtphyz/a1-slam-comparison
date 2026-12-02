# Join the robot's live ROS graph from a container shell:   source /ws/robot/robot-link.sh
# Matches the robot's ~/.bashrc: domain 62, CycloneDDS. Discovery is multicast over the
# LAN (the container uses --net=host). For bag replays, open a fresh shell instead
# (they use domain 77, localhost only).
export RMW_IMPLEMENTATION=rmw_cyclonedds_cpp
export ROS_DOMAIN_ID=62
unset ROS_LOCALHOST_ONLY

# CycloneDDS talks on a single interface it picks itself. With the USB Wi-Fi dongle on the
# robot's hotspot and the built-in Wi-Fi on another network (e.g. SCU-Guest, which can't reach
# the robot), it can pick the wrong one and see no robot topics. So: use A1_DDS_IFACE if set,
# else the dongle if it is connected, else leave CycloneDDS to choose (home Wi-Fi case).
# (/sys, not `ip`: the dev container has no iproute2.)
A1_DONGLE_IFACE=wlx000000000000
if [ -z "${A1_DDS_IFACE:-}" ] && [ "$(cat /sys/class/net/$A1_DONGLE_IFACE/operstate 2>/dev/null)" = up ]; then
    A1_DDS_IFACE=$A1_DONGLE_IFACE
fi
if [ -n "${A1_DDS_IFACE:-}" ]; then
    export CYCLONEDDS_URI="<CycloneDDS><Domain><General><Interfaces><NetworkInterface name=\"$A1_DDS_IFACE\"/></Interfaces></General></Domain></CycloneDDS>"
else
    unset CYCLONEDDS_URI
fi

echo "robot link: domain $ROS_DOMAIN_ID, $RMW_IMPLEMENTATION, interface ${A1_DDS_IFACE:-auto}  (check: ros2 topic list | head)"
