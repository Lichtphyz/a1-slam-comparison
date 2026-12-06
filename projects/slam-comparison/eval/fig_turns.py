#!/usr/bin/env python3
"""Figure F7 draft: turn rate vs C's visual-odometry quality over one bag (plumbing only).

Top: yaw rate (deg/s) from D's live map pose (lidar-corrected; independent of the robot's gyro, which
drifted in slow turns on FT_L, see run_log 2026-12-05; the bag odometry heading only if the bag has no D),
with the spans
where C's visual odometry is weak (< WEAK inliers) or lost shaded. Bottom: C's inliers per frame.
Also writes turns.csv: per C frame, time, yaw rate, inliers, lost (for the analysis).
Waypoint stops (>= 8 s) are marked, so the spans can be tied to route segments.

usage: fig_turns.py EVAL_BAG_DIR   e.g. ~/Projects/a1/data/eval/RA_1_20261204_1027
"""
import csv
import math
import os
import sys

import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

WEAK = 15        # inliers below this = weak motion estimate
SMOOTH_S = 0.3   # yaw-rate smoothing window


def load(path):
    with open(path, newline='') as f:
        return list(csv.DictReader(f))


def main():
    d = sys.argv[1]
    src_d = os.path.exists(os.path.join(d, 'D', 'traj.csv'))
    tr = load(os.path.join(d, 'D' if src_d else 'C', 'traj.csv'))
    oi = load(os.path.join(d, 'C', 'odom_info.csv'))
    t = np.array([float(r['t']) for r in tr])
    yaw = np.unwrap(np.array([float(r['map_yaw' if src_d else 'odom_yaw']) for r in tr]))
    # yaw rate on a regular 20 Hz grid, smoothed
    g = np.arange(t[0], t[-1], 0.05)
    yg = np.interp(g, t, yaw)
    k = max(1, int(SMOOTH_S / 0.05))
    ys = np.convolve(np.pad(yg, (k, k), mode='edge'), np.ones(k) / k, mode='same')[k:-k]
    rate = np.degrees(np.gradient(ys, 0.05))
    ft = np.array([float(r['t']) for r in oi])
    inl = np.array([int(r['inliers']) for r in oi])
    lost = np.array([int(r['lost']) for r in oi])
    fr = np.interp(ft, g, rate)
    t0 = ft[0]
    with open(os.path.join(d, 'summary', 'turns.csv'), 'w', newline='') as f:
        w = csv.writer(f)
        w.writerow(['t', 't_rel_s', 'yaw_rate_dps', 'inliers', 'lost'])
        for a, b, c, e in zip(ft, fr, inl, lost):
            w.writerow([f'{a:.3f}', f'{a - t0:.2f}', f'{b:.1f}', c, e])

    weak = (inl < WEAK) | (lost > 0)
    fig, (a1, a2) = plt.subplots(2, 1, figsize=(10, 5.5), sharex=True, gridspec_kw={'height_ratios': [3, 2]})
    a1.plot(g - t0, rate, color='tab:blue', lw=1)
    a1.axhline(0, color='0.7', lw=0.6)
    for ax in (a1, a2):
        # shade weak/lost frames (merge neighbours closer than 0.2 s)
        on = None
        for i in range(len(ft)):
            if weak[i] and on is None:
                on = ft[i]
            if on is not None and (not weak[i] or i == len(ft) - 1):
                ax.axvspan(on - t0, ft[i] - t0, color='tab:red', alpha=0.25, lw=0)
                on = None
    sp = os.path.join(d, 'summary', 'stops.csv')
    if os.path.exists(sp):
        for r in load(sp):
            if float(r['dur_s']) >= 8:
                for ax in (a1, a2):
                    ax.axvspan(float(r['t_start']) - t0, float(r['t_end']) - t0, color='0.85', alpha=0.6, lw=0)
    a1.set_ylabel('yaw rate (deg/s)')
    a1.set_title(f'{os.path.basename(os.path.normpath(d))}: turn rate vs C visual odometry '
                 f'(red = < {WEAK} inliers or lost; grey = waypoint stops)', fontsize=9)
    a2.plot(ft - t0, inl, color='tab:green', lw=0.8)
    a2.axhline(WEAK, color='tab:red', lw=0.6, ls='--')
    a2.set_ylabel('C inliers')
    a2.set_xlabel('time in bag (s)')
    fig.tight_layout()
    out = os.path.join(d, 'summary', 'turns.png')
    fig.savefig(out, dpi=140)
    moving = np.abs(fr) > 0  # all frames
    print(f'{out}: {weak.sum()} weak/lost of {len(ft)} frames; median |yaw rate| '
          f'weak {np.median(np.abs(fr[weak])) if weak.any() else float("nan"):.1f} deg/s vs '
          f'ok {np.median(np.abs(fr[~weak])):.1f} deg/s')


if __name__ == '__main__':
    main()
