# References

BibTeX: [references.bib](references.bib) (keys below). Started 2026-12-04.

**Verification (2026-12-04):** every DOI resolves at doi.org and its registered title matches the
entry; the arXiv id (Smac) matches its title; web links return 200. Still to check by eye before
submission: author lists beyond the first author, page ranges, and the year convention for papers
published online first (RTAB-Map JFR: online 2018, issue 2019; IAS-13: online 2015, book 2016).

## Where each one is used

| Section | Keys | Why |
|---|---|---|
| Introduction | `cadena2016past`, `thrun2005probabilistic` | What SLAM is and why it matters; survey of the field |
| Platform | `yahboom_a1`, `nvidia_orin_nano`, `slamtec_c1`, `angstrong_hp60c`, `macenski2022ros2`, `ros2humble` | Robot, compute, sensors, ROS 2 |
| Platform (odometry) | `moore2014robotlocalization`, `sw_robotlocalization`, `madgwick2011imu`, `sw_madgwick` | EKF fusing wheel speed and IMU yaw into `/odom`; IMU orientation filter |
| Method (config A) | `macenski2021slamtoolbox`, `sw_slamtoolbox`, `konolige2010spa`, `ceres` | slam_toolbox: Karto-style scan matching + sparse pose-graph optimization (Ceres) |
| Method (configs B–D) | `labbe2019rtabmap`, `labbe2013loopclosure`, `sw_rtabmap`, `besl1992icp` | RTAB-Map; its loop closure detection; ICP odometry (B, D) |
| Method (recording, replay) | `sw_rosbag2`, `sw_cyclonedds` | Record once, replay through every config |
| Method (metrics) | `sturm2012tum`, `kabsch1976`, `umeyama1991`, `grupp2017evo` | ATE convention (best-fit column); closed-form rigid alignment; evo as the common tool (not used for the final numbers) |
| Method (navigation) | `macenski2020nav2`, `sw_nav2`, `macenski2024smac`, `dolgov2010hybridastar`, `macenski2023rpp`, `sw_twistmux` | Nav2; Smac Hybrid-A* planner; Regulated Pure Pursuit; joystick override |
| Discussion | `campos2021orbslam3`, `williams2016mppi` | ORB-SLAM3 cut (no depth-on/off contrast within one algorithm); MPPI tried and parked |
| Software (acknowledgement / appendix) | `harris2020numpy`, `hunter2007matplotlib`, `mckinney2010pandas` | Analysis code and figures |

## Still to add
- Course reading-list items mentioned in `deliverables.md` (#14 vSLAM, #19 SLAM with the Sphero robot, #21 sensor-fusion review): need their full details.
- Any lidar-vs-visual SLAM comparison papers cited in the related-work paragraph (none chosen yet).
