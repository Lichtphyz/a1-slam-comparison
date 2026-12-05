#!/usr/bin/env python3
"""Heading sources of a bag into one .npz, for the odometry heading check (run in the dev container).

    python3 imu_dump.py /data/bags/FT_L_20261204_1447 [OUT.npz]

Arrays (t = bag receive time, s):
  imu_t, imu_yaw, imu_wz        /imu/data: Madgwick filter output orientation yaw, and its gyro z
  raw_t, raw_wz                 /imu/data_raw: gyro z straight from the driver
  mag_t, mag                    /imu/mag: magnetic field x, y, z
  odom_t, odom_yaw, odom_wz, odom_v    /odom: the EKF output recorded on the robot
  oraw_t, oraw_v, oraw_yaw      /odom_raw: wheel speed and the bicycle-model heading
"""
import math
import os
import sys

import numpy as np
import rosbag2_py
from rclpy.serialization import deserialize_message
from rosidl_runtime_py.utilities import get_message

TOPICS = ['/imu/data', '/imu/data_raw', '/imu/mag', '/odom', '/odom_raw']


def yaw_of(q):
    return math.atan2(2 * (q.w * q.z + q.x * q.y), 1 - 2 * (q.y * q.y + q.z * q.z))


bag = sys.argv[1]
out = sys.argv[2] if len(sys.argv) > 2 else f'/data/eval/odom_check/{os.path.basename(bag.rstrip("/"))}_heading.npz'
r = rosbag2_py.SequentialReader()
r.open(rosbag2_py.StorageOptions(uri=bag, storage_id=''), rosbag2_py.ConverterOptions('', ''))
types = {t.name: t.type for t in r.get_all_topics_and_types()}
r.set_filter(rosbag2_py.StorageFilter(topics=[t for t in TOPICS if t in types]))
cls = {t: get_message(types[t]) for t in TOPICS if t in types}
d = {k: [] for k in ['imu', 'raw', 'mag', 'odom', 'oraw']}
while r.has_next():
    topic, data, stamp = r.read_next()
    t = stamp * 1e-9
    m = deserialize_message(data, cls[topic])
    if topic == '/imu/data':
        d['imu'].append((t, yaw_of(m.orientation), m.angular_velocity.z))
    elif topic == '/imu/data_raw':
        d['raw'].append((t, m.angular_velocity.z))
    elif topic == '/imu/mag':
        d['mag'].append((t, m.magnetic_field.x, m.magnetic_field.y, m.magnetic_field.z))
    elif topic == '/odom':
        d['odom'].append((t, yaw_of(m.pose.pose.orientation), m.twist.twist.angular.z, m.twist.twist.linear.x))
    elif topic == '/odom_raw':
        d['oraw'].append((t, m.twist.twist.linear.x, yaw_of(m.pose.pose.orientation)))
a = {k: np.array(v) for k, v in d.items()}
os.makedirs(os.path.dirname(out), exist_ok=True)
np.savez(out, imu_t=a['imu'][:, 0], imu_yaw=a['imu'][:, 1], imu_wz=a['imu'][:, 2],
         raw_t=a['raw'][:, 0], raw_wz=a['raw'][:, 1], mag_t=a['mag'][:, 0], mag=a['mag'][:, 1:],
         odom_t=a['odom'][:, 0], odom_yaw=a['odom'][:, 1], odom_wz=a['odom'][:, 2], odom_v=a['odom'][:, 3],
         oraw_t=a['oraw'][:, 0], oraw_v=a['oraw'][:, 1], oraw_yaw=a['oraw'][:, 2])
print(out, {k: len(v) for k, v in a.items()})
