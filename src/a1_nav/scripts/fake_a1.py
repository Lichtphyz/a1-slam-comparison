#!/usr/bin/env python3
"""Kinematic stand-in for the A1 so the Nav2 stacks can be tested without the robot.

Not a physics simulator. It reproduces the chassis behaviour measured in
docs/navigation.md and the robot's topic/TF interface, so the Nav2 configs can be
exercised closed-loop on a saved map:

  /cmd_vel  ->  firmware model:  delta = atan(wz * L_fw / vx),  clamped +35 / -45 deg,
                                 vx = 0 -> no motion and no steering
            ->  motion model:    bicycle about the rear axle with L_eff (the floor
                                 achieves ~10% less turn than commanded)
  publishes /odom, TF odom->base_footprint, static base_footprint->base_link->laser,
            /scan (720 beams, ray-cast on the map), /fake_a1/ground_truth (pose in map)

Like the real control board, it keeps executing the last command with no timeout
(cmd_timeout:=0). Set cmd_timeout > 0 to change that.

Parameters: map (YAML path, required), x / y / yaw (start pose in the map frame),
odom_noise (fractional std of speed and yaw-rate error; 0 = perfect odometry),
scan_noise (m), cmd_timeout (s).
"""

import math
import os

import numpy as np
import rclpy
import yaml
from geometry_msgs.msg import PoseStamped, TransformStamped, Twist
from nav_msgs.msg import Odometry
from rclpy.node import Node
from sensor_msgs.msg import LaserScan
from tf2_ros import StaticTransformBroadcaster, TransformBroadcaster

# Chassis (docs/navigation.md)
L_FIRMWARE = 0.19        # wheelbase the firmware uses to turn wz into a steering angle
L_EFFECTIVE = 0.21       # wheelbase that matches the achieved turning on the floor
REAR_AXLE_X = -0.097     # rear axle in base_footprint (origin mid-wheelbase)
DELTA_LEFT = math.radians(35.0)
DELTA_RIGHT = math.radians(-45.0)
V_MAX, V_MIN = 0.35, -0.35   # firmware speed limits are generous; Nav2 limits to 0.2/-0.1

# Sensor frames (robot URDF, as recorded in the bags)
BASE_LINK_Z = 0.021
LASER_XYZ = (0.006, 0.0, 0.149)
N_BEAMS = 720
RANGE_MIN, RANGE_MAX = 0.05, 12.0


def yaw_to_quat(yaw):
    return (0.0, 0.0, math.sin(yaw / 2.0), math.cos(yaw / 2.0))


def read_pgm(path):
    with open(path, 'rb') as f:
        data = f.read()
    tokens, pos = [], 0
    while len(tokens) < 4:   # magic, width, height, maxval (skipping comments)
        while data[pos:pos + 1].isspace():
            pos += 1
        if data[pos:pos + 1] == b'#':
            pos = data.index(b'\n', pos) + 1
            continue
        end = pos
        while not data[end:end + 1].isspace():
            end += 1
        tokens.append(data[pos:end])
        pos = end
    if tokens[0] != b'P5':
        raise ValueError(f'{path}: only binary PGM (P5) is supported')
    width, height, maxval = int(tokens[1]), int(tokens[2]), int(tokens[3])
    pixels = np.frombuffer(data, dtype=np.uint8 if maxval < 256 else '>u2',
                           count=width * height, offset=pos + 1)
    return pixels.reshape(height, width).astype(np.float64) / maxval


class OccupancyMap:
    def __init__(self, yaml_path):
        with open(yaml_path) as f:
            meta = yaml.safe_load(f)
        image = meta['image']
        if not os.path.isabs(image):
            image = os.path.join(os.path.dirname(os.path.abspath(yaml_path)), image)
        pixels = read_pgm(image)
        occ_prob = pixels if meta.get('negate', 0) else 1.0 - pixels
        # Row 0 of the image is the top of the map; flip so row index grows with y.
        self.occupied = np.flipud(occ_prob > meta.get('occupied_thresh', 0.65))
        self.res = float(meta['resolution'])
        self.ox, self.oy = float(meta['origin'][0]), float(meta['origin'][1])
        self.h, self.w = self.occupied.shape

    def raycast(self, x, y, yaw, angles):
        """Distance to the first occupied cell along each beam (inf if none)."""
        steps = np.arange(RANGE_MIN, RANGE_MAX, self.res * 0.5)
        dirs = yaw + angles
        px = x + np.outer(np.cos(dirs), steps)
        py = y + np.outer(np.sin(dirs), steps)
        ix = np.floor((px - self.ox) / self.res).astype(int)
        iy = np.floor((py - self.oy) / self.res).astype(int)
        inside = (ix >= 0) & (ix < self.w) & (iy >= 0) & (iy < self.h)
        hit = np.zeros_like(inside)
        hit[inside] = self.occupied[iy[inside], ix[inside]]
        first = np.argmax(hit, axis=1)
        ranges = steps[first]
        ranges[~hit.any(axis=1)] = np.inf
        return ranges

    def collides(self, x, y, yaw, footprint):
        c, s = math.cos(yaw), math.sin(yaw)
        for fx, fy in footprint:
            ix = int((x + c * fx - s * fy - self.ox) / self.res)
            iy = int((y + s * fx + c * fy - self.oy) / self.res)
            if 0 <= ix < self.w and 0 <= iy < self.h and self.occupied[iy, ix]:
                return True
        return False


