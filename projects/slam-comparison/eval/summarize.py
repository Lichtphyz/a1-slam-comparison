#!/usr/bin/env python3
"""Build the per-bag summary from replay_one.sh outputs.

usage: summarize.py BAG_OUT_DIR        (e.g. /data/eval/C_TEST_20261130_2154)

Reads <BAG_OUT_DIR>/<config>/ for every config present and writes <BAG_OUT_DIR>/summary/:
  table.csv / table.md  one row per config plus "Odometry only": tracking, rates,
                        loop closures, CPU/RAM, path length, map size, and EMPTY columns
                        for the metrics computed separately (waypoint, map geometry,
                        return-to-start).
  stops.csv             every stop of the robot (>= 1 s still, from the bag's /odom) with each
                        config's pose estimate at the end of the stop: the input for the
                        waypoint and return-to-start metrics.
  traj.png              trajectories of all configs (map frame) with stops numbered
  maps.png              the saved maps side by side
Plumbing only: no ground truth and no error metric here (see eval/README.md).
"""
import csv
import math
import os
import re
import sys

import numpy as np

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt  # noqa: E402

ORDER = ['A', 'B1', 'C', 'D']
LABEL = {'A': 'A. slam_toolbox', 'B1': 'B. RTAB lidar', 'C': 'C. RTAB RGB-D',
         'D': 'D. RTAB fused', 'odom': 'Odometry only'}
STOP_SPEED = 0.01   # m/s: below this the robot counts as stopped
STOP_MIN_S = 1.0    # s: shortest stop reported
STOP_TAIL_S = 0.5   # s: pose = median over the last part of the stop


def load_csv(path):
    if not os.path.exists(path):
        return None
    with open(path) as f:
        rows = list(csv.reader(f))
    if len(rows) < 2:
        return np.zeros((0, len(rows[0]) if rows else 0))
    return np.array(rows[1:], dtype=float)


def path_len(xy):
    return float(np.sum(np.hypot(np.diff(xy[:, 0]), np.diff(xy[:, 1])))) if len(xy) > 1 else 0.0


def read_pgm(path):
    with open(path, 'rb') as f:
        data = f.read()
    parts, pos = [], 0
    while len(parts) < 4:  # magic, width, height, maxval (skip comments)
        while data[pos:pos + 1].isspace():
            pos += 1
        if data[pos:pos + 1] == b'#':
            pos = data.index(b'\n', pos) + 1
            continue
        end = pos
        while not data[end:end + 1].isspace():
            end += 1
        parts.append(data[pos:end])
        pos = end
    w, h = int(parts[1]), int(parts[2])
    return np.frombuffer(data[pos + 1:pos + 1 + w * h], dtype=np.uint8).reshape(h, w)


def map_info(d):
    y = os.path.join(d, 'map.yaml')
    if not os.path.exists(y):
        return None
    res = None
    with open(y) as f:
        for line in f:
            if line.startswith('resolution:'):
                res = float(line.split(':')[1])
    img = read_pgm(os.path.join(d, 'map.pgm'))
    return img, res


LAG_MAX_S = 1.0    # odometry processing delay above this = replay starved (disk/CPU), results invalid
COVER_MIN = 0.95   # trajectory must cover this fraction of the bag odometry's time span


def replay_check(d, tr, odom):
    """'ok' or the reason the replay looks starved: processing delay (RTAB-Map odometry logs
    'delay=') or a trajectory that does not cover the bag (slam_toolbox has no delay log)."""
    issues = []
    log = os.path.join(d, 'odom.log')
    if os.path.exists(log):
        with open(log, errors='replace') as f:
            delays = [float(v) for v in re.findall(r'delay=([\d.]+)s', f.read())][5:]  # skip start-up
        if delays and max(delays) > LAG_MAX_S:
            issues.append(f'max odom delay {max(delays):.1f} s')
    if len(tr) and len(odom):
        cover = (tr[-1, 0] - tr[0, 0]) / max(odom[-1, 0] - odom[0, 0], 1e-6)
        if cover < COVER_MIN:
            issues.append(f'poses cover {100 * cover:.0f}% of the bag')
        # gaps only count if the robot moved meanwhile (loggers write nothing while it stands still)
        worst = 0.0
        for a, b in zip(tr[:-1, 0], tr[1:, 0]):
            if b - a > 2.0:
                xa = np.interp(a, odom[:, 0], odom[:, 4]), np.interp(a, odom[:, 0], odom[:, 5])
                xb = np.interp(b, odom[:, 0], odom[:, 4]), np.interp(b, odom[:, 0], odom[:, 5])
                if math.hypot(xb[0] - xa[0], xb[1] - xa[1]) > 0.05:
                    worst = max(worst, b - a)
        if worst:
            issues.append(f'{worst:.0f} s pose gap while moving')
    return 'ok' if not issues else 'LAGGED: ' + '; '.join(issues)


