#!/usr/bin/env python3
"""Measure the same wall-to-wall features on every config's map, the same way (plumbing only).

Features are defined once, in S's frame (x = S heading, y = left, metres; origin = S pointer
cross), in ground_truth/feature_regions.csv: two rows per feature (wall a, wall b), each a box
that contains that wall's occupied cells on the maps. For every bag and config:
  1. The map (map.pgm/.yaml, occupied = black cells) is moved into S's frame using that config's
     own pose at the start stop (metric_input.csv, visit 1) and the pointer offset.
  2. In each box the occupied cells get a straight-line fit (principal axis).
  3. The feature distance is taken along the laser line the ground truth was measured on
     (features.csv line_axis/line_value_m: 'x', v = a line along y at x = v; 'y', v = a line along
     x at y = v): the distance between the points where that line crosses the two fitted walls, so the
     map is measured where the room was. Features without a line fall back to the separation of the
     two wall lines along their mean normal (between the centroids). The angle between the two lines
     is reported as a check on the map's local distortion. A fit whose crossing with the laser line falls
     outside its box (+/-10 cm) is not that wall (fragmented maps, mostly C), and one more than 10 cm past
     the wall's occupied cells would be an extrapolation; both count as no fit.
Output: <eval>/<bag>/summary/map_features.csv (map - measured = error_m) (+ map_features.png, the maps in S's frame with
the boxes and fitted lines, to check that each box holds the wall it should), and
<eval>/map_features_all.csv. The measured (tape/laser) distances come from ground_truth/
features.csv and are copied alongside; the error is the metric step's.

usage: map_measure.py [EVAL_ROOT] [BAG...]   (defaults like metric_input.py)
"""
import csv
import math
import os
import sys

import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

HERE = os.path.dirname(os.path.abspath(__file__))
GT = os.path.join(HERE, '..', 'ground_truth')
sys.path.insert(0, HERE)
from summarize import read_pgm  # noqa: E402

OCC = 50        # pgm value below this = occupied (trinary maps: 0 occupied, 205 unknown, 254 free)
MIN_CELLS = 5   # fewer occupied cells in a box than this: no fit


def read_csv(path):
    with open(path, newline='') as f:
        return list(csv.DictReader(f))


def load_map(d):
    y = os.path.join(d, 'map.yaml')
    if not os.path.exists(y):
        return None
    meta = {}
    with open(y) as f:
        for line in f:
            if ':' in line:
                k, v = line.split(':', 1)
                meta[k.strip()] = v.strip()
    res = float(meta['resolution'])
    ox, oy, oyaw = [float(v) for v in meta['origin'].strip('[]').split(',')]
    img = read_pgm(os.path.join(d, meta.get('image', 'map.pgm')))
    h, w = img.shape
    rows, cols = np.nonzero(img < OCC)
    # cell centres in the map frame (pgm row 0 = top = largest y); origin yaw is 0 for these maps
    mx = ox + (cols + 0.5) * res
    my = oy + (h - rows - 0.5) * res
    if oyaw:
        c, s = math.cos(oyaw), math.sin(oyaw)
        mx, my = ox + c * (mx - ox) - s * (my - oy), oy + s * (mx - ox) + c * (my - oy)
    return np.column_stack([mx, my]), res


def to_s_frame(pts, base, ptr):
    """Map-frame points -> S frame, given the config's base_footprint pose at the start on S."""
    bx, by, byaw = base
    c, s = math.cos(byaw), math.sin(byaw)
    dx, dy = pts[:, 0] - bx, pts[:, 1] - by
    return np.column_stack([c * dx + s * dy - ptr, -s * dx + c * dy])


def fit_line(p):
    c = p.mean(axis=0)
    u, sv, vt = np.linalg.svd(p - c)
    d = vt[0]                      # direction
    return c, d, np.array([-d[1], d[0]])


def feature_dist(a, b, line=None):
    """Map distance between fitted walls a and b (each (centre, direction, normal)), along the laser line
    (axis, value) if given, else along the walls' mean normal. Returns (dist, end point on a, end point on b)."""
    if line:
        k = 1 if line[0] == 'y' else 0
        pa = a[0] + a[1] * (line[1] - a[0][k]) / a[1][k]
        pb = b[0] + b[1] * (line[1] - b[0][k]) / b[1][k]
        return float(np.linalg.norm(pb - pa)), pa, pb
    na, nb = a[2], b[2]
    if na @ nb < 0:
        nb = -nb
    n = (na + nb) / np.linalg.norm(na + nb)
    d = float(n @ (b[0] - a[0]))
    return abs(d), a[0], a[0] + n * d


def in_box(p, r, margin=0.10):
    """Is point p (x, y) inside the region row's box, give or take margin metres?"""
    x0, x1 = sorted((float(r['x0']), float(r['x1'])))
    y0, y1 = sorted((float(r['y0']), float(r['y1'])))
    return x0 - margin <= p[0] <= x1 + margin and y0 - margin <= p[1] <= y1 + margin


def on_cells(p, fit, cells, margin=0.10):
    """Does point p on a fitted wall lie within its occupied cells' extent along the wall, give or take margin?
    (no extrapolating a wall the map only holds part of to the laser line)"""
    c, d, _ = fit
    t = (cells - c) @ d
    return t.min() - margin <= (p - c) @ d <= t.max() + margin


def feature_line(row):
    """The laser line of a features.csv row, or None."""
    if row and row.get('line_axis') and row.get('line_value_m'):
        return row['line_axis'], float(row['line_value_m'])
    return None


