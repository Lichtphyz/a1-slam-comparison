#!/usr/bin/env python3
"""Nav trials B1 vs D (2026-12-04): table T4 and figure F8, from the bag extracts and the hand sheet.

    python nav_trials.py [OUT_DIR]      (eval venv; default OUT_DIR = ~/Projects/a1/data/eval/nav)

Inputs:
  /data/eval/nav/<bag>.npz          nav_dump.py extracts (pose in map frame, costmaps, plans, /rosout)
  ground_truth/nav_send_goals_20261204.txt   start pose on S, per-goal result, time and wall-clock end
  ground_truth/nav_trials.csv       tape readings and contacts (hand sheet)
  ground_truth/objects.csv          tower boxes (S frame)
Outputs (OUT_DIR): nav_legs.csv (one row per bag and goal), nav_t4.csv / .md (one row per run),
  nav_f8.png (2 x 2: global costmap and paths around the tower row, B1 vs D, both tower layouts),
  nav_collision.csv (each "collision ahead" warning, classified; see collision_kind).

Times: the bag stamps are the robot's clock; send_goals prints local wall-clock (US Pacific, UTC-8 on
2026-12-04) at each goal's end, so a leg runs from (end - duration) to end.
Tower clearance: the robot's footprint polygon (nav2_common.yaml, no padding) moved along the live pose
(map frame, put into the S frame with the start pose on S), shortest distance to each tower's 7 x 7 cm
box; <= 0 means the live pose puts the robot on the tower. The live pose has its own error (a few cm),
so this checks the hand-recorded contacts, it does not replace them.
"""
import datetime as dt
import math
import os
import re
import sys
from zoneinfo import ZoneInfo

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.patches import Rectangle

HERE = os.path.dirname(os.path.abspath(__file__))
GT = os.path.join(HERE, '..', 'ground_truth')
NAV = os.path.expanduser('~/Projects/a1/data/eval/nav')
OUT = sys.argv[1] if len(sys.argv) > 1 else NAV
TZ = ZoneInfo('America/Los_Angeles')
DAY = dt.date(2026, 12, 4)
TILE = 0.361
FOOT = np.array([[0.150, 0.110], [0.150, -0.110], [-0.131, -0.110], [-0.187, -0.065],
                 [-0.187, 0.065], [-0.131, 0.110]])
RUNS = [('NAV_D_1_20261204', 'D', 1, 'T0-T6'), ('NAV_B1_1_20261204', 'B1', 1, 'T0-T6'),
        ('NAV_D_2_20261204', 'D', 2, 'T2,T5,T6'), ('NAV_B1_2_20261204', 'B1', 2, 'T2,T5,T6')]
TOWERS_IN = {'T0-T6': [f'T{i}' for i in range(7)], 'T2,T5,T6': ['T2', 'T5', 'T6']}


def parse_send_goals(path):
    runs, cur = {}, None
    for line in open(path):
        m = re.match(r'## (\S+)', line)
        if m:
            cur = runs.setdefault(m.group(1), {'goals': []})
            continue
        if cur is None:
            continue
        m = re.match(r'start \(robot on S\): map pose \(([-\d.]+), ([-\d.]+), ([-\d.]+) deg\); pointer ([\d.]+)', line)
        if m:
            x, y, yaw, p = map(float, m.groups())
            cur['start'] = (x, y, math.radians(yaw))
            cur['pointer'] = p
        m = re.match(r'goal (\d) (\w+):\S+ .*: (\w+) in ([\d.]+) s \(wall clock (\d+):(\d+):(\d+)\)', line)
        if m:
            n, mark, res, secs, hh, mm, ss = m.groups()
            end = dt.datetime.combine(DAY, dt.time(int(hh), int(mm), int(ss)), TZ).timestamp()
            cur['goals'].append(dict(goal=int(n), mark=mark, result=res, time_s=float(secs),
                                     t0=end - float(secs), t1=end))
    return runs


