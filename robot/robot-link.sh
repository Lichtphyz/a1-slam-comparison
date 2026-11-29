# Join the robot's live ROS graph from a container shell:   source /ws/robot/robot-link.sh
# Matches the robot's ~/.bashrc: domain 62, CycloneDDS. Discovery is multicast over the
# LAN (the container uses --net=host). For bag replays, open a fresh shell instead
# (they use domain 77, localhost only).
export RMW_IMPLEMENTATION=rmw_cyclonedds_cpp
export ROS_DOMAIN_ID=62
unset ROS_LOCALHOST_ONLY
echo "robot link: domain $ROS_DOMAIN_ID, $RMW_IMPLEMENTATION  (check: ros2 topic list | head)"
