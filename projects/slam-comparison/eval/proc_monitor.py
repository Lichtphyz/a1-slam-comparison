#!/usr/bin/env python3
"""Sample CPU and memory of the SLAM processes once per second.

usage: proc_monitor.py OUT_CSV PATTERN [PATTERN ...]
  Every process whose command line contains one of the patterns is summed.
  Columns: wall_t, n_procs, cpu_pct (100 = one full core), rss_mb.
  Stops on SIGINT/SIGTERM. Works on the PC and the Jetson (needs psutil).
"""
import signal
import sys
import time

import psutil

out, patterns = sys.argv[1], sys.argv[2:]
running = True


def stop(*_):
    global running
    running = False


signal.signal(signal.SIGINT, stop)
signal.signal(signal.SIGTERM, stop)

me = psutil.Process().pid
procs = {}
with open(out, 'w') as f:
    f.write('wall_t,n_procs,cpu_pct,rss_mb\n')
    while running:
        for p in psutil.process_iter(['pid', 'cmdline']):
            if p.pid == me or p.pid in procs:
                continue
            cmd = ' '.join(p.info['cmdline'] or [])
            if any(pat in cmd for pat in patterns):
                procs[p.pid] = p
                try:
                    p.cpu_percent(None)  # prime the counter
                except psutil.Error:
                    pass
        time.sleep(1.0)
        cpu = rss = 0.0
        alive = 0
        for pid, p in list(procs.items()):
            try:
                cpu += p.cpu_percent(None)
                rss += p.memory_info().rss
                alive += 1
            except psutil.Error:
                del procs[pid]
        f.write(f'{time.time():.2f},{alive},{cpu:.1f},{rss / 1e6:.1f}\n')
        f.flush()
