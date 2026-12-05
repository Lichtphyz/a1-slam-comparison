#!/usr/bin/env python3
"""Figure F10: the low-barrier runs, return to S (NAV_D_3 drove through the barrier behind S, NAV_D_5 went around).

    python nav_barrier_fig.py [OUT.png]     (eval venv; needs nav_dump.py extracts of NAV_D_3 and NAV_D_5)

Top: the user's photos of the barrier behind S before and after NAV_D_3 (data/photos/barriers_20261204).
Bottom: global costmap in the S frame on the W3 -> S leg, with the plan at that moment and the whole driven
leg: D_3 while the barrier is still marked (plan loops around), D_3 seconds later (barrier cells in the way
erased by the depth layer's clearing rays, plan straight through), D_5 (near-robot recovery clears; marks kept,
went around). Snapshot times are seconds into the leg, chosen from the plan length (see run_log / outline).
"""
import os
import sys

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.colors import BoundaryNorm, ListedColormap
from PIL import Image, ImageOps

sys.argv, ARGS = sys.argv[:1], sys.argv[1:]
import nav_trials as N   # noqa: E402  (shared parsing, frames and costmap helpers)

OUT = ARGS[0] if ARGS else os.path.join(N.NAV, 'nav_f10_barriers.png')
PHOTOS = os.path.expanduser('~/Projects/a1/data/photos/barriers_20261204')
PANELS = [('NAV_D_3_20261204', 11.2, 'D_3 (stock full clears), +11 s:\nbarrier marked, plan loops around'),
          ('NAV_D_3_20261204', 15.2, 'D_3, +15 s: cells in the gap erased,\nplan goes straight through'),
          ('NAV_D_5_20261204', 15.6, 'D_5 (clears keep 1.5 m around robot), +16 s:\nmarks kept, goes around (65.6 s leg)')]
CMAP = ListedColormap(['white', '0.88', '0.65', 'gold', 'black'])
NORM = BoundaryNorm([-1, 0.5, 50, 98.5, 99.5, 101], 5)


def main():
    sg = N.parse_send_goals(os.path.join(N.GT, 'nav_send_goals_20261204.txt'))
    fig = plt.figure(figsize=(14, 10.5), layout='compressed')
    sub = fig.subfigures(2, 1, height_ratios=[1, 1.25])
    pa = sub[0].subplots(1, 2)
    for ax, (f, title) in zip(pa, [('20261204_220908.jpg', 'Before NAV_D_3: barrier around the back of S (robot parked on S)'),
                                   ('20261204_221935.jpg', 'After NAV_D_3: barrier behind S knocked over')]):
        im = ImageOps.exif_transpose(Image.open(os.path.join(PHOTOS, f)))
        im.thumbnail((1200, 1200))
        ax.imshow(im)
        ax.set_title(title, fontsize=10)
        ax.axis('off')
    axs = sub[1].subplots(1, 3)
    for ax, (bag, ts, title) in zip(axs, PANELS):
        z = np.load(f'{N.NAV}/{bag}.npz', allow_pickle=True)
        info = sg[bag]
        g = [x for x in info['goals'] if x['mark'] == 'S'][0]
        t = g['t0'] + ts
        gi = int(np.argmin(np.abs(z['gcm_t'] - t)))
        X, Y, C = N.costmap_s(z, gi, info)
        ax.pcolormesh(Y, X, C, cmap=CMAP, norm=NORM, shading='flat', rasterized=True)
        pi = int(np.argmin(np.abs(z['plan_t'] - t)))
        n0 = int(z['plan_n'][:pi].sum())
        plan = N.to_s(z['plan_xy'][n0:n0 + int(z['plan_n'][pi])], info['start'], info['pointer'])
        ax.plot(plan[:, 1], plan[:, 0], '--', color='tab:blue', lw=1.8, label='plan at this moment')
        k = (z['pose_t'] >= g['t0']) & (z['pose_t'] <= g['t1'])
        p = N.to_s(z['pose'][k, :2], info['start'], info['pointer'])
        ax.plot(p[:, 1], p[:, 0], color='tab:red', lw=1.2, label='driven, whole W3 → S leg')
        ip = min(np.searchsorted(z['pose_t'], t), len(z['pose_t']) - 1)
        r = N.to_s(z['pose'][ip:ip + 1, :2], info['start'], info['pointer'])[0]
        ax.plot(r[1], r[0], 'o', color='tab:red', ms=7)
        for mark, (mx, my) in {'S': (0, 0), 'W3': (-1.444, 0.361)}.items():
            ax.plot(my, mx, 'k+', ms=11, mew=1.5)
            ax.annotate(mark, (my, mx), xytext=(5, 4), textcoords='offset points', fontsize=9)
        ax.set_xlim(1.4, -1.0); ax.set_ylim(-1.8, 1.3); ax.set_aspect('equal'); ax.grid(alpha=0.3)
        ax.set_title(title, fontsize=9.5); ax.set_xlabel('y, left (m)')
    axs[0].set_ylabel('x, along S heading (m)')
    axs[0].legend(loc='lower left', fontsize=8)
    sub[1].colorbar(plt.cm.ScalarMappable(cmap=CMAP, norm=NORM), ax=axs, ticks=[0, 25, 74, 99, 100.25],
                    format=matplotlib.ticker.FixedFormatter(['free', 'low', 'high', 'touch', 'obstacle']),
                    shrink=0.5, orientation='horizontal', pad=0.02,
                    label='global costmap cost ("touch": robot centre here touches an obstacle)')
    fig.suptitle('Low barriers (all over 7 cm, under the 17 cm lidar plane), return to S. Red dot = robot at the snapshot',
                 fontsize=11)
    fig.savefig(OUT, dpi=120)
    print(OUT)


if __name__ == '__main__':
    main()
