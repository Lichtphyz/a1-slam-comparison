#!/usr/bin/env python3
"""Combine the takes of each route into the headline table (T2 draft): plumbing only.

Reads, for every bag whose name starts with a route prefix (RA_, RB_, ...):
  <eval>/<bag>/summary/table.csv     pipeline stats per config (summarize.py)
  <eval>/metrics.csv  (optional)     the metric step's results, one row per bag and config:
      bag,config,waypoint_rmse_cm,waypoint_max_cm,waypoint_fit_rmse_cm,return_err_cm,return_err_deg,
      map_dim_err_pct   (metrics.py writes all but the last; extra columns are ignored)
      config = odom | A | B1 | C | D ; empty cells allowed
Writes <eval>/aggregate/:
  per_take.csv    one row per bag x config, every number used
  T2.csv, T2.md   per route and config: mean (min-max) over the takes, n = number of takes

usage: aggregate.py [EVAL_ROOT] [ROUTE...]   (default routes: every prefix found, e.g. RA RB)
"""
import csv
import os
import re
import sys

CODES = {'Odometry only': 'odom', 'A.': 'A', 'B.': 'B1', 'C.': 'C', 'D.': 'D'}
LABEL = {'odom': 'Odometry only', 'A': 'A. slam_toolbox', 'B1': 'B. RTAB lidar',
         'C': 'C. RTAB RGB-D', 'D': 'D. RTAB fused'}
ORDER = ['odom', 'A', 'B1', 'C', 'D']
METRICS = ['waypoint_rmse_cm', 'waypoint_max_cm', 'waypoint_fit_rmse_cm', 'return_err_cm', 'return_err_deg',
           'map_dim_err_pct']
STATS = ['tracking_lost_pct', 'loop_global', 'loop_proximity', 'odom_rate_hz', 'slam_updates_hz',
         'cpu_mean_pct', 'cpu_max_pct', 'rss_max_mb', 'path_m']
COLS = METRICS + STATS
FMT = {'waypoint_rmse_cm': '{:.1f}', 'waypoint_max_cm': '{:.1f}', 'waypoint_fit_rmse_cm': '{:.1f}',
       'return_err_cm': '{:.1f}', 'return_err_deg': '{:.1f}','tracking_lost_pct': '{:.1f}', 'loop_global': '{:.0f}', 'loop_proximity': '{:.0f}',
       'rss_max_mb': '{:.0f}', 'cpu_mean_pct': '{:.0f}', 'cpu_max_pct': '{:.0f}'}


def code(label):
    for k, v in CODES.items():
        if label.startswith(k):
            return v
    return label


def num(s):
    try:
        return float(s)
    except (TypeError, ValueError):
        return None


def parse_row(r):
    out = {k: num(r.get(k)) for k in ('odom_rate_hz', 'slam_updates_hz', 'cpu_mean_pct', 'cpu_max_pct',
                                       'rss_max_mb', 'path_m')}
    m = re.search(r'\(([\d.]+)%\)', r.get('tracking_lost', ''))
    out['tracking_lost_pct'] = float(m.group(1)) if m else None
    m = re.match(r'\s*(\d+) global \+ (\d+) proximity', r.get('loop_closures', ''))
    out['loop_global'], out['loop_proximity'] = (float(m.group(1)), float(m.group(2))) if m else (None, None)
    return out


def cell(vals, key):
    v = [x for x in vals if x is not None]
    if not v:
        return ''
    f = FMT.get(key, '{:.2f}')
    mean = sum(v) / len(v)
    return f.format(mean) if len(v) == 1 else f'{f.format(mean)} ({f.format(min(v))}–{f.format(max(v))})'


def main():
    root = sys.argv[1] if len(sys.argv) > 1 else (
        '/data/eval' if os.path.isdir('/data/eval') else os.path.expanduser('~/Projects/a1/data/eval'))
    bags = sorted(d for d in os.listdir(root) if os.path.exists(os.path.join(root, d, 'summary', 'table.csv'))
                  and re.match(r'^[A-Z]+_\d+_', d))
    routes = sys.argv[2:] or sorted({b.split('_')[0] for b in bags})
    metrics = {}
    mp = os.path.join(root, 'metrics.csv')
    if os.path.exists(mp):
        with open(mp, newline='') as f:
            for r in csv.DictReader(f):
                metrics[(r['bag'], r['config'])] = {k: num(r.get(k)) for k in METRICS}

    per_take = []
    for bag in bags:
        route = bag.split('_')[0]
        if route not in routes:
            continue
        with open(os.path.join(root, bag, 'summary', 'table.csv'), newline='') as f:
            for r in csv.DictReader(f):
                c = code(r['config'])
                row = {'route': route, 'bag': bag, 'config': c, **parse_row(r)}
                row.update(metrics.get((bag, c), {k: None for k in METRICS}))
                per_take.append(row)

    out = os.path.join(root, 'aggregate')
    os.makedirs(out, exist_ok=True)
    with open(os.path.join(out, 'per_take.csv'), 'w', newline='') as f:
        w = csv.writer(f)
        w.writerow(['route', 'bag', 'config'] + COLS)
        for r in per_take:
            w.writerow([r['route'], r['bag'], r['config']] + ['' if r[k] is None else r[k] for k in COLS])

    t2, md = [], ['T2 draft: mean (min–max) over the takes of each route. Desktop replay: rates, '
                  'CPU and RAM are not Jetson numbers. Metric columns come from the metric step '
                  '(`metrics.csv`); empty until it exists.\n']
    for route in routes:
        rows = [r for r in per_take if r['route'] == route]
        if not rows:
            continue
        n = len({r['bag'] for r in rows})
        md += [f'\n### Route {route} ({n} takes)\n', '| config | ' + ' | '.join(COLS) + ' |',
               '|' + '---|' * (len(COLS) + 1)]
        for c in ORDER:
            rc = [r for r in rows if r['config'] == c]
            if not rc:
                continue
            cells = [cell([r[k] for r in rc], k) for k in COLS]
            t2.append([route, n, LABEL[c]] + cells)
            md.append(f'| {LABEL[c]} | ' + ' | '.join(cells) + ' |')
    with open(os.path.join(out, 'T2.csv'), 'w', newline='') as f:
        w = csv.writer(f)
        w.writerow(['route', 'takes', 'config'] + COLS)
        w.writerows(t2)
    with open(os.path.join(out, 'T2.md'), 'w') as f:
        f.write('\n'.join(md) + '\n')
    print('\n'.join(md))
    print(f'\n-> {out}/T2.md, T2.csv, per_take.csv')


if __name__ == '__main__':
    main()
