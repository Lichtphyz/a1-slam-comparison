#!/usr/bin/env python3
"""Lets a Lichtblick panel that follows the robot send Nav2 goals (started by lichtblick_bridge.sh).

In:  /demo/goal   the panel's "Pose" click, in the panel's display frame (base_footprint)
Out: /goal_pose   the same pose, fixed in the map frame at the moment of the click

Without this, Nav2 gets a goal tied to the robot's own frame and loses it after 10 s, when the
click's time drops out of the TF buffer ("Extrapolation Error", 12-08 16:57).
Click while the robot is stopped or slow: the robot's newest pose is used, not the pose at click time.
"""
import math
import rclpy
from rclpy.node import Node
from geometry_msgs.msg import PoseStamped
from tf2_ros import Buffer, TransformException, TransformListener


def yaw_of(q):
    return math.atan2(2 * (q.w * q.z + q.x * q.y), 1 - 2 * (q.y * q.y + q.z * q.z))


class GoalRelay(Node):
    def __init__(self):
        super().__init__('goal_relay')
        self.buf = Buffer()
        self.listener = TransformListener(self.buf, self)
        self.pub = self.create_publisher(PoseStamped, '/goal_pose', 1)
        self.create_subscription(PoseStamped, '/demo/goal', self.on_goal, 1)

    def on_goal(self, m):
        try:
            tf = self.buf.lookup_transform('map', m.header.frame_id, rclpy.time.Time()).transform
        except TransformException as e:
            self.get_logger().error(f'goal dropped: {e}')
            return
        a = yaw_of(tf.rotation)
        x, y = m.pose.position.x, m.pose.position.y
        yaw = a + yaw_of(m.pose.orientation)
        out = PoseStamped()
        out.header.frame_id = 'map'
        out.header.stamp = self.get_clock().now().to_msg()
        out.pose.position.x = tf.translation.x + math.cos(a) * x - math.sin(a) * y
        out.pose.position.y = tf.translation.y + math.sin(a) * x + math.cos(a) * y
        out.pose.orientation.z, out.pose.orientation.w = math.sin(yaw / 2), math.cos(yaw / 2)
        self.pub.publish(out)
        self.get_logger().info(f'goal ({x:.2f}, {y:.2f}) in {m.header.frame_id} -> '
                               f'({out.pose.position.x:.2f}, {out.pose.position.y:.2f}) in map')


rclpy.init()
node = GoalRelay()
try:
    rclpy.spin(node)
except (KeyboardInterrupt, rclpy.executors.ExternalShutdownException):
    pass
