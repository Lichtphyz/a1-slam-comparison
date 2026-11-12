# Dev environment: rebuild from scratch

Goal: someone (or future me) can rebuild the full setup from this file alone.
Update it whenever the environment changes.

## Host PC
- OS: Ubuntu 24.04
- Native tools: git, VS Code (+ Dev Containers extension), Docker, evo, Foxglove or Lichtblick
- TODO: exact install steps

## ROS dev container (Humble)
- Base image: `osrf/ros:humble-desktop` (TODO: pin a digest)
- Repo bind-mounted into the container; container runs as the host user
- Networking: `--net=host`
- GUI: X11 forwarding (XWayland on 24.04)
- TODO: devcontainer.json and Dockerfile in `.devcontainer/`

## Robot (Jetson Orin Nano Super)
- Image: Yahboom ROSMASTER A1 image (TODO: version/date)
- ROS: Humble (TODO: native or Docker on this image?)
- Own clone of this repo; pull from GitHub
- TODO: foxglove_bridge install

## Networking
- TODO: Wi-Fi setup, ROS_DOMAIN_ID, DDS choice, clock sync (chrony)

## Data storage
- Bags: `~/Projects/a1/data/` (sibling of this repo) on the PC (~100 GB free recommended)

## Change log
| Date | Change |
|---|---|
| 2026-11-11 | File created |