def to_s(xy, start, ptr):
    bx, by, byaw = start
    c, s = math.cos(byaw), math.sin(byaw)
    dx, dy = xy[:, 0] - bx, xy[:, 1] - by
    return np.column_stack([c * dx + s * dy - ptr, -s * dx + c * dy])


def towers():
    obj = pd.read_csv(os.path.join(GT, 'objects.csv'))
    t = obj[obj.object.str.startswith('T')].copy()
    t['x'] = (t.tile_fwd_min + t.tile_fwd_max) / 2 * TILE
    t['y'] = -(t.tile_right_min + t.tile_right_max) / 2 * TILE
    t['h'] = (t.tile_fwd_max - t.tile_fwd_min) / 2 * TILE
    return t.set_index('object')


def seg_dist(p, a, b):
    ab = b - a
    u = np.clip(((p - a) @ ab) / (ab @ ab), 0, 1)
    return np.hypot(*(a + np.outer(u, ab) - p).T)


def clearance(pose_s, yaw_s, tw):
    """Min distance from the footprint polygon to the tower box, for each pose (<= 0: overlap)."""
    box = np.array([[tw.x - tw.h, tw.y - tw.h], [tw.x + tw.h, tw.y - tw.h], [tw.x + tw.h, tw.y + tw.h],
                    [tw.x - tw.h, tw.y + tw.h]])
    out = np.empty(len(pose_s))
    for i, ((x, y), a) in enumerate(zip(pose_s, yaw_s)):
        c, s = math.cos(a), math.sin(a)
        poly = FOOT @ np.array([[c, s], [-s, c]]) + (x, y)
        # overlap test: any box corner in the polygon or polygon vertex in the box (convex shapes)
        inside_box = np.any((np.abs(poly[:, 0] - tw.x) <= tw.h) & (np.abs(poly[:, 1] - tw.y) <= tw.h))
        local = (box - (x, y)) @ np.array([[c, -s], [s, c]])
        from matplotlib.path import Path
        inside_poly = np.any(Path(FOOT).contains_points(local))
        if inside_box or inside_poly:
            out[i] = 0.0
            continue
        d = min(seg_dist(box, poly[k], poly[(k + 1) % len(poly)]).min() for k in range(len(poly)))
        d = min(d, min(seg_dist(poly, box[k], box[(k + 1) % 4]).min() for k in range(4)))
        out[i] = d
    return out


def count(z, t0, t1, name, pat):
    t, n, m = z['log_t'], z['log_name'], z['log_msg']
    k = (t >= t0) & (t <= t1) & np.array([name in str(a) for a in n]) & np.array([re.search(pat, str(b)) is not None for b in m])
    return int(k.sum())


def grid_cells(info, grid, thr):
    ox, oy, res, w, h = info
    j, i = np.nonzero(grid >= thr)
    return np.column_stack([ox + (i + 0.5) * res, oy + (j + 0.5) * res])


def collision_kind(z, info, t, tw_all, names):
    """What lay ahead at a "collision ahead" warning (RPP: the projected footprint meets a lethal cell).

    Lethal local-costmap cells (odom frame) in a strip 0-0.7 m ahead of the robot and 0.25 m to each side
    are moved into the map frame with the same moment's poses, then compared with the bag's final SLAM
    map and the tower boxes: within 8 cm of a tower -> 'tower'; of an occupied map cell -> 'wall/furniture';
    else 'phantom' (nothing there in the final map: depth noise, or something that moved, e.g. a person).
    'none ahead': no lethal cell in the strip (RPP checks along the curved path, further than the strip,
    or the costmap changed between the check and the published snapshot).
    """
    ip = min(np.searchsorted(z['pose_t'], t), len(z['pose_t']) - 1)
    pm, po = z['pose'][ip], z['opose'][ip]
    il = int(np.argmin(np.abs(z['lcm_t'] - t)))
    lc = grid_cells(z['lcm_info'][il], z['lcm_grid'][il], 100)
    c, s = math.cos(po[2]), math.sin(po[2])
    rel = (lc - po[:2]) @ np.array([[c, -s], [s, c]])
    rel = rel[(rel[:, 0] > 0) & (rel[:, 0] < 0.7) & (np.abs(rel[:, 1]) < 0.25)]
    if not len(rel):
        return 'none ahead'
    cm, sm = math.cos(pm[2]), math.sin(pm[2])
    amap = rel @ np.array([[cm, sm], [-sm, cm]]) + pm[:2]
    sfr = to_s(amap, info['start'], info['pointer'])
    dtw = np.min([np.maximum(np.abs(sfr[:, 0] - tw_all.loc[n].x), np.abs(sfr[:, 1] - tw_all.loc[n].y)) - tw_all.loc[n].h
                  for n in names], axis=0)
    if (dtw < 0.08).any():
        return 'tower'
    mc = grid_cells(z['map_info'], z['map_grid'], 65)
    dmap = np.min(np.hypot(*(amap[:, None, :] - mc[None]).transpose(2, 0, 1)), axis=1)
    return 'wall/furniture' if (dmap < 0.08).any() else 'phantom'


