#!/usr/bin/env python3
"""Build the metric step's input: one row per waypoint visit, per bag (plumbing only).

For each bag it joins
  - the pipeline's stop list   (<eval>/<bag>/summary/stops.csv: every stop >= 1 s, with each
                                config's base_footprint pose at the end of the stop)
  - the ground truth           (ground_truth/marks.csv, setup.csv, stops.csv = the stop sheets)
and writes <eval>/<bag>/summary/metric_input.csv (+ <eval>/metric_input_all.csv).

Matching (no error math here; alignment and errors are the metric step's job):
  1. Waypoint stops = stops of >= MIN_STOP_S, plus the bag's first stop (the start on S).
  2. Each one is assigned to the nearest surveyed mark, using a reference pose anchored at the
     first stop (= S) and the pointer offset (setup.csv): config D if it has a pose at that stop,
     else B1, else the bag odometry. (Odometry alone failed on FT_L, 1.8 m off by the end at
     crawl speed; D and B1 sit within ~2 cm of the marks.) The reference is only for matching.
  3. Consecutive stops on the same mark are one visit (re-park, retry): the LAST one is kept.
  4. The visit sequence must equal the stop sheet's mark sequence for that bag; otherwise the
     bag is reported as a mismatch and no rows are written for it.

Output columns: bag, visit (= stop-sheet stop number), mark, pipeline stop index, t_end, dur_s,
assign_dist_m (reference-pose pointer to mark, a sanity value), the mark in S's frame
(mark_x_m forward, mark_y_m left; pointer position), the sheet readings (ring_cm, dx_cm, dy_cm,
tyre_front_mm, tyre_rear_mm, notes), pointer_ahead_m, then odom_x/y/yaw and <cfg>_x/y/yaw:
base_footprint poses (not the pointer) in each config's own map frame (empty = no pose).

usage: metric_input.py [EVAL_ROOT] [BAG...]
       defaults: EVAL_ROOT=/data/eval (or ~/Projects/a1/data/eval on the host), all bags in stops.csv
"""
import csv
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
GT = os.path.join(HERE, '..', 'ground_truth')
MIN_STOP_S = 8.0        # waypoint stops were held > 10 s; repositioning pauses are 1-3 s
START_WINDOW_S = 20.0   # the first stop counts as the start on S if it begins this soon


def read_csv(path):
    with open(path, newline='') as f:
        return list(csv.DictReader(f))


def main():
    root = sys.argv[1] if len(sys.argv) > 1 else (
        '/data/eval' if os.path.isdir('/data/eval') else os.path.expanduser('~/Projects/a1/data/eval'))
    marks = {r['mark']: (float(r['x_m']), float(r['y_m'])) for r in read_csv(os.path.join(GT, 'marks.csv'))}
    setup = {r['key']: r['value'] for r in read_csv(os.path.join(GT, 'setup.csv'))}
    ptr = float(setup['pointer_ahead_of_base_footprint_m'])
    sheet = {}
    for r in read_csv(os.path.join(GT, 'stops.csv')):
        sheet.setdefault(r['bag'], []).append(r)
    bags = sys.argv[2:] or sorted(sheet)

    all_rows, header = [], None
    for bag in bags:
        sp = os.path.join(root, bag, 'summary', 'stops.csv')
        if not os.path.exists(sp):
            print(f'{bag}: no pipeline stops yet ({sp})')
            continue
        stops = read_csv(sp)
        cfgs = [c[:-2] for c in stops[0] if c.endswith('_x') and c != 'odom_x']
        t_bag0 = float(stops[0]['t_start'])  # close enough: the start stop begins within seconds

        refs = [c for c in ('D', 'B1', 'odom') if f'{c}_x' in stops[0]]

        def ref_of(r):
            # first config with a pose at this stop AND at the start stop (same frame needed)
            for c in refs:
                if r.get(f'{c}_x') and stops[0].get(f'{c}_x'):
                    return c
            return None

        def pointer(r, c):
            x, y, yaw = float(r[f'{c}_x']), float(r[f'{c}_y']), float(r[f'{c}_yaw'])
            return x + ptr * math.cos(yaw), y + ptr * math.sin(yaw)

        first = stops[0]
        if float(first['t_start']) - t_bag0 > START_WINDOW_S:
            print(f'{bag}: first stop is not at the start; skipped')
            continue
        def predicted(c):
            sx, sy = pointer(first, c)
            syaw = float(first[f'{c}_yaw'])
            return {m: (sx + mx * math.cos(syaw) - my * math.sin(syaw),
                        sy + mx * math.sin(syaw) + my * math.cos(syaw)) for m, (mx, my) in marks.items()}
        preds = {c: predicted(c) for c in refs if first.get(f'{c}_x')}

        visits = []  # [mark, stop_row, dist]
        for k, r in enumerate(stops):
            c = ref_of(r)
            if c is None or (k > 0 and float(r['dur_s']) < MIN_STOP_S):
                continue
            px, py = pointer(r, c)
            m, d = min(((m, math.hypot(px - qx, py - qy)) for m, (qx, qy) in preds[c].items()),
                       key=lambda v: v[1])
            if visits and visits[-1][0] == m:
                visits[-1] = [m, r, d]       # same mark again: re-park / retry, keep the last
            else:
                visits.append([m, r, d])

        want = [r['mark'] for r in sheet.get(bag, [])]
        got = [v[0] for v in visits]
        if got != want:
            print(f'{bag}: MISMATCH  stops {got}  vs sheet {want}')
            continue

        hdr = ['bag', 'visit', 'mark', 'stop', 't_end', 'dur_s', 'assign_dist_m', 'mark_x_m', 'mark_y_m',
               'ring_cm', 'dx_cm', 'dy_cm', 'tyre_front_mm', 'tyre_rear_mm', 'notes', 'pointer_ahead_m',
               'odom_x', 'odom_y', 'odom_yaw'] + [f'{c}_{a}' for c in cfgs for a in ('x', 'y', 'yaw')]
        rows = []
        for (m, r, d), s in zip(visits, sheet[bag]):
            row = [bag, s['stop'], m, r['stop'], r['t_end'], r['dur_s'], f'{d:.3f}',
                   f'{marks[m][0]:.4f}', f'{marks[m][1]:.4f}',
                   s['ring_cm'], s['dx_cm'], s['dy_cm'], s['tyre_front_mm'], s['tyre_rear_mm'], s['notes'],
                   f'{ptr:.3f}', r['odom_x'], r['odom_y'], r['odom_yaw']]
            row += [r.get(f'{c}_{a}', '') for c in cfgs for a in ('x', 'y', 'yaw')]
            rows.append(row)
        out = os.path.join(root, bag, 'summary', 'metric_input.csv')
        with open(out, 'w', newline='') as f:
            w = csv.writer(f)
            w.writerow(hdr)
            w.writerows(rows)
        header = header or hdr
        all_rows += rows
        print(f'{bag}: {len(rows)} visits OK, max assign dist {max(v[2] for v in visits):.2f} m -> {out}')

    if all_rows:
        out = os.path.join(root, 'metric_input_all.csv')
        with open(out, 'w', newline='') as f:
            w = csv.writer(f)
            w.writerow(header)
            w.writerows(all_rows)
        print(f'all: {len(all_rows)} rows -> {out}')


if __name__ == '__main__':
    main()
