#!/usr/bin/env python3
"""Measurement plan for the map-geometry features (G1-G6): where to take each laser reading, drawn on one map.

    python feature_plan.py [BAG] [CONFIG] [OUT.png]     (eval venv; default RB_1_20261204_1100, D)

Same walls and fits as map_measure.py (ground_truth/feature_regions.csv): each feature's two wall fits are
drawn in red, and the laser line (features.csv line_axis/line_value_m) between the two fits as a blue
double arrow, labelled with the map's distance. Course marks for orientation.
"""
import csv
import math
import os
import sys

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from map_measure import GT, feature_dist, feature_line, fit_line, load_map, read_csv, to_s_frame  # noqa: E402

DATA = os.path.expanduser('~/Projects/a1/data/eval')
BAG = sys.argv[1] if len(sys.argv) > 1 else 'RB_1_20261204_1100'
CFG = sys.argv[2] if len(sys.argv) > 2 else 'D'
OUT = sys.argv[3] if len(sys.argv) > 3 else os.path.join(DATA, 'feature_plan.png')
WHERE = {'G1': 'laundry room length\n(wall behind W3 to the far wall,\n1.5 tiles left of S)',
         'G2': 'room width at the cabinet\n(cabinet to the wall right of\nthe door, 2 tiles ahead of S)',
         'G3': 'room width at its widest\n(wall to wall, 3 tiles ahead of S)',
         'G4': 'room width at W3\n(wall to wall, 4 tiles behind S)',
         'G5': 'loop obstacle width\n(the object itself, mid-length)',
         'G6': 'hallway width at the doorway\n(wall to wall, 1.5 tiles left of H1)'}
# label box position (y, x in the S frame) and where along the blue arrow its leader line points (0 = wall a)
LABEL = {'G2': ((-1.05, 0.05), 0.75), 'G3': ((-1.05, -0.65), 0.85), 'G5': ((-1.05, -1.35), 0.5),
         'G4': ((-1.05, -2.0), 0.85), 'G1': ((-1.05, -2.6), 0.08), 'G6': ((-1.05, 2.55), 0.5)}


