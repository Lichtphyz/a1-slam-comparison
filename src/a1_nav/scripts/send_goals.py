#!/usr/bin/env python3
"""Send NavigateToPose goals one after another and print how each one went.

    ros2 run a1_nav send_goals.py 1.0,0.5,0.0  2.0,-0.3,1.57  [--timeout 120]

Each goal is "x,y,yaw" in the map frame (yaw in radians). For every goal it prints
the Nav2 result, the time taken, and, when the fake A1 is running, the true final
position and heading error from /fake_a1/ground_truth.

A bring-up and testing tool, not the trial metrics pipeline.
"""

import argparse
import math
import re
import sys
import time

import rclpy
from geometry_msgs.msg import PoseStamped
from nav2_simple_commander.robot_navigator import BasicNavigator, TaskResult


def pose(nav, x, y, yaw):
    p = PoseStamped()
    p.header.frame_id = 'map'
    p.header.stamp = nav.get_clock().now().to_msg()
    p.pose.position.x, p.pose.position.y = x, y
    p.pose.orientation.z, p.pose.orientation.w = math.sin(yaw / 2), math.cos(yaw / 2)
    return p


def main():
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('goals', nargs='+', help='x,y,yaw in the map frame')
    ap.add_argument('--timeout', type=float, default=120.0, help='seconds per goal')
    argv = rclpy.utilities.remove_ros_args(sys.argv)[1:]
    # Goals like "-1.2,0.5,0" start with "-"; mark them as positional for argparse.
    goals = [a for a in argv if re.match(r'^-?[\d.]+,', a)]
    args = ap.parse_args([a for a in argv if a not in goals] + ['--'] + goals)

    rclpy.init()
    nav = BasicNavigator()
    truth = {}
    nav.create_subscription(PoseStamped, 'fake_a1/ground_truth',
                            lambda m: truth.update(pose=m.pose), 10)
    nav.waitUntilNav2Active(localizer='bt_navigator')

    failures = 0
    for i, text in enumerate(args.goals, 1):
        x, y, yaw = (float(v) for v in text.split(','))
        start = time.monotonic()
        nav.goToPose(pose(nav, x, y, yaw))
        while not nav.isTaskComplete():
            rclpy.spin_once(nav, timeout_sec=0.1)
            if time.monotonic() - start > args.timeout:
                nav.cancelTask()
        result = nav.getResult()
        elapsed = time.monotonic() - start
        line = f'goal {i} ({x:.2f}, {y:.2f}, {yaw:.2f}): {result.name} in {elapsed:.1f} s'
        for _ in range(5):
            rclpy.spin_once(nav, timeout_sec=0.05)
        if 'pose' in truth:
            p = truth['pose']
            th = 2 * math.atan2(p.orientation.z, p.orientation.w)
            dyaw = math.atan2(math.sin(th - yaw), math.cos(th - yaw))
            line += (f'; true final ({p.position.x:.2f}, {p.position.y:.2f}), '
                     f'error {math.hypot(p.position.x - x, p.position.y - y):.2f} m, '
                     f'{math.degrees(dyaw):+.0f} deg')
        print(line, flush=True)
        failures += result != TaskResult.SUCCEEDED

    nav.destroy_node()
    rclpy.try_shutdown()
    sys.exit(1 if failures else 0)


if __name__ == '__main__':
    main()
