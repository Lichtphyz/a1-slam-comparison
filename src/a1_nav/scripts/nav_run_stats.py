#!/usr/bin/env python3
"""Driving-behaviour summary of a Nav2 run bag, for comparing controller/planner configs.

    ros2 run a1_nav nav_run_stats.py /data/bags/NAV_1_20261129_1455 [more bags...]

Reads only what a nav run records anyway (/odom, /imu/data, the controller command,
/plan, optionally /rosout) and prints one block per bag:

  moving / reverse   time the robot actually moved (|odom vx| > 0.02 m/s), and the share
                     of it spent reversing. Direction switches = forward<->reverse changes.
  planned reverse    share of each /plan's length that the planner itself drives in
                     reverse (averaged over the plans). Separates "the planner asked for
                     it" (reverse_penalty) from "the controller did it on its own".
  steering flips/m   sign changes of the commanded curvature w/v per metre driven,
                     ignoring |curvature| < 0.3 1/m (near-straight). High = oscillation.
  crawl commands     share of moving commands with 0 < |v| < 0.06 m/s; the A1 doesn't
                     move reliably that slowly (navigation.md, robot runs 11-29).
  turn stalls        intervals >= 1 s (0.5 s averages) where the command asks for a yaw
                     rate > 0.1 rad/s but the gyro shows < 30% of it (wheels scrubbing,
                     robot not turning).
  rate warnings      controller_server "missed its desired rate" lines in /rosout, if
                     /rosout was recorded (a CPU-load symptom on the Jetson).

The command topic is the first of /cmd_vel_auto, /cmd_vel_nav, /cmd_vel found in the bag
(the 11-29 bags predate twist_mux and have no /cmd_vel_auto).

A bring-up and tuning tool for the nav stack, not the SLAM-comparison metrics pipeline.
"""

import argparse
import math
import sys

import rosbag2_py
from rclpy.serialization import deserialize_message
from rosidl_runtime_py.utilities import get_message

CMD_TOPICS = ('/cmd_vel_auto', '/cmd_vel_nav', '/cmd_vel')
MOVING = 0.02          # m/s, odom speed counted as moving
CRAWL = 0.06           # m/s
CURV_MIN = 0.3         # 1/m, curvature below this counts as straight for flips
STALL_W_CMD = 0.1      # rad/s
STALL_RATIO = 0.3      # turned at < 30% of the asked yaw rate
STALL_BIN = 0.5        # s, averaging window
STALL_MIN_T = 1.0      # s


def read_bag(path, wanted):
    reader = rosbag2_py.SequentialReader()
    reader.open(rosbag2_py.StorageOptions(uri=path, storage_id=''),
                rosbag2_py.ConverterOptions('', ''))
    types = {t.name: t.type for t in reader.get_all_topics_and_types()}
    present = [t for t in wanted if t in types]
    reader.set_filter(rosbag2_py.StorageFilter(topics=present))
    msgs = {t: [] for t in present}
    classes = {t: get_message(types[t]) for t in present}
    while reader.has_next():
        topic, data, stamp = reader.read_next()
        msgs[topic].append((stamp * 1e-9, deserialize_message(data, classes[topic])))
    return msgs


def plan_reverse_share(path_msg):
    """Share of the path length where travel direction opposes the pose heading."""
    poses = path_msg.poses
    total = rev = 0.0
    for a, b in zip(poses, poses[1:]):
        dx = b.pose.position.x - a.pose.position.x
        dy = b.pose.position.y - a.pose.position.y
        d = math.hypot(dx, dy)
        if d < 1e-6:
            continue
        q = a.pose.orientation
        yaw = math.atan2(2 * (q.w * q.z + q.x * q.y), 1 - 2 * (q.y * q.y + q.z * q.z))
        total += d
        if dx * math.cos(yaw) + dy * math.sin(yaw) < 0:
            rev += d
    return rev / total if total > 0 else None