def main():
    regions = {}
    for r in read_csv(os.path.join(GT, 'feature_regions.csv')):
        regions.setdefault(r['feature'], {})[r['wall']] = r
    setup = {r['key']: r['value'] for r in read_csv(os.path.join(GT, 'setup.csv'))}
    ptr = float(setup['pointer_ahead_of_base_footprint_m'])
    start = read_csv(os.path.join(DATA, BAG, 'summary', 'metric_input.csv'))[0]
    pts, res = load_map(os.path.join(DATA, BAG, CFG))
    p = to_s_frame(pts, [float(start[f'{CFG}_{a}']) for a in ('x', 'y', 'yaw')], ptr)
    marks = read_csv(os.path.join(GT, 'marks.csv'))
    line = {r['feature']: feature_line(r) for r in read_csv(os.path.join(GT, 'features.csv'))}
    gt = {r['feature']: r['distance_m'] for r in read_csv(os.path.join(GT, 'features.csv'))}

    fig, ax = plt.subplots(figsize=(11, 9.5), layout='compressed')
    ax.scatter(p[:, 1], p[:, 0], s=9, marker='s', c='0.35', lw=0)
    for m in marks:
        x, y = float(m['x_m']), float(m['y_m'])
        ax.plot(y, x, '+', color='tab:green', ms=12, mew=2)
        ax.annotate(m['mark'], (y, x), xytext=(5, 5), textcoords='offset points', color='tab:green', fontsize=10,
                    weight='bold')
    ax.annotate('', (-0.0, 0.45), (0.0, 0.05), arrowprops=dict(arrowstyle='->', color='tab:green', lw=1.5))
    for feat, walls in regions.items():
        fits = {}
        for wall, r in walls.items():
            x0, x1 = sorted((float(r['x0']), float(r['x1'])))
            y0, y1 = sorted((float(r['y0']), float(r['y1'])))
            sel = p[(p[:, 0] >= x0) & (p[:, 0] <= x1) & (p[:, 1] >= y0) & (p[:, 1] <= y1)]
            ax.add_patch(plt.Rectangle((y0, x0), y1 - y0, x1 - x0, fc='none', ec='tab:orange', lw=0.8, ls='--'))
            if len(sel) >= 5:
                c, d, n = fit_line(sel)
                t = (sel - c) @ d
                seg = np.array([c + d * t.min(), c + d * t.max()])
                ax.plot(seg[:, 1], seg[:, 0], color='tab:red', lw=2.5)
                fits[wall] = (c, d, n)
        ax_i, v = line[feat]
        (ly, lx), frac = LABEL[feat]
        if len(fits) < 2:   # no wall to fit in this map: draw the planned line between the boxes' centres, dashed
            k = 0 if ax_i == 'y' else 1
            ends = [(float(w['x0']) + float(w['x1'])) / 2 if k == 0 else (float(w['y0']) + float(w['y1'])) / 2
                    for w in (walls['a'], walls['b'])]
            a_pt, b_pt = [np.array((e, v) if k == 0 else (v, e)) for e in ends]
            ax.annotate('', (b_pt[1], b_pt[0]), (a_pt[1], a_pt[0]),
                        arrowprops=dict(arrowstyle='<->', color='tab:blue', lw=1.5, ls='--'))
            anc = a_pt + (b_pt - a_pt) * frac
            ax.annotate(f'{feat}: {WHERE[feat]}\nmap: no fit ({", ".join(sorted(set("ab") - set(fits)))} '
                        f'has too few cells)', (anc[1], anc[0]), xytext=(ly, lx), textcoords='data', fontsize=8.5,
                        color='tab:blue', va='center', ha='left', bbox=dict(fc='white', ec='tab:blue', alpha=0.9, lw=0.6),
                        arrowprops=dict(arrowstyle='-', color='tab:blue', lw=0.7, ls=':'))
            print(f'{CFG} {feat} no fit')
            continue
        dist, a_pt, b_pt = feature_dist(fits['a'], fits['b'], line[feat])
        ang = math.degrees(math.acos(min(1.0, abs(fits['a'][1] @ fits['b'][1]))))
        print(f'{CFG} {feat} {dist:.3f} m, walls {ang:.0f} deg apart')
        ax.annotate('', (b_pt[1], b_pt[0]), (a_pt[1], a_pt[0]),
                    arrowprops=dict(arrowstyle='<->', color='tab:blue', lw=2))
        anc = a_pt + (b_pt - a_pt) * frac
        ax.annotate(f'{feat}: {WHERE[feat]}\nmap: {dist:.2f} m (walls {ang:.0f}° apart)'
                    + (f'; laser: {float(gt[feat]):.2f} m' if gt.get(feat) else ''), (anc[1], anc[0]),
                    xytext=(ly, lx), textcoords='data', fontsize=8.5, color='tab:blue', va='center', ha='left',
                    bbox=dict(fc='white', ec='tab:blue', alpha=0.9, lw=0.6),
                    arrowprops=dict(arrowstyle='-', color='tab:blue', lw=0.7, ls=':'))
    ax.invert_xaxis()
    ax.set_aspect('equal')
    ax.grid(alpha=0.3)
    ax.set_xlabel('y, left of S (m)')
    ax.set_ylabel('x, along S heading (m)')
    ax.set_title(f'Map-geometry measurement plan on {CFG}\'s map of {BAG} (S frame). Red = fitted walls, '
                 'orange = wall search boxes,\nblue = the distance to measure (laser, wall face to wall face, '
                 'at ~17 cm, the lidar height); green = course marks, arrow = S heading', fontsize=10)
    fig.savefig(OUT, dpi=120)
    print(OUT)


if __name__ == '__main__':
    main()
