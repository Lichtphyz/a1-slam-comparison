#!/usr/bin/env python3
"""Draw the depth camera's field of view as a flat wedge in RViz (display only).

In:  the depth camera_info (image width, fx, cx) and TF base_footprint <- camera frame
Out: /demo/camera_view (MarkerArray), a see-through wedge on the floor, fixed to the robot
Runs on the laptop next to RViz (docs/demo.txt, step 6). Nav2 and SLAM do not use it.

The sides are the image's left and right edges at mid-height. RANGE is the depth layer's
obstacle_max_range in src/a1_nav/config/sensors_both.yaml: Nav2 marks nothing from the
camera beyond it.
"""
import math

import rclpy
from geometry_msgs.msg import Point
from rclpy.node import Node
from rclpy.qos import qos_profile_sensor_data
from sensor_msgs.msg import CameraInfo
from tf2_ros import Buffer, TransformException, TransformListener
from visualization_msgs.msg import Marker, MarkerArray

INFO = '/ascamera_hp60c/camera_publisher/depth0/camera_info'
BASE = 'base_footprint'
RANGE = 2.0   # m
STEPS = 24    # segments of the far arc


def rotate(q, v):
    """Rotate vector v by quaternion q."""
    x, y, z, w = q.x, q.y, q.z, q.w
    t = (2 * (y * v[2] - z * v[1]), 2 * (z * v[0] - x * v[2]), 2 * (x * v[1] - y * v[0]))
    return (v[0] + w * t[0] + y * t[2] - z * t[1],
            v[1] + w * t[1] + z * t[0] - x * t[2],
            v[2] + w * t[2] + x * t[1] - y * t[0])


class CameraWedge(Node):
    def __init__(self):
        super().__init__('camera_wedge')
        self.tf = Buffer()
        self.listener = TransformListener(self.tf, self)
        self.info = None
        self.markers = None
        self.pub = self.create_publisher(MarkerArray, '/demo/camera_view', 1)
        self.sub = self.create_subscription(CameraInfo, INFO, self.on_info, qos_profile_sensor_data)
        self.create_timer(1.0, self.tick)

    def on_info(self, msg):
        self.info = msg

    def tick(self):
        if self.markers is None and self.info is not None:
            self.build()
        if self.markers is not None:
            self.pub.publish(self.markers)

    def build(self):
        try:
            tf = self.tf.lookup_transform(BASE, self.info.header.frame_id, rclpy.time.Time()).transform
        except TransformException as e:
            self.get_logger().info(f'waiting for TF: {e}', throttle_duration_sec=5.0)
            return
        fx, cx = self.info.k[0], self.info.k[2]
        # Optical frame: x right, y down, z forward.
        rays = [rotate(tf.rotation, ((u - cx) / fx, 0.0, 1.0)) for u in (0, self.info.width)]
        left, right = (math.atan2(r[1], r[0]) for r in rays)
        ox, oy = tf.translation.x, tf.translation.y
        arc = [Point(x=ox + RANGE * math.cos(a), y=oy + RANGE * math.sin(a), z=0.02)
               for a in (left + (right - left) * i / STEPS for i in range(STEPS + 1))]
        apex = Point(x=ox, y=oy, z=0.02)

        fill = self.marker(0, Marker.TRIANGLE_LIST, 0.18)
        fill.scale.x = fill.scale.y = fill.scale.z = 1.0
        for a, b in zip(arc, arc[1:]):
            fill.points += [apex, b, a]   # counter-clockwise seen from above
        edge = self.marker(1, Marker.LINE_STRIP, 0.8)
        edge.scale.x = 0.015
        edge.points = [apex, *arc, apex]
        self.markers = MarkerArray(markers=[fill, edge])
        self.get_logger().info(f'camera view: {math.degrees(left):.1f} to {math.degrees(right):.1f} deg, {RANGE} m')
        # Done with the inputs: stop receiving them.
        self.destroy_subscription(self.sub)
        self.listener.unregister()

    @staticmethod
    def marker(mid, kind, alpha):
        m = Marker(ns='camera_view', id=mid, type=kind, action=Marker.ADD, frame_locked=True)
        m.header.frame_id = BASE   # stamp 0: use the latest TF
        m.pose.orientation.w = 1.0
        m.color.r, m.color.g, m.color.b, m.color.a = 0.0, 0.45, 0.9, alpha
        return m


def main():
    rclpy.init()
    node = CameraWedge()
    try:
        rclpy.spin(node)
    except (KeyboardInterrupt, rclpy.executors.ExternalShutdownException):
        pass


if __name__ == '__main__':
    main()