def main():
    sg = parse_send_goals(os.path.join(GT, 'nav_send_goals_20261204.txt'))
    sheet = pd.read_csv(os.path.join(GT, 'nav_trials.csv'))
    tw_all = towers()
    legs, data = [], {}
    for bag, cfg, run, layout in RUNS:
        z = np.load(f'{NAV}/{bag}.npz', allow_pickle=True)
        info = sg[bag]
        ps = to_s(z['pose'][:, :2], info['start'], info['pointer'] + 0.0)
        yaw_s = z['pose'][:, 2] - info['start'][2]
        data[bag] = (z, info, ps, yaw_s)
        for g in info['goals']:
            k = (z['pose_t'] >= g['t0']) & (z['pose_t'] <= g['t1'])
            p = ps[k]
            row = dict(bag=bag, config=cfg, run=run, towers=layout, goal=g['goal'], mark=g['mark'],
                       result=g['result'], time_s=g['time_s'],
                       path_m=float(np.hypot(*np.diff(p, axis=0).T).sum()) if k.sum() > 1 else np.nan,
                       collision_ahead=count(z, g['t0'], g['t1'], 'controller_server', 'collision ahead'),
                       missed_rate=count(z, g['t0'], g['t1'], 'controller_server', 'missed its desired rate'),
                       patience=count(z, g['t0'], g['t1'], 'controller_server', 'patience exceeded|Failed to make progress'),
                       clears=count(z, g['t0'], g['t1'], 'costmap', 'clear'),
                       backups=count(z, g['t0'], g['t1'], 'behavior_server', 'Running backup'),
                       waits=count(z, g['t0'], g['t1'], 'behavior_server', 'Running wait'))
            for name in TOWERS_IN[layout]:
                c = clearance(p[::2], yaw_s[k][::2], tw_all.loc[name]) if k.sum() else np.array([np.nan])
                row[f'clr_{name}_cm'] = round(float(c.min()) * 100, 1)
            legs.append(row)
    legs = pd.DataFrame(legs)
    legs = legs.merge(sheet[['bag', 'mark', 'contact', 'err_cm', 'along_cm', 'left_cm']], on=['bag', 'mark'], how='left')
    os.makedirs(OUT, exist_ok=True)
    legs.to_csv(f'{OUT}/nav_legs.csv', index=False)

    t4 = []
    for (bag, cfg, run, layout), g in zip(RUNS, [legs[legs.bag == b[0]] for b in RUNS]):
        clr = g[[c for c in g.columns if c.startswith('clr_')]].min()
        contacts = sheet[(sheet.bag == bag) & sheet.contact.notna()].contact.tolist()
        m = g[g.mark != 'H1']
        t4.append({'Run': f'{cfg} run {run}', 'Towers': layout,
                   'Goals reached': f"{(g.result == 'SUCCEEDED').sum()}/{len(g)}",
                   'Towers touched (sheet)': ', '.join(contacts) if contacts else 'none',
                   'Closest tower (live pose, cm)': f"{clr.min():.0f} ({clr.idxmin()[4:-3]})",
                   'Stop error median / max (cm)': f"{m.err_cm.median():.1f} / {m.err_cm.max():.1f}",
                   'Time S to S (s)': round(g.time_s.sum(), 1),
                   'Path (m)': round(g.path_m.sum(), 2),
                   '"Collision ahead"': int(g.collision_ahead.sum()),
                   'Recoveries (clear / wait / back up)': f"{int(g.clears.sum())} / {int(g.waits.sum())} / {int(g.backups.sum())}",
                   'Missed 10 Hz loops (per s)': f"{int(g.missed_rate.sum())} ({g.missed_rate.sum() / g.time_s.sum():.1f})"})
    t4 = pd.DataFrame(t4)
    t4.to_csv(f'{OUT}/nav_t4.csv', index=False)
    with open(f'{OUT}/nav_t4.md', 'w') as f:
        f.write('| ' + ' | '.join(t4.columns) + ' |\n|' + '---|' * len(t4.columns) + '\n')
        for _, r in t4.iterrows():
            f.write('| ' + ' | '.join(str(v) for v in r) + ' |\n')

    coll = []
    for bag, cfg, run, layout in RUNS:
        z, info = data[bag][0], data[bag][1]
        k = np.array(['collision ahead' in str(m) for m in z['log_msg']])
        for t in z['log_t'][k]:
            leg = next((g['mark'] for g in info['goals'] if g['t0'] <= t <= g['t1']), None)
            if leg is None:     # between goal legs: T4 counts only warnings inside a leg, so skip it here too
                continue
            coll.append(dict(bag=bag, config=cfg, run=run, t_s=round(t - info['goals'][0]['t0'], 1), leg=leg,
                             kind=collision_kind(z, info, t, tw_all, TOWERS_IN[layout])))
    coll = pd.DataFrame(coll)
    coll.to_csv(f'{OUT}/nav_collision.csv', index=False)
    print(coll.groupby(['bag', 'kind']).size().unstack(fill_value=0))

    fig_f8(data, legs, tw_all)
    fig_f8_paper(data, legs, tw_all)
    print(legs.to_string())
    print(t4.to_string())


