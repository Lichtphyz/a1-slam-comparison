# References

Links that have been useful for this robot. Add new ones as you find them.

## Yahboom ROSMASTER A1 tutorials

Tutorial index: https://www.yahboom.net/study/ROSMASTER-A1/16368

Yahboom's pages cover several boards (RPi, Jetson Nano, Orin, RDK). On the Orin,
ROS runs natively, so skip any "enter Docker" steps.

### Sensors and chassis
| Topic | Link | Notes |
|---|---|---|
| Lidar basics | [Basic use of Lidar](https://www.yahboom.net/study/ROSMASTER-A1/16463) | We have the C1 (`RPLIDAR_TYPE=c1`), not the default T-mini |
| Depth camera | [Basic use of depth camera](https://www.yahboom.net/study/ROSMASTER-A1/16450) | Nuwa-HP60C |
| Chassis / IMU / odometry | [ROS control](https://www.yahboom.net/study/ROSMASTER-A1/16409) | No dedicated IMU page; the IMU comes from the chassis driver |
| Gamepad teleop | [Handle control](https://www.yahboom.net/study/ROSMASTER-A1/16410) | Control map is in `hardware.md` |
| Keyboard teleop | [Keyboard control](https://www.yahboom.net/study/ROSMASTER-A1/16411) | |

### Robot model and frames
| Topic | Link |
|---|---|
| URDF model | [ROS2 URDF model](https://www.yahboom.net/study/ROSMASTER-A1/16583) |
| TF2 | [ROS2 TF2 coordinate transformation](https://www.yahboom.net/study/ROSMASTER-A1/16585) |

### ROS 2 tools refresher (Yahboom's versions)
| Topic | Link |
|---|---|
| Common command tools | [ROS2 common command tools](https://www.yahboom.net/study/ROSMASTER-A1/16578) |
| rqt toolbox | [ROS2 rqt toolbox](https://www.yahboom.net/study/ROSMASTER-A1/16580) |
| RViz2 | [ROS2 rviz2 use](https://www.yahboom.net/study/ROSMASTER-A1/16579) |

### System (Jetson Orin)
| Topic | Link | Notes |
|---|---|---|
| Network config | [Network configuration](https://www.yahboom.net/study/ROSMASTER-A1/17048) | Wi-Fi `wlP1p1s0`, wired `enP8p1s0` |
| SSH | [SSH remote login](https://www.yahboom.net/study/ROSMASTER-A1/17049) | Default credentials are here |
| VNC | [VNC remote control](https://www.yahboom.net/study/ROSMASTER-A1/17050) | We use Remmina; see `dev-env.md` |
| Restore factory image | [Restore the factory image system](https://www.yahboom.net/study/ROSMASTER-A1/17045) | Windows tools; JetPack version must match |
| Backup SSD | [Backup SSD system](https://www.yahboom.net/study/ROSMASTER-A1/17046) | |

## ROS 2 Humble official docs
| Topic | Link | Use it for |
|---|---|---|
| Topics | [Understanding topics](https://docs.ros.org/en/humble/Tutorials/Beginner-CLI-Tools/Understanding-ROS2-Topics/Understanding-ROS2-Topics.html) | `ros2 topic list/info/hz/echo`, `rqt_graph` |
| tf2 | [Introducing tf2](https://docs.ros.org/en/humble/Tutorials/Intermediate/Tf2/Introduction-To-Tf2.html) | `view_frames` (TF tree PDF), `tf2_echo` |

## ROS standards (REPs)
| REP | Link | Why it matters here |
|---|---|---|
| REP 105 | [Coordinate frames for mobile platforms](https://www.ros.org/reps/rep-0105.html) | `map` → `odom` → `base_link`, the chain slam_toolbox and RTAB-Map expect |
| REP 103 | [Standard units and coordinate conventions](https://www.ros.org/reps/rep-0103.html) | Units and axes (x forward, y left, z up) |
