#!/usr/bin/env python3
"""Waypoint error and return-to-start per bag and config (metric step).

Input: <eval>/metric_input_all.csv (metric_input.py) + ground_truth/setup.csv.
Output: <eval>/metrics.csv (one row per bag x config, read by aggregate.py) and
        <eval>/metric_visits.csv (every visit's error, for figures and checks).

Definitions (decided 2026-12-04, decisions.md):
- Position used: the pointer (pin under the front bumper), = base_footprint pose + pointer_ahead_m
  along the heading; the marks are pointer positions in S's frame (x = S heading, y = left).
- Pose used: each config's LIVE estimate at the end of the stop (what the robot believed then),
  not RTAB-Map's optimized graph. Odometry only = the bag's /odom, same method.
- Anchored (headline): the config's own pose at the start stop is S (robot placed flush:
  pointer on the cross, heading along x). Every later visit is expressed in that frame and
  compared with its mark: drift as experienced live.
- Best-fit (second column): 2-D rotation + translation (no scale) fitted over all visits
  (both S stops included) to the marks, then the same residuals (TUM-ATE style).
- Waypoint error per bag/config: RMSE and max over the W/H visits (S excluded); visits where the
  config had no pose count as missing, not zero. Parking: the mark is the truth; the sheet's ring
  readings are the tolerance (visits with a miss > 3 cm are counted in n_far, not corrected).
- Return-to-start (anchored frame): position = |estimated end - true end|, true end = the final
  S reading (dx, dy; start = 0, placed flush); heading = |estimated yaw change - true yaw change|,
  true yaw from the tyre gaps on the RIGHT side: atan((front - rear) / wheelbase), front > rear =
  nose turned left = positive yaw.

usage: metrics.py [EVAL_ROOT]
"""
import csv
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
GT = os.path.join(HERE, '..', 'ground_truth')
WHEELBASE = 0.1935      # m, front-rear axle distance (tyre-gap heading)
FAR_CM = 3.0            # ring reading above this = a real miss, flagged
CFGS = ['odom', 'A', 'B1', 'C', 'D']


def num(s):
    try:
        return float(s)
    except (TypeError, ValueError):
        return None


def wrap(a):
    return (a + math.pi) % (2 * math.pi) - math.pi


def pointer(x, y, yaw, d):
    return x + d * math.cos(yaw), y + d * math.sin(yaw)


def to_frame(p, origin, yaw0):
    dx, dy = p[0] - origin[0], p[1] - origin[1]
    c, s = math.cos(yaw0), math.sin(yaw0)
    return c * dx + s * dy, -s * dx + c * dy


def fit_rigid(src, dst):
    """2-D rotation + translation (no scale) minimising |R src + t - dst|^2 (Kabsch)."""
    n = len(src)
    cs = [sum(p[i] for p in src) / n for i in (0, 1)]
    cd = [sum(p[i] for p in dst) / n for i in (0, 1)]
    sxx = sxy = 0.0
    for (a, b), (c, d) in zip(src, dst):
        a, b, c, d = a - cs[0], b - cs[1], c - cd[0], d - cd[1]
        sxx += a * c + b * d
        sxy += a * d - b * c
    th = math.atan2(sxy, sxx)
    co, si = math.cos(th), math.sin(th)
    t = (cd[0] - (co * cs[0] - si * cs[1]), cd[1] - (si * cs[0] + co * cs[1]))
    return lambda p: (co * p[0] - si * p[1] + t[0], si * p[0] + co * p[1] + t[1])


def rmse(v):
    return math.sqrt(sum(e * e for e in v) / len(v)) if v else None


