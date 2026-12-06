#!/usr/bin/env python3
"""Extract what the nav analysis needs from a nav trial bag into one .npz (run in the dev container).

    python3 nav_dump.py /data/bags/NAV_D_1_20261204 [more bags...]   -> /data/eval/nav/<bag>.npz

Saved arrays:
  pose_t, pose      robot pose in the map frame (x, y, yaw), at every odom -> base_footprint TF,
                    composed as map -> icp_odom -> odom -> base_footprint (latest of each)
  opose             the same moments in the odom frame (odom -> base_footprint; the local costmap's frame)
  map_info, map_grid   the last /map (SLAM occupancy grid) of the bag
  gcm_t, gcm_*      every /global_costmap/costmap (data as int8, origin x/y, resolution, size)
  lcm_t, lcm_*      every /local_costmap/costmap (odom frame)
  plan_t, plan_n, plan_xy   every /plan (concatenated; plan_n = points per plan)
  cmd_t, cmd        /cmd_vel_nav (v, w): what the controller asked for
  log_t, log_name, log_msg  /rosout lines from the nav nodes and rtabmap (warnings and the lines
                    the analysis counts: collision ahead, missed rate, recoveries)
Bags without some topic just lack those arrays.
"""
import math
import os
import sys

import numpy as np
import rosbag2_py
from rclpy.serialization import deserialize_message
from rosidl_runtime_py.utilities import get_message

TOPICS = ['/tf', '/map', '/global_costmap/costmap', '/local_costmap/costmap', '/plan', '/cmd_vel_nav', '/rosout']
LOG_KEYS = ('collision', 'missed', 'Running', 'clear', 'Clear', 'backup', 'BackUp', 'Wait', 'abort', 'Abort',
            'fail', 'Fail', 'lethal', 'Goal', 'goal', 'Reached', 'succeeded', 'recover', 'Recover')
OUT = '/data/eval/nav'


def yaw_of(q):
    return math.atan2(2 * (q.w * q.z + q.x * q.y), 1 - 2 * (q.y * q.y + q.z * q.z))


def compose(a, b):
    x, y, t = a
    c, s = math.cos(t), math.sin(t)
    return (x + c * b[0] - s * b[1], y + s * b[0] + c * b[1], t + b[2])


def dump(bag):
    r = rosbag2_py.SequentialReader()
    r.open(rosbag2_py.StorageOptions(uri=bag, storage_id=''), rosbag2_py.ConverterOptions('', ''))
    types = {t.name: t.type for t in r.get_all_topics_and_types()}
    present = [t for t in TOPICS if t in types]
    r.set_filter(rosbag2_py.StorageFilter(topics=present))
    cls = {t: get_message(types[t]) for t in present}
    tf = {'map': None, 'icp': None}
    pose_t, pose, opose = [], [], []
    last_map = None
    cm = {'gcm': ([], [], []), 'lcm': ([], [], [])}
    plan_t, plan_n, plan_xy = [], [], []
    cmd_t, cmd = [], []
    log_t, log_name, log_msg = [], [], []
    while r.has_next():
        topic, data, stamp = r.read_next()
        t = stamp * 1e-9
        m = deserialize_message(data, cls[topic])
        if topic == '/tf':
            for tr in m.transforms:
                p = (tr.transform.translation.x, tr.transform.translation.y, yaw_of(tr.transform.rotation))
                if tr.header.frame_id == 'map':
                    tf['map'] = p
                elif tr.header.frame_id == 'icp_odom' and tr.child_frame_id == 'odom':
                    tf['icp'] = p
                elif tr.header.frame_id == 'odom' and tr.child_frame_id == 'base_footprint':
                    if tf['map'] is not None and tf['icp'] is not None:
                        x, y, a = compose(compose(tf['map'], tf['icp']), p)
                        pose_t.append(t)
                        opose.append(p)
                        pose.append((x, y, math.atan2(math.sin(a), math.cos(a))))
        elif topic == '/map':
            last_map = m
        elif topic in ('/global_costmap/costmap', '/local_costmap/costmap'):
            k = 'gcm' if topic.startswith('/global') else 'lcm'
            i = m.info
            cm[k][0].append(t)
            cm[k][1].append((i.origin.position.x, i.origin.position.y, i.resolution, i.width, i.height))
            cm[k][2].append(np.array(m.data, dtype=np.int8).reshape(i.height, i.width))
        elif topic == '/plan':
            plan_t.append(t)
            plan_n.append(len(m.poses))
            plan_xy.extend((p.pose.position.x, p.pose.position.y) for p in m.poses)
        elif topic == '/cmd_vel_nav':
            cmd_t.append(t)
            cmd.append((m.linear.x, m.angular.z))
        elif topic == '/rosout':
            if m.level >= 30 or any(k in m.msg for k in LOG_KEYS):
                log_t.append(t)
                log_name.append(m.name)
                log_msg.append(m.msg[:300])
    out = dict(pose_t=np.array(pose_t), pose=np.array(pose), opose=np.array(opose), plan_t=np.array(plan_t), plan_n=np.array(plan_n),
               plan_xy=np.array(plan_xy), cmd_t=np.array(cmd_t), cmd=np.array(cmd),
               log_t=np.array(log_t), log_name=np.array(log_name), log_msg=np.array(log_msg))
    if last_map is not None:
        i = last_map.info
        out['map_info'] = np.array((i.origin.position.x, i.origin.position.y, i.resolution, i.width, i.height))
        out['map_grid'] = np.array(last_map.data, dtype=np.int8).reshape(i.height, i.width)
    for k, (ts, info, grids) in cm.items():
        if not ts:
            continue
        out[f'{k}_t'] = np.array(ts)
        out[f'{k}_info'] = np.array(info)
        # grids keep their own size; store as one object array
        g = np.empty(len(grids), dtype=object)
        g[:] = grids
        out[f'{k}_grid'] = g
    os.makedirs(OUT, exist_ok=True)
    name = os.path.basename(bag.rstrip('/'))
    np.savez_compressed(f'{OUT}/{name}.npz', **out)
    print(name, {k: (len(v) if hasattr(v, '__len__') else v) for k, v in out.items()})


if __name__ == '__main__':
    for b in sys.argv[1:]:
        dump(b)
