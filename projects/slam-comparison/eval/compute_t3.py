#!/usr/bin/env python3
"""Table T3, onboard compute: the SLAM node alone on the Jetson (V04 replay) and the whole robot while it
navigates (live nav trials, B1 vs D).

    python compute_t3.py [OUT_DIR]     (eval venv; default data/eval/compute)

Inputs
  results/T3_jetson_replay_V04.csv   per-config replay numbers (run_log 2026-12-01; the raw logs stay on the robot)
  data/bags/NAV_*_tegra.log          tegrastats at 1 Hz on the robot during the nav trials (whole board:
                                     bringup + live SLAM + Nav2 + onboard bag recording)
  ground_truth/nav_send_goals_20261204.txt   goal start/end times; each log is cut to the run
                                     (seconds while a goal is active; not the stops between goals)
Outputs  t3_live.csv (one row per run), t3.md (both parts as markdown tables).

Board CPU = mean over the 6 cores (100 % = all cores busy; at whatever clock each core ran, up to
1728 MHz); cores busy = the same in cores. RAM = used, whole board. Power = VDD_IN (board input).
"""
import os
import re
import sys

import numpy as np
import pandas as pd

sys.argv, ARGS = sys.argv[:1], sys.argv[1:]
import nav_trials as N   # noqa: E402  (send_goals parsing, time zone)

HERE = os.path.dirname(os.path.abspath(__file__))
BAGS = os.path.expanduser('~/Projects/a1/data/bags')
OUT = ARGS[0] if ARGS else os.path.expanduser('~/Projects/a1/data/eval/compute')
REPLAY = os.path.join(HERE, '..', 'results', 'T3_jetson_replay_V04.csv')
RUNS = [('NAV_D_1_20261204', 'D', 'trial'), ('NAV_D_2_20261204', 'D', 'trial'),
        ('NAV_B1_1_20261204', 'B1', 'trial'), ('NAV_B1_2_20261204', 'B1', 'trial'),
        ('NAV_D_3_20261204', 'D', 'extra (low barriers)'), ('NAV_D_5_20261204', 'D', 'extra (low barriers)')]
LINE = re.compile(r'(\d\d-\d\d-\d{4} \d\d:\d\d:\d\d) RAM (\d+)/(\d+)MB .*?CPU \[([^\]]*)\].*?GR3D_FREQ (\d+)%'
                  r'.*?tj@([\d.]+)C.*?VDD_IN (\d+)mW')


def read_tegra(path):
    rows = []
    for line in open(path):
        m = LINE.search(line)
        if not m:
            continue
        t, ram, ram_tot, cpu, gpu, tj, vin = m.groups()
        cores = [float(c.split('%')[0]) if '%' in c else 0.0 for c in cpu.split(',')]   # 'off' cores = 0
        ts = pd.Timestamp(t, tz=N.TZ).timestamp()
        rows.append((ts, float(ram), float(ram_tot), np.mean(cores), float(gpu), float(tj), float(vin) / 1000))
    return pd.DataFrame(rows, columns=['t', 'ram_mb', 'ram_total_mb', 'cpu_pct', 'gpu_pct', 'tj_c', 'power_w'])


def main():
    os.makedirs(OUT, exist_ok=True)
    sg = N.parse_send_goals(os.path.join(N.GT, 'nav_send_goals_20261204.txt'))
    live = []
    for bag, cfg, kind in RUNS:
        d = read_tegra(os.path.join(BAGS, f'{bag}_tegra.log'))
        goals = sg[bag]['goals']
        t0 = min(g['t0'] for g in goals)
        active = np.zeros(len(d), bool)    # only while a goal is active (not the stops for tape readings)
        for g in goals:
            active |= (d.t >= g['t0']).values & (d.t <= g['t1']).values
        w = d[active]
        live.append(dict(run=bag.replace('_20261204', ''), config=cfg, kind=kind, seconds=len(w),
                         cpu_mean_pct=w.cpu_pct.mean(), cpu_p95_pct=w.cpu_pct.quantile(0.95),
                         cores_busy_mean=w.cpu_pct.mean() * 6 / 100,
                         ram_mean_gb=w.ram_mb.mean() / 1000, ram_max_gb=w.ram_mb.max() / 1000,
                         power_mean_w=w.power_w.mean(), power_max_w=w.power_w.max(),
                         tj_max_c=w.tj_c.max(), gpu_mean_pct=w.gpu_pct.mean(),
                         log_before_run_s=int(t0 - d.t.iloc[0])))
    live = pd.DataFrame(live)
    live.round(3).to_csv(os.path.join(OUT, 't3_live.csv'), index=False)

    rep = pd.read_csv(REPLAY)
    md = ['**T3a. SLAM node alone on the Jetson** (replay of bag V04, 166 s, real time; CPU in % of one core, '
          '6 cores)', '', '| Config | CPU mean | CPU peak | Peak RAM | Odometry rate | Tracking lost |',
          '|---|---|---|---|---|---|']
    for r in rep.itertuples():
        rate = f'{r.odom_rate_hz:.1f} Hz' if pd.notna(r.odom_rate_hz) else '—'
        lost = f'{r.tracking_lost_pct:g} %' if pd.notna(r.tracking_lost_pct) else '—'
        md.append(f'| {r.config} | {r.cpu_mean_pct:g} % | {r.cpu_peak_pct:g} % | {r.ram_peak_mb:g} MB | {rate} | {lost} |')
    md += ['', '**T3b. Whole robot while navigating** (live nav trials: bringup + live SLAM + Nav2 + onboard bag '
           'recording; seconds while a goal is active; board CPU = mean over the 6 cores)', '',
           '| Run | Config | Time | Board CPU mean (p95) | Cores busy | RAM mean (max) | Power mean (max) | Tj max |',
           '|---|---|---|---|---|---|---|---|']
    for r in live.itertuples():
        md.append(f'| {r.run}{"" if r.kind == "trial" else " *"} | {r.config} | {r.seconds} s | '
                  f'{r.cpu_mean_pct:.0f} % ({r.cpu_p95_pct:.0f} %) | {r.cores_busy_mean:.1f} | '
                  f'{r.ram_mean_gb:.2f} ({r.ram_max_gb:.2f}) GB | {r.power_mean_w:.1f} ({r.power_max_w:.1f}) W | '
                  f'{r.tj_max_c:.0f} °C |')
    tr = live[live.kind == 'trial'].groupby('config')[['cpu_mean_pct', 'cores_busy_mean', 'ram_mean_gb',
                                                        'power_mean_w']].mean()
    md += ['', '\\* extra low-barrier runs, not part of the paired trials.', '',
           f'Trials, D − B1: board CPU {tr.cpu_mean_pct.D - tr.cpu_mean_pct.B1:+.0f} points '
           f'({tr.cores_busy_mean.D - tr.cores_busy_mean.B1:+.1f} cores), RAM '
           f'{tr.ram_mean_gb.D - tr.ram_mean_gb.B1:+.2f} GB, power {tr.power_mean_w.D - tr.power_mean_w.B1:+.1f} W. ' +
           (f'GPU (GR3D) 0 % throughout (nothing here uses the GPU).' if live.gpu_mean_pct.max() == 0
            else f'GPU (GR3D) mean at most {live.gpu_mean_pct.max():.1f} %.')]
    open(os.path.join(OUT, 't3.md'), 'w').write('\n'.join(md) + '\n')
    print('\n'.join(md))


if __name__ == '__main__':
    main()