def main():
    root = sys.argv[1] if len(sys.argv) > 1 else (
        '/data/eval' if os.path.isdir('/data/eval') else os.path.expanduser('~/Projects/a1/data/eval'))
    regions = {}
    for r in read_csv(os.path.join(GT, 'feature_regions.csv')):
        regions.setdefault(r['feature'], {})[r['wall']] = r
    measured = {r['feature']: r for r in read_csv(os.path.join(GT, 'features.csv'))}
    setup = {r['key']: r['value'] for r in read_csv(os.path.join(GT, 'setup.csv'))}
    ptr = float(setup['pointer_ahead_of_base_footprint_m'])
    bags = sys.argv[2:] or sorted(d for d in os.listdir(root)
                                  if os.path.exists(os.path.join(root, d, 'summary', 'metric_input.csv')))
    hdr = ['bag', 'config', 'feature', 'description', 'map_dist_m', 'angle_deg', 'cells_a', 'cells_b',
           'measured_m', 'error_m']
    all_rows = []
    for bag in bags:
        mi = read_csv(os.path.join(root, bag, 'summary', 'metric_input.csv'))
        start = mi[0]
        cfgs = [k[:-2] for k in start if k.endswith('_x') and k not in ('odom_x', 'mark_x')]
        rows, panels = [], []
        for cfg in cfgs:
            if not start.get(f'{cfg}_x'):
                continue
            m = load_map(os.path.join(root, bag, cfg))
            if m is None:
                continue
            pts = to_s_frame(m[0], [float(start[f'{cfg}_{a}']) for a in ('x', 'y', 'yaw')], ptr)
            fits = {}
            for feat, walls in regions.items():
                got = {}
                for wall, r in walls.items():
                    x0, x1 = sorted((float(r['x0']), float(r['x1'])))
                    y0, y1 = sorted((float(r['y0']), float(r['y1'])))
                    sel = pts[(pts[:, 0] >= x0) & (pts[:, 0] <= x1) & (pts[:, 1] >= y0) & (pts[:, 1] <= y1)]
                    got[wall] = sel
                    if len(sel) >= MIN_CELLS:
                        fits[(feat, wall)] = fit_line(sel)
                a, b = (fits.get((feat, w)) for w in ('a', 'b'))
                dist = ang = ''
                gt = measured.get(feat, {})
                err = ''
                if a and b:
                    d, pa, pb = feature_dist(a, b, feature_line(gt))
                    if not (in_box(pa, walls['a']) and in_box(pb, walls['b'])
                            and on_cells(pa, a, got['a']) and on_cells(pb, b, got['b'])):
                        a = b = None      # crossing outside the box (not that wall) or beyond the mapped cells
                if a and b:
                    dist = f'{d:.3f}'
                    ang = f'{math.degrees(math.acos(min(1.0, abs(a[1] @ b[1])))):.1f}'
                    if gt.get('distance_m'):
                        err = f'{d - float(gt["distance_m"]):+.3f}'
                rows.append([bag, cfg, feat, gt.get('description', ''), dist, ang,
                             len(got['a']), len(got['b']), gt.get('distance_m', ''), err])
            panels.append((cfg, pts, fits))
        out = os.path.join(root, bag, 'summary', 'map_features.csv')
        with open(out, 'w', newline='') as f:
            w = csv.writer(f)
            w.writerow(hdr)
            w.writerows(rows)
        all_rows += rows
        # check figure
        fig, axs = plt.subplots(1, len(panels), figsize=(4.2 * len(panels), 5), squeeze=False)
        for ax, (cfg, pts, fits) in zip(axs[0], panels):
            ax.scatter(pts[:, 1], pts[:, 0], s=0.6, c='k')   # y left plotted to the left: x up
            for feat, walls in regions.items():
                for wall, r in walls.items():
                    x0, x1 = sorted((float(r['x0']), float(r['x1'])))
                    y0, y1 = sorted((float(r['y0']), float(r['y1'])))
                    ax.add_patch(plt.Rectangle((y0, x0), y1 - y0, x1 - x0, fill=False,
                                               ec='tab:orange', lw=0.8))
                    if (feat, wall) in fits:
                        c, d, _ = fits[(feat, wall)]
                        e = np.array([c - 0.6 * d, c + 0.6 * d])
                        ax.plot(e[:, 1], e[:, 0], color='tab:red', lw=1.2)
                    ax.text(y1, x1, f'{feat}{wall}', fontsize=6, color='tab:orange', ha='right', va='bottom')
            ax.plot(0, 0, 'b+', ms=10)
            ax.set_aspect('equal')
            ax.invert_xaxis()                                  # left (+y) on the left
            ax.set_title(cfg, fontsize=9)
            ax.set_xlabel('y left (m)')
            ax.set_ylabel('x forward (m)')
        fig.suptitle(f'{bag}: maps in S frame, feature boxes (orange) and wall fits (red)', fontsize=9)
        fig.tight_layout()
        fig.savefig(os.path.join(root, bag, 'summary', 'map_features.png'), dpi=130)
        plt.close(fig)
        print(f'{bag}: {len(rows)} feature rows -> {out}')
    if all_rows:
        out = os.path.join(root, 'map_features_all.csv')
        with open(out, 'w', newline='') as f:
            w = csv.writer(f)
            w.writerow(hdr)
            w.writerows(all_rows)
        print(f'all: {len(all_rows)} rows -> {out}')


if __name__ == '__main__':
    main()