def costmap_s(z, i, info):
    ox, oy, res, w, h = z['gcm_info'][i]
    w, h = int(w), int(h)
    gx = ox + np.arange(w + 1) * res
    gy = oy + np.arange(h + 1) * res
    X, Y = np.meshgrid(gx, gy)
    s = to_s(np.column_stack([X.ravel(), Y.ravel()]), info['start'], info['pointer'])
    return s[:, 0].reshape(X.shape), s[:, 1].reshape(X.shape), z['gcm_grid'][i].astype(float)


def fig_f8(data, legs, tw_all):
    fig, axs = plt.subplots(2, 2, figsize=(12, 13), layout='compressed')
    cmap = plt.get_cmap('Greys').copy()
    for ax, (bag, cfg, run, layout) in zip(axs.T.ravel(), RUNS):
        z, info, ps, yaw_s = data[bag]
        g = {x['mark']: x for x in info['goals']}
        t0, t1 = g['H2']['t1'], g['S']['t1']                  # legs H2 -> W3 -> S, past the tower row
        k = (z['pose_t'] >= t0) & (z['pose_t'] <= t1)
        # the costmap snapshot: when the robot is closest to the tower row's centre
        row = tw_all.loc[TOWERS_IN[layout]]
        cx, cy = row.x.mean(), row.y.mean()
        tt = z['pose_t'][k]
        i_close = np.argmin(np.hypot(ps[k][:, 0] - cx, ps[k][:, 1] - cy))
        t_snap = tt[i_close]
        gi = int(np.argmin(np.abs(z['gcm_t'] - t_snap)))
        X, Y, C = costmap_s(z, gi, info)
        C = np.ma.masked_where(C <= 0, C)
        ax.pcolormesh(Y, X, C, cmap=cmap, vmin=0, vmax=100, shading='flat', rasterized=True)
        pi = int(np.argmin(np.abs(z['plan_t'] - t_snap)))
        n0 = int(z['plan_n'][:pi].sum())
        plan = to_s(z['plan_xy'][n0:n0 + int(z['plan_n'][pi])], info['start'], info['pointer'])
        ax.plot(plan[:, 1], plan[:, 0], '--', color='tab:blue', lw=1.5, label='planned path (at snapshot)')
        p = ps[k]
        ax.plot(p[:, 1], p[:, 0], color='tab:red', lw=1.3, label='driven path H2 → W3 → S (live pose)')
        ax.plot(ps[k][i_close, 1], ps[k][i_close, 0], 'o', color='tab:red', ms=6)
        for name, t in tw_all.iterrows():
            here = name in TOWERS_IN[layout]
            ax.add_patch(Rectangle((t.y - t.h, t.x - t.h), 2 * t.h, 2 * t.h, fc='tab:orange' if here else 'none',
                                   ec='tab:orange' if here else '0.7', lw=1, ls='-' if here else ':', zorder=4))
            if here:
                ax.annotate(f'{name} {t.height_m * 100:.1f}', (t.y - t.h, t.x), xytext=(4, 0), textcoords='offset points',
                            fontsize=7, va='center', color='tab:orange')
        for mark, (mx, my) in {'S': (0, 0), 'W3': (-1.444, 0.361)}.items():
            ax.plot(my, mx, 'k+', ms=10)
            ax.annotate(mark, (my, mx), xytext=(5, 5), textcoords='offset points', fontsize=9)
        contacts = legs[(legs.bag == bag) & legs.contact.notna()].contact.tolist()
        ax.set_title(f"{'D. RTAB fused' if cfg == 'D' else 'B. RTAB lidar'}, run {run} (towers {layout})\n"
                     f"towers touched: {', '.join(contacts) if contacts else 'none'}", fontsize=10)
        ax.set_xlim(1.3, -0.9); ax.set_ylim(-2.0, 1.2); ax.set_aspect('equal'); ax.grid(alpha=0.3)
        ax.set_xlabel('y, left (m)'); ax.set_ylabel('x, along S heading (m)')
    axs[0, 0].legend(loc='lower left', fontsize=8)
    sm = plt.cm.ScalarMappable(cmap=cmap, norm=plt.Normalize(0, 100))
    fig.colorbar(sm, ax=axs, shrink=0.5, label='global costmap cost (100 = obstacle, 99 = robot centre would touch)')
    fig.suptitle('Nav trials, legs past the tower row: global costmap when the robot is closest to the row, '
                 'S frame\n(filled towers = in place for that run; outline = not placed)', fontsize=11)
    fig.savefig(f'{OUT}/nav_f8.png', dpi=130)
    plt.close(fig)



