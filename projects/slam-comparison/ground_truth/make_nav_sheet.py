#!/usr/bin/env python3
"""Printable nav trial sheet (US Letter landscape), one block per trial run.

Protocol (decided 2026-12-04, outline.md "Data to record"): configs B1 and D, 2 runs each,
3 goals per run, plus a tower-path run per config and run. Each run is one bag, started
with the robot parked on S (so the map frame matches the course frame).

Per goal, by hand: reached (Nav2 reported success, no intervention), any contact or
intervention, and a tape reading of the pointer's offset from the goal mark (dx along the
course x axis = S heading, dy to its left; pointer minus mark, cm). Nav2 accepts any stop
within 15 cm, so the tape reading is needed even on success. Time to goal, the live pose,
path length, recoveries and clearances come from the bag.

Usage: python3 make_nav_sheet.py [out.pdf] [GOAL GOAL GOAL]
  default: nav_sheet.pdf next to this script, goal marks left blank to fill in
  e.g.  make_nav_sheet.py nav.pdf W1 H1 W3
"""
import os
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.backends.backend_pdf import PdfPages

HERE = os.path.dirname(os.path.abspath(__file__))
CONFIGS = ["D", "B1"]   # run order alternates D, B1, D, B1 (blocks list D first)
RUNS = 2
COLS = ["Bag ID", "Config", "Run", "Goal", "Mark", "Reached\n(Y/N)", "Contact /\nintervention",
        "dx cm", "dy cm", "Notes"]
WIDTHS = [3.0, 0.9, 0.7, 0.8, 0.9, 1.0, 1.6, 0.9, 0.9, 5.0]
SHADE = "0.88"
PER_PAGE = 28


def blocks(goals):
    for cfg in CONFIGS:
        for run in range(1, RUNS + 1):
            rows = [(f"G{i + 1}", goals[i] if goals else "") for i in range(3)] + [("", "")]
            yield f"NAV {cfg} run {run}", cfg, str(run), rows
    for cfg in CONFIGS:
        for run in range(1, RUNS + 1):
            yield f"TOWER {cfg} run {run}", cfg, str(run), [("end", ""), ("", "")]


def draw_page(pdf, page_blocks, page_no):
    fig = plt.figure(figsize=(11, 8.5))
    ax = fig.add_axes([0.03, 0.03, 0.94, 0.87])
    ax.set_xlim(0, sum(WIDTHS)); ax.set_ylim(0, PER_PAGE + 1.4); ax.invert_yaxis(); ax.axis("off")
    fig.text(0.03, 0.955, f"Nav trial sheet → ground_truth/nav_trials.csv   (page {page_no})",
             fontsize=12, weight="bold")
    fig.text(0.03, 0.937, "Start every run parked on S. Route S → H1 (pass-through, no reading) → G1 → G2 → G3; "
             "order D, B1, D, B1. Reached = Nav2 success with no intervention.", fontsize=7.5)
    fig.text(0.03, 0.923, "dx/dy at every goal, even on success (Nav2 stops anywhere within 15 cm): "
             "tape, pointer minus mark, dx along S heading, dy left.", fontsize=7.5)
    fig.text(0.03, 0.909, "Contact: which tower / wall, or 'pushed', 'stopped by hand'. Tower path: one row at the end; "
             "list every touched tower. Spare row: unplanned stop or retry.", fontsize=7.5)
    xs = [sum(WIDTHS[:i]) for i in range(len(WIDTHS) + 1)]
    for c, name in enumerate(COLS):
        ax.text((xs[c] + xs[c + 1]) / 2, 0.7, name, ha="center", va="center", fontsize=8, weight="bold")
    y = 1.4
    for title, cfg, run, rows in page_blocks:
        for i, (goal, mark) in enumerate(rows):
            for c in range(len(COLS)):
                shade = c == 0 and i > 0
                ax.add_patch(plt.Rectangle((xs[c], y), WIDTHS[c], 1, fc=SHADE if shade else "white",
                                           ec="0.5", lw=0.5))
            if i == 0:
                ax.text(xs[0] + 0.1, y + 0.5, title, va="center", fontsize=7, color="0.45")
                ax.text((xs[1] + xs[2]) / 2, y + 0.5, cfg, ha="center", va="center", fontsize=9)
                ax.text((xs[2] + xs[3]) / 2, y + 0.5, run, ha="center", va="center", fontsize=9)
            ax.text((xs[3] + xs[4]) / 2, y + 0.5, goal, ha="center", va="center", fontsize=9)
            ax.text((xs[4] + xs[5]) / 2, y + 0.5, mark, ha="center", va="center", fontsize=9, weight="bold")
            y += 1
        ax.plot([0, xs[-1]], [y, y], color="k", lw=1.5)
    pdf.savefig(fig); plt.close(fig)


def main():
    args = sys.argv[1:]
    out = args.pop(0) if args and args[0].endswith(".pdf") else os.path.join(HERE, "nav_sheet.pdf")
    goals = args if len(args) == 3 else None
    pages, cur, n = [], [], 0
    for b in blocks(goals):
        if n + len(b[3]) > PER_PAGE:
            pages.append(cur); cur, n = [], 0
        cur.append(b); n += len(b[3])
    pages.append(cur)
    with PdfPages(out) as pdf:
        for k, p in enumerate(pages, 1):
            draw_page(pdf, p, k)
    print(out)


if __name__ == "__main__":
    main()
