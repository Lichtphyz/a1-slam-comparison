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
# AllowMulticast spdp (2026-12-02): multicast for discovery only; all data goes unicast.
# Cyclone's default also multicasts data to topics with >= 2 readers, except on interfaces it
# detects as Wi-Fi. It does not detect the robot's hotspot (AP) as Wi-Fi, so on the hotspot the
# camera images went out by multicast at the AP's lowest rate (camera ~3 Hz on 12-01). Not
# needed when the robot is a Wi-Fi client (home Wi-Fi, travel router): there Cyclone already
# does this. Harmless there, so it is always on. Same setting in the robot's ~/.bashrc.
# Details: docs/dev-env.md, "Camera throttle on the hotspot".
A1_DDS_GENERAL="<AllowMulticast>spdp</AllowMulticast>"
if [ -n "${A1_DDS_IFACE:-}" ]; then
    A1_DDS_GENERAL="<Interfaces><NetworkInterface name=\"$A1_DDS_IFACE\"/></Interfaces>$A1_DDS_GENERAL"
fi
export CYCLONEDDS_URI="<CycloneDDS><Domain><General>$A1_DDS_GENERAL</General></Domain></CycloneDDS>"

echo "robot link: domain $ROS_DOMAIN_ID, $RMW_IMPLEMENTATION, interface ${A1_DDS_IFACE:-auto}, multicast discovery only  (check: ros2 topic list | head)"
