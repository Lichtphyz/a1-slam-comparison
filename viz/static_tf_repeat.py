#!/usr/bin/env python3
"""Repeats the robot's fixed transforms on /tf_static every 2 s (started by lichtblick_bridge.sh).

/tf_static is normally sent once. If Lichtblick reconnects before a restarted foxglove_bridge has
discovered the robot, the bridge subscribes without the stored messages and the lidar and depth
points show "missing transform" (12-10). Repeating the same values fixes that within 2 s.
"""
import rclpy
from rclpy.node import Node
from rclpy.qos import DurabilityPolicy, QoSProfile
from tf2_msgs.msg import TFMessage


class StaticTfRepeat(Node):
    def __init__(self):
        super().__init__('static_tf_repeat')
        self.tfs = {}
        qos = QoSProfile(depth=100, durability=DurabilityPolicy.TRANSIENT_LOCAL)
        self.create_subscription(TFMessage, '/tf_static', self.on_tf, qos)
        self.pub = self.create_publisher(TFMessage, '/tf_static', QoSProfile(depth=1, durability=DurabilityPolicy.TRANSIENT_LOCAL))
        self.create_timer(2.0, self.repeat)

    def on_tf(self, m):
        for t in m.transforms:
            self.tfs[t.child_frame_id] = t

    def repeat(self):
        if self.tfs:
            self.pub.publish(TFMessage(transforms=list(self.tfs.values())))


rclpy.init()
node = StaticTfRepeat()
try:
    rclpy.spin(node)
except (KeyboardInterrupt, rclpy.executors.ExternalShutdownException):
    pass