def main():
    root = sys.argv[1] if len(sys.argv) > 1 else (
        '/data/eval' if os.path.isdir('/data/eval') else os.path.expanduser('~/Projects/a1/data/eval'))
    with open(os.path.join(root, 'metric_input_all.csv'), newline='') as f:
        rows = list(csv.DictReader(f))
    bags = {}
    for r in rows:
        bags.setdefault(r['bag'], []).append(r)

    out_rows, visit_rows = [], []
    for bag, vis in bags.items():
        vis.sort(key=lambda r: int(r['visit']))
        ptr = float(vis[0]['pointer_ahead_m'])
        start, end = vis[0], vis[-1]
        assert start['mark'] == 'S' and end['mark'] == 'S', bag
        true_end = ((num(end['dx_cm']) or 0) / 100, (num(end['dy_cm']) or 0) / 100)
        fr, rr = num(end['tyre_front_mm']), num(end['tyre_rear_mm'])
        true_dyaw = math.atan2(((fr or 0) - (rr or 0)) / 1000, WHEELBASE) if fr is not None and rr is not None else None
        for cfg in CFGS:
            if not start.get(f'{cfg}_x'):
                continue
            x0, y0, yaw0 = (float(start[f'{cfg}_{a}']) for a in ('x', 'y', 'yaw'))
            p0 = pointer(x0, y0, yaw0, ptr)
            est, marks, kinds, names, rings = [], [], [], [], []
            missing = 0
            for v in vis:
                if not v.get(f'{cfg}_x'):
                    missing += v['mark'] != 'S'
                    continue
                x, y, yaw = (float(v[f'{cfg}_{a}']) for a in ('x', 'y', 'yaw'))
                est.append((pointer(x, y, yaw, ptr), yaw))
                marks.append((float(v['mark_x_m']), float(v['mark_y_m'])))
                kinds.append(v['mark'] != 'S')
                names.append((v['visit'], v['mark']))
                rings.append(num(v['ring_cm']))
            anch = [to_frame(p, p0, yaw0) for p, _ in est]
            fit = fit_rigid([p for p, _ in est], marks) if len(est) >= 3 else None
            e_a = [math.hypot(a[0] - m[0], a[1] - m[1]) * 100 for a, m in zip(anch, marks)]
            e_f = [math.hypot(*(lambda q: (q[0] - m[0], q[1] - m[1]))(fit(p))) * 100
                   for (p, _), m in zip(est, marks)] if fit else [None] * len(est)
            wa = [e for e, k in zip(e_a, kinds) if k]
            wf = [e for e, k in zip(e_f, kinds) if k and e is not None]
            n_far = sum(1 for r, k in zip(rings, kinds) if k and r is not None and r > FAR_CM)
            ret_cm = ret_deg = None
            if est and names[-1][1] == 'S' and len(est) > 1 and names[-1][0] == end['visit']:
                ae = anch[-1]
                ret_cm = math.hypot(ae[0] - true_end[0], ae[1] - true_end[1]) * 100
                if true_dyaw is not None:
                    ret_deg = abs(math.degrees(wrap((est[-1][1] - yaw0) - true_dyaw)))
            for (vn, mk), a, ea, ef, ring in zip(names, anch, e_a, e_f, rings):
                visit_rows.append([bag, cfg, vn, mk, f'{a[0]:.4f}', f'{a[1]:.4f}', f'{ea:.2f}',
                                   '' if ef is None else f'{ef:.2f}', '' if ring is None else ring])

            def f2(v):
                return '' if v is None else f'{v:.2f}'
            out_rows.append([bag, cfg, f2(rmse(wa)), f2(max(wa) if wa else None), f2(rmse(wf)),
                             f2(max(wf) if wf else None), f2(ret_cm), f2(ret_deg), len(wa), missing, n_far])

    hdr = ['bag', 'config', 'waypoint_rmse_cm', 'waypoint_max_cm', 'waypoint_fit_rmse_cm', 'waypoint_fit_max_cm',
           'return_err_cm', 'return_err_deg', 'n_waypoints', 'n_missing', 'n_far']
    with open(os.path.join(root, 'metrics.csv'), 'w', newline='') as f:
        w = csv.writer(f)
        w.writerow(hdr)
        w.writerows(out_rows)
    with open(os.path.join(root, 'metric_visits.csv'), 'w', newline='') as f:
        w = csv.writer(f)
        w.writerow(['bag', 'config', 'visit', 'mark', 'anch_x_m', 'anch_y_m', 'err_anchored_cm', 'err_fit_cm', 'ring_cm'])
        w.writerows(visit_rows)
    print(f'{len(out_rows)} rows -> {root}/metrics.csv; {len(visit_rows)} visits -> {root}/metric_visits.csv')


if __name__ == '__main__':
    main()