def stats(path):
    msgs = read_bag(path, ['/odom', '/imu/data', '/plan', '/rosout', *CMD_TOPICS])
    cmd_topic = next((t for t in CMD_TOPICS if msgs.get(t)), None)
    odom = msgs.get('/odom', [])
    if not odom or cmd_topic is None:
        return {'error': 'needs /odom and a command topic'}
    out = {'cmd topic': cmd_topic}

    # Odometry: moving time, reverse share, distance, direction switches.
    moving_t = rev_t = dist = 0.0
    switches, last_dir = 0, 0
    for (t0, m0), (t1, _) in zip(odom, odom[1:]):
        dt = t1 - t0
        if dt <= 0 or dt > 0.5:
            continue
        vx = m0.twist.twist.linear.x
        if abs(vx) > MOVING:
            moving_t += dt
            dist += abs(vx) * dt
            d = 1 if vx > 0 else -1
            if vx < 0:
                rev_t += dt
            if last_dir and d != last_dir:
                switches += 1
            last_dir = d
    out['duration s'] = odom[-1][0] - odom[0][0]
    out['moving s'] = moving_t
    out['distance m'] = dist
    out['reverse share'] = rev_t / moving_t if moving_t else 0.0
    out['direction switches'] = switches

    # Commands: steering flips per metre, crawl share.
    cmds = msgs[cmd_topic]
    flips, last_sign, crawl, moving_cmds = 0, 0, 0, 0
    for _, c in cmds:
        v, w = c.linear.x, c.angular.z
        if abs(v) < 1e-3:
            continue
        moving_cmds += 1
        if abs(v) < CRAWL:
            crawl += 1
        k = w / v
        if abs(k) >= CURV_MIN:
            s = 1 if k > 0 else -1
            if last_sign and s != last_sign:
                flips += 1
            last_sign = s
    out['steering flips/m'] = flips / dist if dist > 0 else float('nan')
    out['crawl share'] = crawl / moving_cmds if moving_cmds else 0.0

    # Turn stalls: the command asks to turn, the gyro says the robot isn't turning.
    # The gyro is noisy (+-0.15 rad/s samples during the 11-29 stall), so compare
    # STALL_BIN averages: a bin stalls when the robot was told to turn (|w| > STALL_W_CMD),
    # the wheels are turning (|odom v| > 0.03; this excludes stops and cusps), but the
    # gyro shows < STALL_RATIO of the asked yaw rate.
    imu = msgs.get('/imu/data', [])
    stall_runs = []
    if imu and cmds:
        bins = {}
        ci = oi = 0
        for t, m in imu:
            while ci + 1 < len(cmds) and cmds[ci + 1][0] <= t:
                ci += 1
            while oi + 1 < len(odom) and odom[oi + 1][0] <= t:
                oi += 1
            ct, c = cmds[ci]
            if not 0 <= t - ct < 0.5:
                continue   # no fresh command: robot was not being driven
            b = bins.setdefault(int(t / STALL_BIN), [0, 0.0, 0.0, 0.0])
            b[0] += 1
            b[1] += abs(odom[oi][1].twist.twist.linear.x)
            b[2] += c.angular.z
            b[3] += m.angular_velocity.z
        stalled = []
        for k, (n, v, w, g) in sorted(bins.items()):
            v, w, g = v / n, w / n, g / n
            if v > 0.03 and abs(w) > STALL_W_CMD and g * w < STALL_RATIO * w * w:
                stalled.append(k)
        run = []
        for k in stalled + [None]:
            if run and (k is None or k != run[-1] + 1):
                if len(run) * STALL_BIN >= STALL_MIN_T:
                    stall_runs.append((run[0] * STALL_BIN - odom[0][0], len(run) * STALL_BIN))
                run = []
            if k is not None:
                run.append(k)
    out['turn stalls'] = (f'{len(stall_runs)} ({sum(d for _, d in stall_runs):.1f} s)'
                          + ''.join(f'\n{"":25s}at {s:.0f} s for {d:.1f} s' for s, d in stall_runs))

    # Plans: how much reversing the planner itself asks for.
    shares = [s for s in (plan_reverse_share(m) for _, m in msgs.get('/plan', [])) if s is not None]
    out['plans'] = len(shares)
    out['planned reverse share'] = sum(shares) / len(shares) if shares else float('nan')

    if '/rosout' in msgs:
        out['rate warnings'] = sum(1 for _, m in msgs['/rosout']
                                   if 'missed its desired rate' in m.msg)
    else:
        out['rate warnings'] = 'n/a (no /rosout)'
    return out


def fmt(v):
    return f'{v:.3g}' if isinstance(v, float) else str(v)


def main():
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('bags', nargs='+')
    args = ap.parse_args()
    for bag in args.bags:
        print(f'== {bag}')
        for k, v in stats(bag).items():
            if k.endswith('share') and isinstance(v, float) and not math.isnan(v):
                v = f'{v:.0%}'
            print(f'  {k:22s} {fmt(v)}')
    return 0


if __name__ == '__main__':
    sys.exit(main())
