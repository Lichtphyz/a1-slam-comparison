#!/usr/bin/env python3
"""Copy recorded /tf to /tf during bag replay, dropping chosen transforms.

Why: the bags carry transforms we want to replace at replay time (the factory
pan-tilt camera pose base_link -> camera_link; later possibly the EKF's
odom -> base_footprint). Two publishers for the same parent -> child link make
TF jump between them, so the recorded one has to be removed, not overridden.

How it's used (see docs/bag-replay.md):
  ros2 bag play <bag> --clock --remap /tf:=/tf_bag
  python3 /ws/src/a1_slam/scripts/tf_filter_relay.py
  # then publish the replacement transform(s), e.g. a static_transform_publisher

Parameters:
  input_topic   (string, default /tf_bag)  where the bag's /tf was remapped to
  output_topic  (string, default /tf)
  drop          (string array, default ['base_link:camera_link'])
                "parent:child" pairs to remove; everything else passes through
                unchanged (same stamps, same values).

/tf_static is not touched: the bag keeps publishing it directly.
"""
import rclpy
from rclpy.clock import Clock, ClockType
from rclpy.executors import ExternalShutdownException
from rclpy.node import Node
from rclpy.qos import DurabilityPolicy, HistoryPolicy, QoSProfile, ReliabilityPolicy
from tf2_msgs.msg import TFMessage

# Same QoS that tf2 uses for /tf (and that the bags recorded): reliable,
# volatile, deep enough for bursts.
TF_QOS = QoSProfile(
    history=HistoryPolicy.KEEP_LAST,
    depth=100,
    reliability=ReliabilityPolicy.RELIABLE,
    durability=DurabilityPolicy.VOLATILE,
)


def parse_pairs(items):
    pairs = set()
    for item in items:
        parent, sep, child = item.partition(':')
        parent, child = parent.strip().lstrip('/'), child.strip().lstrip('/')
        if not sep or not parent or not child:
            raise ValueError(f"drop entry '{item}' must look like 'parent:child'")
        pairs.add((parent, child))
    return pairs


class TfFilterRelay(Node):
    def __init__(self):
        super().__init__('tf_filter_relay')
        in_topic = self.declare_parameter('input_topic', '/tf_bag').value
        out_topic = self.declare_parameter('output_topic', '/tf').value
        self.drop = parse_pairs(self.declare_parameter('drop', ['base_link:camera_link']).value)

        self.dropped = {pair: 0 for pair in self.drop}
        self.forwarded = 0

        self.pub = self.create_publisher(TFMessage, out_topic, TF_QOS)
        self.create_subscription(TFMessage, in_topic, self.on_tf, TF_QOS)
        # Wall-clock timer: keeps reporting even when sim time is paused or absent.
        self.create_timer(5.0, self.report, clock=Clock(clock_type=ClockType.STEADY_TIME))

        names = ', '.join(f'{p} -> {c}' for p, c in sorted(self.drop))
        self.get_logger().info(f'relaying {in_topic} -> {out_topic}, dropping: {names}')

    def on_tf(self, msg):
        keep = []
        for t in msg.transforms:
            key = (t.header.frame_id.lstrip('/'), t.child_frame_id.lstrip('/'))
            if key in self.dropped:
                self.dropped[key] += 1
            else:
                keep.append(t)
        if keep:
            self.pub.publish(TFMessage(transforms=keep))
            self.forwarded += len(keep)

    def report(self):
        counts = ', '.join(f'{p}->{c}: {n}' for (p, c), n in sorted(self.dropped.items()))
        self.get_logger().info(f'forwarded {self.forwarded} transforms; dropped {counts}')
        # A drop pair that never shows up is probably a typo in a frame name.
        if self.forwarded > 0:
            for (p, c), n in self.dropped.items():
                if n == 0:
                    self.get_logger().warn(f'{p} -> {c} has not appeared on the input; check the frame names')


def main():
    rclpy.init()
    node = TfFilterRelay()
    try:
        rclpy.spin(node)
    except (KeyboardInterrupt, ExternalShutdownException):  # Ctrl+C
        pass
    finally:
        node.destroy_node()
        rclpy.try_shutdown()


if __name__ == '__main__':
    main()
