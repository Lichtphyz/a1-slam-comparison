#!/usr/bin/env python3
"""Wheels-up steering map: send cmd_vel (v, w) steps, read back /vel_raw (v, steer deg)."""
import math, time, rclpy
from rclpy.node import Node
from geometry_msgs.msg import Twist

V = [0.10, 0.20, -0.10]
W = [0.0, 0.2, -0.2, 0.4, -0.4, 0.7, -0.7, 1.0, -1.0, 1.5, -1.5, 2.0, -2.0]
EXTRA = [(0.0, 0.5), (0.0, -0.5)]
HOLD, ZERO, AVG = 1.5, 1.0, 0.5
L = 0.1935

class T(Node):
    def __init__(s):
        super().__init__('steer_map_test')
        s.pub = s.create_publisher(Twist, 'cmd_vel', 1)
        s.sub = s.create_subscription(Twist, 'vel_raw', s.cb, 10)
        s.buf = []
    def cb(s, m): s.buf.append((time.time(), m.linear.x, m.linear.y))
    def send(s, v, w, dur):
        t = Twist(); t.linear.x = v; t.angular.z = w
        end = time.time() + dur
        while time.time() < end:
            s.pub.publish(t); rclpy.spin_once(s, timeout_sec=0.05)

rclpy.init(); n = T()
n.send(0.0, 0.0, 1.0)
print(f"{'v_cmd':>6} {'w_cmd':>6} {'v_rep':>7} {'d_rep':>7} {'d_bike':>7} {'w/v':>6}")
try:
    for v, w in [(v, w) for v in V for w in W] + EXTRA:
        n.buf.clear(); t0 = time.time()
        n.send(v, w, HOLD)
        s = [b for b in n.buf if b[0] > t0 + HOLD - AVG]
        vr = sum(b[1] for b in s) / max(len(s), 1); dr = sum(b[2] for b in s) / max(len(s), 1)
        db = math.degrees(math.atan(w * L / v)) if v else float('nan')
        print(f"{v:6.2f} {w:6.2f} {vr:7.3f} {dr:7.1f} {db:7.1f} {(w/v if v else float('nan')):6.2f}", flush=True)
        n.send(0.0, 0.0, ZERO)
finally:
    n.send(0.0, 0.0, 1.0); n.destroy_node(); rclpy.shutdown()
