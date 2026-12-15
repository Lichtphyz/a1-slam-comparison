# Join the robot's live ROS graph from a container shell:   source /ws/robot/robot-link.sh
# Matches the robot's ~/.bashrc: domain 62, CycloneDDS. Discovery is multicast over the
# LAN (the container uses --net=host). For bag replays, open a fresh shell instead
# (they use domain 77, localhost only).
export RMW_IMPLEMENTATION=rmw_cyclonedds_cpp
export ROS_DOMAIN_ID=62
unset ROS_LOCALHOST_ONLY

# CycloneDDS talks on a single interface it picks itself. With two networks up (e.g. travel
# router cable + home Wi-Fi, or dongle on the robot hotspot + SCU-Guest) it can pick the wrong
# one and see no robot topics. So the interface is chosen in this order:
#   1. A1_DDS_IFACE, if set
#   2. the travel router's network (192.168.8.0/24, robot at 192.168.8.121): the interface
#      that has a route to it; the cable (en*) wins if both cable and Wi-Fi are on the router
#   3. the USB Wi-Fi dongle, if it is up (robot-hotspot setup)
#   4. the interface with the laptop's default route (e.g. home network by dock cable or Wi-Fi),
#      unless the robot-direct cable (10.42.0.0/24) is up. Left to itself on the dock cable,
#      CycloneDDS saw no robot (2026-12-10)
#   5. none: CycloneDDS chooses
# (/proc and /sys, not `ip`: the dev container has no iproute2.)
A1_ROUTER_NET_HEX=0008A8C0   # 192.168.8.0, as written in /proc/net/route (little-endian)
# USB Wi-Fi dongles are named wlx<MAC>: take the first one, unless A1_DONGLE_IFACE is already set
A1_DONGLE_IFACE=${A1_DONGLE_IFACE:-$(ls /sys/class/net 2>/dev/null | grep -m1 '^wlx')}
if [ -z "${A1_DDS_IFACE:-}" ]; then
    A1_DDS_IFACE=$(awk -v n=$A1_ROUTER_NET_HEX '$2 == n {print $1}' /proc/net/route | sort | head -1)
fi
if [ -z "${A1_DDS_IFACE:-}" ] && [ "$(cat /sys/class/net/$A1_DONGLE_IFACE/operstate 2>/dev/null)" = up ]; then
    A1_DDS_IFACE=$A1_DONGLE_IFACE
fi
if [ -z "${A1_DDS_IFACE:-}" ] && ! awk '$2 == "00002A0A" {f=1} END {exit !f}' /proc/net/route; then
    A1_DDS_IFACE=$(awk '$2 == "00000000" {print $7, $1}' /proc/net/route | sort -n | awk 'NR == 1 {print $2}')
fi
# AllowMulticast spdp (2026-12-02): multicast for discovery only; all data goes unicast.
# Cyclone's default also multicasts data to topics with >= 2 readers, except on interfaces it
# detects as Wi-Fi. It does not detect the robot's hotspot (AP) as Wi-Fi, so on the hotspot the
# camera images went out by multicast at the AP's lowest rate (camera ~3 Hz on 12-01). Not
# needed when the robot is a Wi-Fi client (home Wi-Fi, travel router): there Cyclone already
# does this. Harmless there, so it is always on. Same setting in the robot's ~/.bashrc.
# Details: docs/networking.md, "ROS link".
A1_DDS_GENERAL="<AllowMulticast>spdp</AllowMulticast>"
if [ -n "${A1_DDS_IFACE:-}" ]; then
    A1_DDS_GENERAL="<Interfaces><NetworkInterface name=\"$A1_DDS_IFACE\"/></Interfaces>$A1_DDS_GENERAL"
fi
export CYCLONEDDS_URI="<CycloneDDS><Domain><General>$A1_DDS_GENERAL</General></Domain></CycloneDDS>"

echo "robot link: domain $ROS_DOMAIN_ID, $RMW_IMPLEMENTATION, interface ${A1_DDS_IFACE:-auto}, multicast discovery only  (check: ros2 topic list | head)"
