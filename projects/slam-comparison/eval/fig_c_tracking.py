#!/usr/bin/env python3
"""Paper figure F7: how often C's visual odometry is weak or lost, by turn rate (print size, one column).
Left: 1 deg/s bins up to 20 deg/s, where most frames are; right: the notebook's wider bins over all rates.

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


FINE_MAX, FINE_MIN_N = 20, 20      # left panel: 1 deg/s bins up to 20 deg/s, bins with >= 20 frames
ROLL = 5                           # running mean over this many 1 deg/s bins, weighted by frames


def pearson(x, y):
    return float(np.corrcoef(x, y)[0, 1])


def spearman(x, y):
    return pearson(pd.Series(x).rank().values, pd.Series(y).rank().values)


def main():
    allf = pd.concat([pd.read_csv(os.path.join(DATA, t, 'summary', 'turns.csv')) for t in TAKES], ignore_index=True)
    allf['r'] = allf.yaw_rate_dps.abs()
    allf['weak'] = (allf.inliers < WEAK) | (allf.lost > 0)
    allf['L'] = allf.lost > 0
    agg = dict(n=('weak', 'size'), weak=('weak', 'mean'), lost=('L', 'mean'))
    g = allf.groupby(pd.cut(allf.r, BINS, right=False), observed=True).agg(**agg)
    g = g[g.n >= MIN_N]
    f = allf.groupby(pd.cut(allf.r, np.arange(0, FINE_MAX + 1), right=False), observed=True).agg(**agg)
    f = f[f.n >= FINE_MIN_N]
    print(g); print(f)
    plt.rcParams.update({'font.size': 7})
    fig, (a0, a1) = plt.subplots(1, 2, figsize=(3.5, 1.65), layout='compressed', sharey=True,
                                 gridspec_kw={'width_ratios': [1, 1.45]})
    mid = [b.left + 0.5 for b in f.index]
    a0.fill_between(mid, 0, 100 * f.weak, color='tab:red', alpha=0.3, lw=0, step='mid')
    a0.fill_between(mid, 0, 100 * f.lost, color='tab:red', lw=0, step='mid')
    # frame-weighted running mean over ROLL bins
    for col, c, lab in (('weak', 'tab:red', 'weak or lost'), ('lost', '0.15', 'lost')):
        num = pd.Series((f[col] * f.n).values).rolling(ROLL, center=True, min_periods=3).sum()
        den = pd.Series(f.n.values).rolling(ROLL, center=True, min_periods=3).sum()
        a0.plot(mid, 100 * num / den, color=c, lw=1.0, label=f'{lab}, {ROLL}-bin mean')
    # straight-line fit and correlations over the plotted bins (each bin counts once)
    xm, yw = np.array(mid), 100 * f.weak.values
    k, c0 = np.polyfit(xm, yw, 1)
    a0.plot([0, FINE_MAX], [c0, c0 + k * FINE_MAX], '--', color='tab:red', lw=0.8, label='weak or lost, linear fit')
    a0.text(0.97, 0.62, f'Pearson r = {pearson(xm, yw):.2f}\nSpearman ρ = {spearman(xm, yw):.2f}',
            transform=a0.transAxes, ha='right', va='top', fontsize=5.5)
    a0.legend(loc='upper left', fontsize=5, frameon=False, handlelength=1.6)
    a0.set_xlim(0, FINE_MAX); a0.set_xticks([0, 5, 10, 15, 20])
    a0.set_title('1 °/s bins, to 20 °/s', fontsize=6.5, pad=2)
    a0.set_ylabel('C frames (%)', labelpad=1)
    x = np.arange(len(g))
    a1.bar(x, 100 * g.weak, color='tab:red', alpha=0.3, width=0.75, label='weak (< 15 inliers) or lost')
    a1.bar(x, 100 * g.lost, color='tab:red', width=0.75, label='lost')
    for i, (n, w) in enumerate(zip(g.n, g.weak)):
        a1.text(i, 100 * w + 1.5, f'{n}', ha='center', va='bottom', fontsize=5, color='0.3')
    a1.set_xticks(x, [f'{b.left}–{b.right}' for b in g.index], fontsize=5.5)
    a1.set_title('wider bins, all rates (frames above)', fontsize=6.5, pad=2)
    a1.legend(loc='upper left', fontsize=5.5, frameon=False)
    xc = np.array([(b.left + b.right) / 2 for b in g.index]); yc = 100 * g.weak.values
    a1.text(0.03, 0.71, f'Pearson r = {pearson(xc, yc):.2f}\nSpearman ρ = {spearman(xc, yc):.2f}',
            transform=a1.transAxes, ha='left', va='top', fontsize=5.5)
    for ax in (a0, a1):
        ax.set_ylim(0, 70); ax.grid(axis='y', alpha=0.3, lw=0.4); ax.tick_params(length=2, pad=1)
    fig.supxlabel("turn rate |yaw rate| (°/s, from D's pose)", fontsize=7)
    out = os.path.join(DATA, 'figs', 'f7_c_tracking.png')
    fig.savefig(out, dpi=400)
    print(out)


if __name__ == '__main__':
    main()
