# ROS 2 Humble desktop, pinned by digest for reproducibility.
# Tag at time of pinning: osrf/ros:humble-desktop (2026-11-13)
FROM osrf/ros@sha256:fb07245b32187d74350be25323d8ad2f8ca5c25c325759911a1eff2267a49c1e

ARG USERNAME=ros
ARG USER_UID=1000
ARG USER_GID=1000

# Non-root user that matches the host UID/GID, so bind-mounted files stay owned by you.
RUN groupadd --gid ${USER_GID} ${USERNAME} \
 && useradd --uid ${USER_UID} --gid ${USER_GID} -m -s /bin/bash ${USERNAME} \
 && apt-get update \
 && apt-get install -y --no-install-recommends sudo python3-colcon-common-extensions python3-rosdep git nano \
 && echo "${USERNAME} ALL=(root) NOPASSWD:ALL" > /etc/sudoers.d/${USERNAME} \
 && chmod 0440 /etc/sudoers.d/${USERNAME} \
 && rm -rf /var/lib/apt/lists/*

# SLAM, bag replay, and visualization tooling for the slam-comparison project.
# apt versions come from the ROS repo at build time (not pinned); the versions
# installed are recorded in docs/dev-env.md.
RUN apt-get update \
 && apt-get install -y --no-install-recommends \
      ros-humble-rtabmap-ros \
      ros-humble-slam-toolbox \
      ros-humble-foxglove-bridge \
      ros-humble-rosbag2-storage-mcap \
      ros-humble-image-transport-plugins \
      ros-humble-tf2-tools \
      ros-humble-rqt-tf-tree \
      python3-venv \
 && rm -rf /var/lib/apt/lists/*

# Nav2 for the navigation work (planning tests on saved maps; same 1.1.x line as the robot).
# Separate layer so the SLAM layer above stays cached.
RUN apt-get update \
 && apt-get install -y --no-install-recommends \
      ros-humble-navigation2 \
      ros-humble-nav2-bringup \
      ros-humble-nav2-smac-planner \
      ros-humble-nav2-regulated-pure-pursuit-controller \
      ros-humble-nav2-mppi-controller \
      ros-humble-nav2-collision-monitor \
 && rm -rf /var/lib/apt/lists/*

# CycloneDDS: the robot's RMW (Yahboom's ~/.bashrc), so the PC can join its ROS graph
# (robot/robot-link.sh). Own layer so the layers above stay cached.
RUN apt-get update \
 && apt-get install -y --no-install-recommends ros-humble-rmw-cyclonedds-cpp \
 && rm -rf /var/lib/apt/lists/*

# evo (trajectory evaluation) in its own venv, so its numpy can't replace the one
# ROS Python packages (cv_bridge etc.) were built against. Commands linked onto PATH.
RUN python3 -m venv /opt/evo \
 && /opt/evo/bin/pip install --no-cache-dir evo==1.38.0 \
 && ln -s /opt/evo/bin/evo_* /usr/local/bin/

# Source ROS in every interactive shell
RUN echo "source /opt/ros/humble/setup.bash" >> /home/${USERNAME}/.bashrc

USER ${USERNAME}
WORKDIR /ws
