#!/usr/bin/env python3
"""Send NavigateToPose goals one after another and print how each one went.

    ros2 run a1_nav send_goals.py 1.0,0.5,0.0  2.0,-0.3,1.57  [--timeout 120]

Each goal is "x,y,yaw" in the map frame (yaw in radians). For every goal it prints
the Nav2 result, the time taken, and, when the fake A1 is running, the true final
position and heading error from /fake_a1/ground_truth.

Trial mode (2026-12-04): goals as course marks, for a robot parked on S at launch:

    ros2 run a1_nav send_goals.py --marks H1:-90 H2:-90 W3:-90 S:0 --wait --pass-through H1

MARK:HEADING = put the pointer on MARK (ground_truth/marks.csv, S frame) with the robot facing
HEADING degrees from S's heading (+ = left). The robot's map pose at launch is taken as "pointer
on S, facing S's heading" (pointer 0.133 m ahead of base_footprint, ground_truth/setup.csv), and
each mark is converted into a base_footprint goal in the map frame. Needed because the map frame
starts at the odometry origin (wherever the robot was at bring-up), not at S. The start pose and
every converted goal are printed, so the run can be analysed against the marks later.
--start MARK:HEADING: the robot is parked on another mark at launch (pointer on MARK, facing
HEADING in the S frame), e.g. --start H2:90 = on H2, facing H1. Default S:0.
--wait holds the robot at each reached goal until Enter is pressed (time for the tape reading);
marks listed in --pass-through (e.g. H1) are driven to without waiting.

A bring-up and testing tool, not the trial metrics pipeline.
"""

import argparse
import math
import re
import sys
import time

import csv
import os

import rclpy
from geometry_msgs.msg import PoseStamped
from rclpy.duration import Duration
from rclpy.time import Time
from tf2_ros import Buffer, TransformListener
from nav2_simple_commander.robot_navigator import BasicNavigator, TaskResult


def pose(nav, x, y, yaw):
    p = PoseStamped()
    p.header.frame_id = 'map'
    p.header.stamp = nav.get_clock().now().to_msg()
    p.pose.position.x, p.pose.position.y = x, y
    p.pose.orientation.z, p.pose.orientation.w = math.sin(yaw / 2), math.cos(yaw / 2)
    return p


HERE = os.path.dirname(os.path.realpath(__file__))
GT_DIRS = [os.path.join(HERE, '..', '..', '..', 'projects', 'slam-comparison', 'ground_truth'),
           os.path.expanduser('~/a1-robotics-ws/projects/slam-comparison/ground_truth'),
           '/ws/projects/slam-comparison/ground_truth']


def ground_truth():
    """(marks {name: (x, y)}, pointer offset m) from the repo's ground_truth/ folder."""
    for d in GT_DIRS:
        if os.path.exists(os.path.join(d, 'marks.csv')):
            with open(os.path.join(d, 'marks.csv')) as f:
                marks = {r['mark']: (float(r['x_m']), float(r['y_m'])) for r in csv.DictReader(f)}
            with open(os.path.join(d, 'setup.csv')) as f:
                setup = {r['key']: r['value'] for r in csv.DictReader(f)}
            return marks, float(setup['pointer_ahead_of_base_footprint_m'])
    sys.exit('ground_truth/marks.csv not found (looked in: ' + ', '.join(GT_DIRS) + ')')


def start_pose(nav, timeout=30.0):
    """The robot's current map -> base_footprint pose (x, y, yaw)."""
    buf = Buffer()
    TransformListener(buf, nav, spin_thread=True)   # own thread: the whole TF stream gets processed
    t_end = time.monotonic() + timeout
    last = ''
    while time.monotonic() < t_end:
        try:
            tf = buf.lookup_transform('map', 'base_footprint', Time())
            q = tf.transform.rotation
            return (tf.transform.translation.x, tf.transform.translation.y,
                    math.atan2(2 * (q.w * q.z + q.x * q.y), 1 - 2 * (q.y * q.y + q.z * q.z)))
        except Exception as e:   # not there yet
            last = str(e)
            time.sleep(0.2)
    sys.exit(f'no map -> base_footprint transform after {timeout:.0f} s (is SLAM running?): {last}')


