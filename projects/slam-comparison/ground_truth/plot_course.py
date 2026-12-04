#!/usr/bin/env python3
"""Plot the course marks from marks.csv on the tile grid (draft of figure F3).

Drawn in tile units as surveyed: x = tiles right of S's heading, y = tiles along it.
Objects (obstacle) come from objects.csv, corners by eye; route arrows are schematic.

Usage: python3 plot_course.py [out.png]   (default: course.png next to this script)
"""
import csv
import os
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyArrowPatch, Rectangle

HERE = os.path.dirname(os.path.abspath(__file__))
TILE = 0.361  # m, see setup.csv

with open(os.path.join(HERE, "marks.csv")) as f:
    m = {r["mark"]: (float(r["tile_right"]), float(r["tile_fwd"])) for r in csv.DictReader(f)}

fig, ax = plt.subplots(figsize=(10, 6.5))
for i in range(-5, 12):
    ax.axvline(i, color="0.88", lw=0.6, zorder=0)
for j in range(-6, 7):
    ax.axhline(j, color="0.88", lw=0.6, zorder=0)
with open(os.path.join(HERE, "objects.csv")) as f:
    for o in csv.DictReader(f):
        x0, x1 = float(o["tile_right_min"]), float(o["tile_right_max"])
        y0, y1 = float(o["tile_fwd_min"]), float(o["tile_fwd_max"])
        ax.add_patch(Rectangle((x0, y0), x1 - x0, y1 - y0, fc="0.45", alpha=0.5, ls="--", ec="k", zorder=1))
        ax.text((x0 + x1) / 2, (y0 + y1) / 2, o["object"], ha="center", va="center", fontsize=7,
                color="w", rotation=90)


def path(pts, c, lab, off):
    xs = [m[p][0] + off for p in pts]
    ys = [m[p][1] + off for p in pts]
    for k in range(len(pts) - 1):
        ax.add_patch(FancyArrowPatch((xs[k], ys[k]), (xs[k + 1], ys[k + 1]), arrowstyle="-|>",
                                     mutation_scale=12, color=c, lw=1.3,
                                     connectionstyle="arc3,rad=0.25", zorder=2))
    ax.plot([], [], color=c, label=lab)


path(["S", "W1", "W2", "W3", "S"], "tab:blue", "R-A: S→W1→W2→W3→S", 0)
path(["S", "H1", "H2"], "tab:orange", "R-B out: S→(right turn)→H1→H2", 0.12)
path(["H2", "H1", "W1", "W2", "W3", "S"], "tab:green", "R-B back: 3-pt turn at H2 →H1→W1→W2→W3→S", -0.12)
for k, (x, y) in m.items():
    ax.add_patch(Rectangle((x - 0.11, y - 0.11), 0.22, 0.22, fc="w", ec="tab:blue", lw=1.5, zorder=3))
    ax.plot(x, y, "k+", ms=8, zorder=4)
    ax.text(x + 0.2, y + 0.2, f"{k} ({x:g},{y:g})\n[{x * TILE:.3f}, {y * TILE:.3f}] m", fontsize=7, zorder=5)
ax.annotate("", xy=(0, 0.9), xytext=(0, 0.15), arrowprops=dict(arrowstyle="-|>", color="r", lw=2))
ax.text(0.1, 0.6, "S heading", color="r", fontsize=7)
xs = [p[0] for p in m.values()]
ax.set_xlim(min(xs) - 2, max(xs) + 2)
ax.set_ylim(-5.5, 6)
ax.set_aspect("equal")
ax.set_xlabel(f"tiles right of S heading   (1 tile = {TILE} m)")
ax.set_ylabel("tiles along S heading")
ax.set_title("Course marks on the tile grid (obstacle corners approximate)")
ax.legend(loc="lower right", fontsize=7)
fig.tight_layout()
out = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "course.png")
fig.savefig(out, dpi=110)
print(out)