def fig_f8_paper(data, legs, tw_all):
    """F8 at its printed size: one row across both IEEE columns (7.16 in), runs paired B | D, 7 pt text.
    Same content as fig_f8 (global costmap when closest to the row, plan at that moment, driven path)."""
    order = [r for r in RUNS if r[1] == 'B1' and r[2] == 1] + [r for r in RUNS if r[1] == 'D' and r[2] == 1] + \
            [r for r in RUNS if r[1] == 'B1' and r[2] == 2] + [r for r in RUNS if r[1] == 'D' and r[2] == 2]
    plt.rcParams.update({'font.size': 7})
    fig, axs = plt.subplots(1, 4, figsize=(7.16, 2.95), layout='compressed', sharey=True)
    cmap = plt.get_cmap('Greys').copy()
    for ax, (bag, cfg, run, layout) in zip(axs, order):
        z, info, ps, yaw_s = data[bag]
        g = {x['mark']: x for x in info['goals']}
        k = (z['pose_t'] >= g['H2']['t1']) & (z['pose_t'] <= g['S']['t1'])
        row = tw_all.loc[TOWERS_IN[layout]]
        i_close = np.argmin(np.hypot(ps[k][:, 0] - row.x.mean(), ps[k][:, 1] - row.y.mean()))
        t_snap = z['pose_t'][k][i_close]
        X, Y, C = costmap_s(z, int(np.argmin(np.abs(z['gcm_t'] - t_snap))), info)
        ax.pcolormesh(Y, X, np.ma.masked_where(C <= 0, C), cmap=cmap, vmin=0, vmax=100, shading='flat',
                      rasterized=True)
        pi = int(np.argmin(np.abs(z['plan_t'] - t_snap)))
        n0 = int(z['plan_n'][:pi].sum())
        plan = to_s(z['plan_xy'][n0:n0 + int(z['plan_n'][pi])], info['start'], info['pointer'])
        ax.plot(plan[:, 1], plan[:, 0], '--', color='tab:blue', lw=1.0, label='plan at that moment')
        ax.plot(ps[k][:, 1], ps[k][:, 0], color='tab:red', lw=0.9, label='driven path, H2 → W3 → S')
        ax.plot(ps[k][i_close, 1], ps[k][i_close, 0], 'o', color='tab:red', ms=3)
        contacts = legs[(legs.bag == bag) & legs.contact.notna()].contact.tolist()
        hit = set(','.join(contacts).replace(' ', '').split(',')) if contacts else set()
        hit = {f'T{i}' for c in hit if '-' in c for i in range(int(c.split('-')[0][1:]), int(c.split('-')[1][1:]) + 1)} | \
              {c for c in hit if '-' not in c}
        for name, t in tw_all.iterrows():
            here = name in TOWERS_IN[layout]
            ax.add_patch(Rectangle((t.y - t.h, t.x - t.h), 2 * t.h, 2 * t.h, zorder=4, lw=0.8,
                                   fc=('tab:red' if name in hit else 'tab:orange') if here else 'none',
                                   ec=('tab:red' if name in hit else 'tab:orange') if here else '0.7',
                                   ls='-' if here else ':'))
            if here and cfg == 'B1':
                ax.annotate(f'{t.height_m * 100:g}', (t.y + t.h, t.x), xytext=(-2, 0), textcoords='offset points',
                            fontsize=5.5, va='center', ha='right', color='0.15',
                            bbox=dict(fc='white', ec='none', pad=0.3, alpha=0.8))
        for mark, (mx, my) in {'S': (0, 0), 'W3': (-1.444, 0.361)}.items():
            ax.plot(my, mx, 'k+', ms=6, mew=0.8)
            ax.annotate(mark, (my, mx), xytext=(3, 3), textcoords='offset points', fontsize=6.5)
        name = 'D (fused)' if cfg == 'D' else 'B (lidar)'
        ax.set_title(f'{name}, run {run}\n' + (f'hit {", ".join(contacts).replace("-", "–")}' if contacts else 'no contact'),
                     fontsize=7, color='tab:red' if contacts else 'k')
        ax.set_xlim(1.3, -0.9); ax.set_ylim(-2.0, 1.2); ax.set_aspect('equal'); ax.grid(alpha=0.3, lw=0.4)
        ax.set_xlabel('y, left (m)')
        ax.tick_params(length=2, pad=1)
    axs[0].set_ylabel('x, along S heading (m)')
    h, l = axs[0].get_legend_handles_labels()
    sm = plt.cm.ScalarMappable(cmap=cmap, norm=plt.Normalize(0, 100))
    cb = fig.colorbar(sm, ax=axs, orientation='horizontal', fraction=0.04, pad=0.03, aspect=40, shrink=0.38,
                      anchor=(1.0, 0.5))
    cb.set_label('global costmap cost (100 = obstacle)', fontsize=6.5); cb.ax.tick_params(labelsize=6, length=2)
    fig.legend(h, l, loc='lower left', ncol=2, fontsize=6.5, frameon=False, bbox_to_anchor=(0.0, -0.01))
    fig.savefig(f'{OUT}/nav_f8_paper.png', dpi=400)
    plt.rcParams.update(plt.rcParamsDefault)
    plt.close(fig)


if __name__ == '__main__':
    main()