def find_stops(t, x, y):
    """Intervals where the (bag) odometry speed stays below STOP_SPEED."""
    if len(t) < 3:
        return []
    dt = np.diff(t)
    dt[dt <= 0] = 1e-3
    v = np.hypot(np.diff(x), np.diff(y)) / dt
    # smooth over ~0.25 s so single noisy samples don't split a stop
    k = max(1, int(round(0.25 / np.median(dt))))
    v = np.convolve(v, np.ones(k) / k, mode='same')
    still = v < STOP_SPEED
    stops, i = [], 0
    while i < len(still):
        if still[i]:
            j = i
            while j < len(still) and still[j]:
                j += 1
            if t[j] - t[i] >= STOP_MIN_S:
                stops.append((t[i], t[j]))
            i = j
        else:
            i += 1
    return stops


def pose_at_stop(traj, cols, t0, t1):
    if traj is None or len(traj) == 0:
        return None
    m = (traj[:, 0] >= max(t0, t1 - STOP_TAIL_S)) & (traj[:, 0] <= t1)
    if not m.any():
        return None
    xs, ys, yaws = traj[m, cols[0]], traj[m, cols[1]], traj[m, cols[2]]
    yaw = math.atan2(np.median(np.sin(yaws)), np.median(np.cos(yaws)))
    return float(np.median(xs)), float(np.median(ys)), yaw


