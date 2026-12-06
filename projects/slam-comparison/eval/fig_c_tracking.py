#!/usr/bin/env python3
"""Paper figure F7: how often C's visual odometry is weak or lost, by turn rate (print size, one column).

    python fig_c_tracking.py      (eval venv) -> ~/Projects/a1/data/eval/figs/f7_c_tracking.png

Inputs: summary/turns.csv of the four fast-turn drives (written by fig_turns.py: one row per C frame, the yaw
rate from D's live map pose, C's inliers and lost flag). Pooled over the drives and binned by |yaw rate| exactly
as fast_turn_analysis.ipynb (cell 5): weak = fewer than 15 inliers, bins with fewer than 50 frames dropped.
"""
import os

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

DATA = os.path.expanduser('~/Projects/a1/data/eval')
TAKES = ['FT_L_20261204_1447', 'FT_P_20261204_1453', 'FT_H1_20261204_1459', 'FT_H2_20261204_1504']
BINS = [0, 10, 20, 30, 45, 60, 90, 135, 200]
WEAK, MIN_N = 15, 50


def main():
    allf = pd.concat([pd.read_csv(os.path.join(DATA, t, 'summary', 'turns.csv')) for t in TAKES], ignore_index=True)
    allf['bin'] = pd.cut(allf.yaw_rate_dps.abs(), BINS, right=False)
    allf['weak'] = (allf.inliers < WEAK) | (allf.lost > 0)
    g = allf.groupby('bin', observed=True).agg(n=('weak', 'size'), weak=('weak', 'mean'),
                                               lost=('lost', lambda v: (v > 0).mean()))
    g = g[g.n >= MIN_N]
    print(g)
    plt.rcParams.update({'font.size': 7})
    fig, ax = plt.subplots(figsize=(3.5, 1.55), layout='compressed')
    x = np.arange(len(g))
    ax.bar(x, 100 * g.weak, color='tab:red', alpha=0.45, width=0.75, label='weak (< 15 inliers) or lost')
    ax.bar(x, 100 * g.lost, color='tab:red', width=0.75, label='lost')
    for i, (n, w) in enumerate(zip(g.n, g.weak)):
        ax.text(i, 100 * w + 1.5, f'{n}', ha='center', va='bottom', fontsize=5.5, color='0.3')
    ax.set_xticks(x, [f'{b.left}–{b.right}' for b in g.index], fontsize=6)
    ax.set_xlabel('turn rate |yaw rate| (°/s, from D\'s pose)', labelpad=1)
    ax.set_ylabel('C frames (%)', labelpad=1)
    ax.set_ylim(0, 70); ax.grid(axis='y', alpha=0.3, lw=0.4)
    ax.tick_params(length=2, pad=1)
    ax.legend(loc='upper left', fontsize=6, frameon=False)
    out = os.path.join(DATA, 'figs', 'f7_c_tracking.png')
    fig.savefig(out, dpi=400)
    print(out)


if __name__ == '__main__':
    main()