class FakeA1(Node):
    def __init__(self):
        super().__init__('fake_a1')
        self.declare_parameter('map', '')
        self.declare_parameter('x', 0.0)
        self.declare_parameter('y', 0.0)
        self.declare_parameter('yaw', 0.0)
        self.declare_parameter('odom_noise', 0.0)
        self.declare_parameter('scan_noise', 0.01)
        self.declare_parameter('cmd_timeout', 0.0)
        p = lambda n: self.get_parameter(n).value  # noqa: E731

        if not p('map'):
            raise RuntimeError('fake_a1 needs the map:= parameter (map YAML)')
        self.map = OccupancyMap(p('map'))
        self.odom_noise, self.scan_noise = p('odom_noise'), p('scan_noise')
        self.cmd_timeout = p('cmd_timeout')
        self.rng = np.random.default_rng(1)

        # True pose (map frame) and odometry pose (odom frame), both of base_footprint.
        self.true = [p('x'), p('y'), p('yaw')]
        self.odom = [0.0, 0.0, 0.0]
        self.v = self.wz_actual = 0.0
        self.cmd = Twist()
        self.cmd_time = self.get_clock().now()
        self.collisions = 0
        self.in_collision = False
        # Outline used for the collision count: the footprint corners and edge midpoints.
        corners = [(0.150, 0.110), (0.150, -0.110), (-0.131, -0.110), (-0.187, -0.065),
                   (-0.187, 0.065), (-0.131, 0.110)]
        self.outline = corners + [((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
                                  for a, b in zip(corners, corners[1:] + corners[:1])]

        self.angles = -math.pi + np.arange(N_BEAMS) * (2 * math.pi / N_BEAMS)
        self.create_subscription(Twist, 'cmd_vel', self.on_cmd, 10)
        self.odom_pub = self.create_publisher(Odometry, 'odom', 10)
        self.scan_pub = self.create_publisher(LaserScan, 'scan', 10)
        self.truth_pub = self.create_publisher(PoseStamped, 'fake_a1/ground_truth', 10)
        self.tf = TransformBroadcaster(self)
        self.static_tf = StaticTransformBroadcaster(self)
        self.publish_static()

        self.dt = 0.02
        self.last = self.get_clock().now()
        self.create_timer(self.dt, self.step)
        self.create_timer(0.1, self.publish_scan)
        self.get_logger().info(
            f'fake A1 at ({self.true[0]:.2f}, {self.true[1]:.2f}, {self.true[2]:.2f}) on '
            f'{p("map")}; odom_noise={self.odom_noise}, cmd_timeout={self.cmd_timeout}')

    def on_cmd(self, msg):
        self.cmd = msg
        self.cmd_time = self.get_clock().now()

    def firmware(self):
        """cmd_vel -> (speed, steering angle) as the A1 board does it."""
        vx, wz = self.cmd.linear.x, self.cmd.angular.z
        age = (self.get_clock().now() - self.cmd_time).nanoseconds * 1e-9
        if self.cmd_timeout > 0.0 and age > self.cmd_timeout:
            vx = wz = 0.0
        vx = min(max(vx, V_MIN), V_MAX)
        if abs(vx) < 1e-4:
            return 0.0, 0.0          # v = 0: no motion, the turn rate is ignored
        delta = math.atan(wz * L_FIRMWARE / vx)
        return vx, min(max(delta, DELTA_RIGHT), DELTA_LEFT)

    @staticmethod
    def advance(pose, v, delta, dt):
        """Bicycle model about the rear axle; pose is base_footprint (mid-wheelbase)."""
        x, y, yaw = pose
        rx, ry = x + REAR_AXLE_X * math.cos(yaw), y + REAR_AXLE_X * math.sin(yaw)
        wz = v * math.tan(delta) / L_EFFECTIVE
        rx += v * math.cos(yaw) * dt
        ry += v * math.sin(yaw) * dt
        yaw = math.atan2(math.sin(yaw + wz * dt), math.cos(yaw + wz * dt))
        return [rx - REAR_AXLE_X * math.cos(yaw), ry - REAR_AXLE_X * math.sin(yaw), yaw], wz

    def step(self):
        now = self.get_clock().now()
        dt = min((now - self.last).nanoseconds * 1e-9, 0.1)
        self.last = now
        v, delta = self.firmware()
        self.true, wz = self.advance(self.true, v, delta, dt)
        # Odometry: the same motion, optionally with speed and yaw-rate errors.
        v_od, d_od = v, delta
        if self.odom_noise > 0.0 and v != 0.0:
            v_od = v * (1.0 + self.rng.normal(0.0, self.odom_noise))
            w_od = wz * (1.0 + self.rng.normal(0.0, self.odom_noise))
            d_od = math.atan(w_od * L_EFFECTIVE / v_od)
        self.odom, wz_od = self.advance(self.odom, v_od, d_od, dt)

        hit = self.map.collides(*self.true, self.outline)
        if hit and not self.in_collision:
            self.collisions += 1
            self.get_logger().warn(f'COLLISION #{self.collisions} at '
                                   f'({self.true[0]:.2f}, {self.true[1]:.2f})')
        self.in_collision = hit

        stamp = now.to_msg()
        q = yaw_to_quat(self.odom[2])
        t = TransformStamped()
        t.header.stamp, t.header.frame_id, t.child_frame_id = stamp, 'odom', 'base_footprint'
        t.transform.translation.x, t.transform.translation.y = self.odom[0], self.odom[1]
        (t.transform.rotation.x, t.transform.rotation.y,
         t.transform.rotation.z, t.transform.rotation.w) = q
        self.tf.sendTransform(t)

        od = Odometry()
        od.header.stamp, od.header.frame_id, od.child_frame_id = stamp, 'odom', 'base_footprint'
        od.pose.pose.position.x, od.pose.pose.position.y = self.odom[0], self.odom[1]
        (od.pose.pose.orientation.x, od.pose.pose.orientation.y,
         od.pose.pose.orientation.z, od.pose.pose.orientation.w) = q
        od.twist.twist.linear.x, od.twist.twist.angular.z = v_od, wz_od
        self.odom_pub.publish(od)

        gt = PoseStamped()
        gt.header.stamp, gt.header.frame_id = stamp, 'map'
        gt.pose.position.x, gt.pose.position.y = self.true[0], self.true[1]
        (gt.pose.orientation.x, gt.pose.orientation.y,
         gt.pose.orientation.z, gt.pose.orientation.w) = yaw_to_quat(self.true[2])
        self.truth_pub.publish(gt)

    def publish_scan(self):
        x, y, yaw = self.true
        lx = x + LASER_XYZ[0] * math.cos(yaw)
        ly = y + LASER_XYZ[0] * math.sin(yaw)
        ranges = self.map.raycast(lx, ly, yaw, self.angles)
        if self.scan_noise > 0.0:
            finite = np.isfinite(ranges)
            ranges[finite] += self.rng.normal(0.0, self.scan_noise, finite.sum())
        msg = LaserScan()
        msg.header.stamp = self.get_clock().now().to_msg()
        msg.header.frame_id = 'laser'
        msg.angle_min, msg.angle_max = -math.pi, math.pi
        msg.angle_increment = 2 * math.pi / N_BEAMS
        msg.scan_time, msg.time_increment = 0.1, 0.0
        msg.range_min, msg.range_max = RANGE_MIN, RANGE_MAX
        msg.ranges = ranges.astype(np.float32).tolist()
        self.scan_pub.publish(msg)

    def publish_static(self):
        stamp = self.get_clock().now().to_msg()
        out = []
        for parent, child, xyz in (('base_footprint', 'base_link', (0.0, 0.0, BASE_LINK_Z)),
                                   ('base_link', 'laser', LASER_XYZ)):
            t = TransformStamped()
            t.header.stamp, t.header.frame_id, t.child_frame_id = stamp, parent, child
            (t.transform.translation.x, t.transform.translation.y,
             t.transform.translation.z) = xyz
            t.transform.rotation.w = 1.0
            out.append(t)
        self.static_tf.sendTransform(out)


def main():
    rclpy.init()
    node = FakeA1()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.get_logger().info(f'collisions: {node.collisions}')
        node.destroy_node()
        rclpy.try_shutdown()


if __name__ == '__main__':
    main()