def mark_goals(nav, specs, start='S:0'):
    """MARK:HEADING_DEG list -> [(label, x, y, yaw)] in the map frame, robot parked on start now."""
    marks, ptr = ground_truth()
    m0name, _, h0 = start.partition(':')
    if m0name not in marks:
        sys.exit(f'unknown start mark {m0name!r}; known: {", ".join(marks)}')
    m0x, m0y = marks[m0name]
    x0, y0, th0 = start_pose(nav)
    phi = th0 - math.radians(float(h0 or 0))      # S frame -> map rotation
    # pointer at start = base + ptr ahead; it sits on the start mark
    px, py = x0 + ptr * math.cos(th0), y0 + ptr * math.sin(th0)
    print(f'start (robot on {start}): map pose ({x0:.3f}, {y0:.3f}, {math.degrees(th0):.1f} deg); '
          f'pointer {ptr:.3f} m', flush=True)
    out = []
    for spec in specs:
        name, _, hdg = spec.partition(':')
        if name not in marks:
            sys.exit(f'unknown mark {name!r}; known: {", ".join(marks)}')
        h = math.radians(float(hdg or 0))
        mx, my = marks[name]
        bx, by = mx - ptr * math.cos(h) - m0x, my - ptr * math.sin(h) - m0y   # base, from start mark
        gx = px + bx * math.cos(phi) - by * math.sin(phi)
        gy = py + bx * math.sin(phi) + by * math.cos(phi)
        gyaw = math.atan2(math.sin(phi + h), math.cos(phi + h))
        print(f'  {spec}: mark ({mx:.3f}, {my:.3f}) in S -> goal ({gx:.3f}, {gy:.3f}, '
              f'{math.degrees(gyaw):.1f} deg) in map', flush=True)
        out.append((spec, gx, gy, gyaw))
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('goals', nargs='*', help='x,y,yaw in the map frame')
    ap.add_argument('--marks', nargs='+', metavar='MARK:HEADING',
                    help='goals as course marks (robot parked on S at launch), e.g. H2:-90 W3:-90 S:0')
    ap.add_argument('--start', default='S:0', metavar='MARK:HEADING',
                    help='with --marks: where the robot is parked at launch (default S:0)')
    ap.add_argument('--wait', action='store_true',
                    help='after each goal, wait for Enter before the next (tape reading)')
    ap.add_argument('--pass-through', nargs='+', default=[], metavar='MARK',
                    help='with --wait: marks not to wait at, e.g. H1')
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

    if args.marks:
        goals = mark_goals(nav, args.marks, args.start)
    elif args.goals:
        goals = [(t,) + tuple(float(v) for v in t.split(',')) for t in args.goals]
    else:
        sys.exit('give goals (x,y,yaw) or --marks')

    failures = 0
    for i, (label, x, y, yaw) in enumerate(goals, 1):
        start = time.monotonic()
        nav.goToPose(pose(nav, x, y, yaw))
        while not nav.isTaskComplete():
            rclpy.spin_once(nav, timeout_sec=0.1)
            if time.monotonic() - start > args.timeout:
                nav.cancelTask()
        result = nav.getResult()
        elapsed = time.monotonic() - start
        line = (f'goal {i} {label} ({x:.2f}, {y:.2f}, {yaw:.2f}): {result.name} in {elapsed:.1f} s '
                f'(wall clock {time.strftime("%H:%M:%S")})')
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
        if args.wait and i < len(goals) and label.split(':')[0] not in args.pass_through:
            input(f'  at {label.split(":")[0]}: take the reading, then Enter for the next goal ')

    # Exit without rclpy teardown: with --marks the TF listener's spin thread raises
    # ExternalShutdownException tracebacks during shutdown (harmless, but noisy).
    sys.stdout.flush()
    os._exit(1 if failures else 0)


if __name__ == '__main__':
    main()