def main():
    bag_dir = sys.argv[1].rstrip('/')
    bag = os.path.basename(bag_dir)
    out = os.path.join(bag_dir, 'summary')
    os.makedirs(out, exist_ok=True)
    cfgs = [c for c in ORDER if os.path.exists(os.path.join(bag_dir, c, 'traj.csv'))]
    if not cfgs:
        sys.exit(f'no runs under {bag_dir}')

    runs = {}
    for c in cfgs:
        d = os.path.join(bag_dir, c)
        runs[c] = {
            'dir': d,
            'traj': load_csv(os.path.join(d, 'traj.csv')),
            'odom_info': load_csv(os.path.join(d, 'odom_info.csv')),
            'slam_info': load_csv(os.path.join(d, 'slam_info.csv')),
            'cpu': load_csv(os.path.join(d, 'cpu.csv')),
            'map': map_info(d),
        }
    # Odometry only = the bag's recorded /odom (odom -> base_footprint), the same in every
    # run; take it from the run with the longest trajectory.
    ref = max(cfgs, key=lambda c: len(runs[c]['traj']))
    odom = runs[ref]['traj']

    rows = []
    header = ['config', 'waypoint_err_cm', 'map_dim_err_pct', 'return_err_cm_deg',
              'tracking_lost', 'odom_rate_hz', 'slam_updates_hz', 'loop_closures',
              'cpu_mean_pct', 'cpu_max_pct', 'rss_max_mb', 'path_m', 'map_cells', 'pose_span_s',
              'replay_check']

    def fmt(v, f='{:.1f}'):
        return '' if v is None else f.format(v)

    rows.append(['Odometry only', '', '', '', '—', '', '', '—', '', '', '',
                 fmt(path_len(odom[:, 4:6]), '{:.2f}'), '—',
                 fmt(odom[-1, 0] - odom[0, 0] if len(odom) else None), '—'])
    for c in cfgs:
        r = runs[c]
        tr, oi, si, cpu = r['traj'], r['odom_info'], r['slam_info'], r['cpu']
        lost = rate = sl_rate = lc = None
        if oi is not None and len(oi):
            n, nl = len(oi), int(oi[:, 1].sum())
            lost = f'{nl}/{n} ({100.0 * nl / n:.1f}%)'
            span = oi[-1, 0] - oi[0, 0]
            rate = n / span if span > 0 else None
        if si is not None and len(si):
            span = si[-1, 0] - si[0, 0]
            sl_rate = len(si) / span if span > 0 else None
            lc = f'{int((si[:, 2] > 0).sum())} global + {int((si[:, 3] > 0).sum())} proximity'
        cm = cx = rss = None
        if cpu is not None and len(cpu):
            active = cpu[cpu[:, 1] > 0]
            if len(active):
                cm, cx, rss = active[:, 2].mean(), active[:, 2].max(), active[:, 3].max()
        mi = r['map']
        cells = f'{mi[0].shape[1]}x{mi[0].shape[0]} @ {mi[1]:g} m' if mi else ''
        rows.append([LABEL[c], '', '', '',
                     lost if lost is not None else ('—' if c == 'A' else ''),
                     fmt(rate), fmt(sl_rate, '{:.2f}'), lc if lc is not None else ('—' if c == 'A' else ''),
                     fmt(cm), fmt(cx), fmt(rss, '{:.0f}'),
                     fmt(path_len(tr[:, 1:3]) if len(tr) else None, '{:.2f}'), cells,
                     fmt(tr[-1, 0] - tr[0, 0] if len(tr) else None),
                     replay_check(r['dir'], tr, odom)])

    with open(os.path.join(out, 'table.csv'), 'w', newline='') as f:
        w = csv.writer(f)
        w.writerow(header)
        w.writerows(rows)
    with open(os.path.join(out, 'table.md'), 'w') as f:
        f.write(f'Bag `{bag}`. Desktop replay (not Jetson numbers). Empty metric columns are '
                'filled by the metric scripts.\n\n')
        bad = [r[0] for r in rows if str(r[-1]).startswith('LAGGED')]
        if bad:
            f.write(f'**WARNING: starved replay for {", ".join(bad)}: re-run this bag with nothing '
                    'else using the disk (see replay_check).**\n\n')
        f.write('| ' + ' | '.join(header) + ' |\n|' + '---|' * len(header) + '\n')
        for r in rows:
            f.write('| ' + ' | '.join(str(v) for v in r) + ' |\n')

    # Stops from the bag odometry, with each config's pose at the end of each stop.
    stops = find_stops(odom[:, 0], odom[:, 4], odom[:, 5]) if len(odom) else []
    with open(os.path.join(out, 'stops.csv'), 'w', newline='') as f:
        w = csv.writer(f)
        hdr = ['stop', 't_start', 't_end', 'dur_s', 'odom_x', 'odom_y', 'odom_yaw']
        for c in cfgs:
            hdr += [f'{c}_x', f'{c}_y', f'{c}_yaw']
        w.writerow(hdr)
        for k, (t0, t1) in enumerate(stops):
            row = [k, f'{t0:.2f}', f'{t1:.2f}', f'{t1 - t0:.1f}']
            p = pose_at_stop(odom, (4, 5, 6), t0, t1)
            row += ['', '', ''] if p is None else [f'{p[0]:.4f}', f'{p[1]:.4f}', f'{p[2]:.4f}']
            for c in cfgs:
                p = pose_at_stop(runs[c]['traj'], (1, 2, 3), t0, t1)
                row += ['', '', ''] if p is None else [f'{p[0]:.4f}', f'{p[1]:.4f}', f'{p[2]:.4f}']
            w.writerow(row)

    # Trajectory figure
    fig, ax = plt.subplots(figsize=(7, 7))
    ax.plot(odom[:, 4], odom[:, 5], color='0.6', lw=1.2, ls='--', label=LABEL['odom'])
    for c in cfgs:
        tr = runs[c]['traj']
        if len(tr):
            ax.plot(tr[:, 1], tr[:, 2], lw=1.4, label=LABEL[c])
    for k, (t0, t1) in enumerate(stops):
        p = pose_at_stop(odom, (4, 5, 6), t0, t1)
        if p:
            ax.annotate(str(k), p[:2], fontsize=7, color='0.3')
    ax.set_aspect('equal')
    ax.set_xlabel('x (m)')
    ax.set_ylabel('y (m)')
    ax.set_title(f'{bag}: trajectories (map frame; odometry = bag /odom)', fontsize=9)
    ax.grid(alpha=0.3)
    ax.legend(fontsize=8)
    fig.tight_layout()
    fig.savefig(os.path.join(out, 'traj.png'), dpi=150)
    plt.close(fig)

    # Map gallery
    have = [c for c in cfgs if runs[c]['map']]
    if have:
        fig, axs = plt.subplots(1, len(have), figsize=(4 * len(have), 4.4))
        axs = np.atleast_1d(axs)
        for ax, c in zip(axs, have):
            img, res = runs[c]['map']
            h, w = img.shape
            ax.imshow(img, cmap='gray', vmin=0, vmax=255, extent=[0, w * res, 0, h * res])
            ax.set_title(LABEL[c], fontsize=9)
            ax.set_xlabel('m')
        fig.suptitle(bag, fontsize=9)
        fig.tight_layout()
        fig.savefig(os.path.join(out, 'maps.png'), dpi=150)
        plt.close(fig)

    print(open(os.path.join(out, 'table.md')).read())
    print(f'{len(stops)} stops -> {out}/stops.csv')


if __name__ == '__main__':
    main()
