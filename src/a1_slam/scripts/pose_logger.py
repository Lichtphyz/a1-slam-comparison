#!/usr/bin/env python3
"""Log a SLAM config's pose estimate and tracking stats during a bag replay.

Why: the evaluation needs every config's trajectory in the same form (one CSV per
run), so the waypoint / return-to-start / drift math works the same for A–D and for
odometry only. Run it alongside the SLAM nodes and `ros2 bag play --clock`.

Writes into the directory given by the `out_dir` parameter:
  traj.csv     t, map->base_footprint (x, y, yaw), odom->base_footprint (x, y, yaw)
               sampled at `rate` Hz of sim time; a row is written only when both
               lookups succeed. t = stamp of the map->base transform (sim time, s).
  odom_info.csv  (RTAB-Map configs) one row per rtabmap odometry update:
               t, lost (0/1), inliers, matches, features, time_s,
               icp_inliers_ratio, icp_structural_complexity, icp_correspondences
               (the icp_* columns are 0 for camera-only odometry; added 2026-12-04)
  slam_info.csv  (RTAB-Map configs) one row per rtabmap graph update:
               t, ref_id, loop_closure_id, proximity_id
Columns are documented in projects/slam-comparison/eval/README.md.

Parameters:
  out_dir      (string, required)
  map_frame    (string, default map)
  odom_frame   (string, default odom)       the robot EKF frame recorded in the bag
  base_frame   (string, default base_footprint)
  rate         (double, default 20.0)       Hz, sim time
  odom_info_topic (string, default odom_info)  '' to disable
  slam_info_topic (string, default info)       '' to disable
"""
import csv
import math
import os

import rclpy
from rclpy.executors import ExternalShutdownException
from rclpy.node import Node
from rclpy.time import Time
from tf2_ros import Buffer, TransformException, TransformListener

try:
    from rtabmap_msgs.msg import Info, OdomInfo
except ImportError:  # slam_toolbox-only environment
    Info = OdomInfo = None


def yaw_of(q):
    return math.atan2(2.0 * (q.w * q.z + q.x * q.y), 1.0 - 2.0 * (q.y * q.y + q.z * q.z))


def stamp_s(stamp):
    return stamp.sec + stamp.nanosec * 1e-9


class PoseLogger(Node):
    def __init__(self):
        super().__init__('pose_logger')
        self.out_dir = self.declare_parameter('out_dir', '').value
        if not self.out_dir:
            raise SystemExit('pose_logger: out_dir parameter is required')
        os.makedirs(self.out_dir, exist_ok=True)
        self.map_frame = self.declare_parameter('map_frame', 'map').value
        self.odom_frame = self.declare_parameter('odom_frame', 'odom').value
        self.base_frame = self.declare_parameter('base_frame', 'base_footprint').value
        rate = self.declare_parameter('rate', 20.0).value
        odom_info_topic = self.declare_parameter('odom_info_topic', 'odom_info').value
        slam_info_topic = self.declare_parameter('slam_info_topic', 'info').value

        self.tf_buffer = Buffer()
        self.tf_listener = TransformListener(self.tf_buffer, self)

        self.files = []
        self.traj = self._open('traj.csv', ['t', 'map_x', 'map_y', 'map_yaw',
                                            'odom_x', 'odom_y', 'odom_yaw'])
        self.last_t = None
        self.create_timer(1.0 / rate, self.sample)

        if OdomInfo is not None and odom_info_topic:
            self.odom_info = self._open('odom_info.csv',
                                        ['t', 'lost', 'inliers', 'matches', 'features', 'time_s',
                                         'icp_inliers_ratio', 'icp_structural_complexity', 'icp_correspondences'])
            self.create_subscription(OdomInfo, odom_info_topic, self.on_odom_info, 100)
        if Info is not None and slam_info_topic:
            self.slam_info = self._open('slam_info.csv',
                                        ['t', 'ref_id', 'loop_closure_id', 'proximity_id'])
            self.create_subscription(Info, slam_info_topic, self.on_slam_info, 100)

    def _open(self, name, header):
        f = open(os.path.join(self.out_dir, name), 'w', newline='')
        self.files.append(f)
        w = csv.writer(f)
        w.writerow(header)
        return w

    def sample(self):
        try:
            m = self.tf_buffer.lookup_transform(self.map_frame, self.base_frame, Time())
            o = self.tf_buffer.lookup_transform(self.odom_frame, self.base_frame, Time())
        except TransformException:
            return
        t = stamp_s(m.header.stamp)
        if t == self.last_t:  # TF not updated since the last sample (paused or ended)
            return
        self.last_t = t
        mt, ot = m.transform, o.transform
        self.traj.writerow([f'{t:.4f}',
                            f'{mt.translation.x:.4f}', f'{mt.translation.y:.4f}',
                            f'{yaw_of(mt.rotation):.5f}',
                            f'{ot.translation.x:.4f}', f'{ot.translation.y:.4f}',
                            f'{yaw_of(ot.rotation):.5f}'])

    def on_odom_info(self, msg):
        self.odom_info.writerow([f'{stamp_s(msg.header.stamp):.4f}', int(msg.lost),
                                 msg.inliers, msg.matches, msg.features, f'{msg.time_estimation:.4f}',
                                 f'{msg.icp_inliers_ratio:.4f}', f'{msg.icp_structural_complexity:.4f}',
                                 msg.icp_correspondences])

    def on_slam_info(self, msg):
        self.slam_info.writerow([f'{stamp_s(msg.header.stamp):.4f}', msg.ref_id,
                                 msg.loop_closure_id, msg.proximity_detection_id])

    def close(self):
        for f in self.files:
            f.close()


def main():
    rclpy.init()
    node = PoseLogger()
    try:
        rclpy.spin(node)
    except (KeyboardInterrupt, ExternalShutdownException):
        pass
    finally:
        node.close()
        node.destroy_node()
        rclpy.try_shutdown()


if __name__ == '__main__':
    main()
