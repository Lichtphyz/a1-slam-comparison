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

# Source ROS in every interactive shell
RUN echo "source /opt/ros/humble/setup.bash" >> /home/${USERNAME}/.bashrc

USER ${USERNAME}
WORKDIR /ws
