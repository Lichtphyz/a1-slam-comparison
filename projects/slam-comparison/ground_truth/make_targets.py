#!/usr/bin/env python3
"""Printable waypoint targets (US Letter, print at 100% / "actual size").

Each target is 8 x 8 cm: 1 cm grid, rings at 1/2/3 cm, a +x arrow
(tape it pointing along S's heading, i.e. north in the course diagram, so offsets are read
in S's frame) and the mark's label. Four per page with cut lines; a 10 cm scale bar on each
page to check the printer didn't scale it.

Usage: python3 make_targets.py [out.pdf] [labels...]
"""
import sys
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.backends.backend_pdf import PdfPages
from matplotlib.patches import Circle, FancyArrow

CM = 1 / 2.54  # inch per cm
PAGE_W, PAGE_H = 21.59, 27.94  # cm, US Letter
SIZE = 8.0  # target edge, cm (wheels sit ~10 cm either side of the pointer)


def draw_target(ax, x0, y0, label):
    cx, cy = x0 + SIZE / 2, y0 + SIZE / 2
    for i in range(int(SIZE) + 1):
        lw, col = 0.3, "0.6"
        ax.plot([x0 + i, x0 + i], [y0, y0 + SIZE], lw=lw, color=col)
        ax.plot([x0, x0 + SIZE], [y0 + i, y0 + i], lw=lw, color=col)
    for r in (1, 2, 3):
        ax.add_patch(Circle((cx, cy), r, fill=False, lw=0.8 if r != 2 else 1.4, color="tab:red"))
    ax.plot([cx - SIZE / 2, cx + SIZE / 2], [cy, cy], lw=1.4, color="k")
    ax.plot([cx, cx], [cy - SIZE / 2, cy + SIZE / 2], lw=1.4, color="k")
    ax.add_patch(Circle((cx, cy), 0.12, color="k"))
    ax.add_patch(FancyArrow(cx, cy + 2.4, 0, 1.0, width=0.12, head_width=0.5, head_length=0.4, color="tab:blue"))
    ax.text(cx + 0.4, cy + 3.3, "+x (S heading)", fontsize=6, color="tab:blue", va="center")
    ax.text(cx - 3.8, cy + 0.3, "+y", fontsize=6, color="tab:blue")
    ax.text(x0 + 0.3, y0 + 0.3, label, fontsize=16, weight="bold", ha="left", va="bottom",
            bbox=dict(fc="white", ec="none", pad=1))
    for d in (-3, -2, -1, 1, 2, 3):
        ax.text(cx + d, cy - 0.45, f"{abs(d)}", fontsize=4, ha="center", color="0.3")
        ax.text(cx + 0.2, cy + d, f"{abs(d)}", fontsize=4, va="center", color="0.3")
    # cut line 0.6 cm around the target
    ax.add_patch(plt.Rectangle((x0 - 0.6, y0 - 0.6), SIZE + 1.2, SIZE + 1.2, fill=False, lw=0.5, ls="--", color="0.5"))


def page(pdf, labels):
    fig = plt.figure(figsize=(PAGE_W * CM, PAGE_H * CM))
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set_xlim(0, PAGE_W); ax.set_ylim(0, PAGE_H); ax.axis("off")
    slots = [(2.0, 16.0), (11.6, 16.0), (2.0, 4.5), (11.6, 4.5)]
    for (x, y), lab in zip(slots, labels):
        draw_target(ax, x, y, lab)
    ax.plot([5.79, 15.79], [1.0, 1.0], lw=2, color="k")
    for t in (5.79, 15.79):
        ax.plot([t, t], [0.7, 1.3], lw=2, color="k")
    ax.text(10.79, 1.4, "scale check: this bar must measure 10.0 cm (print at 100%)", ha="center", fontsize=7)
    pdf.savefig(fig); plt.close(fig)


def main():
    out = sys.argv[1] if len(sys.argv) > 1 else "waypoint_targets.pdf"
    labels = sys.argv[2:] or ["S", "W1", "W2", "W3", "H1", "H2", "", ""]
    with PdfPages(out) as pdf:
        for i in range(0, len(labels), 4):
            page(pdf, labels[i:i + 4])
    print(out)


if __name__ == "__main__":
    main()
