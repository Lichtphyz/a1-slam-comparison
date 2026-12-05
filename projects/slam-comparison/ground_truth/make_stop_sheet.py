#!/usr/bin/env python3
"""Printable stop sheet (US Letter landscape) matching the columns of stops.csv.

One block per take with stop numbers and marks pre-filled; the Bag ID is written once per
block. Shaded cells are normally left empty (dx/dy only when outside the 2 cm ring; tyre gaps
only at the final S). Blank rows at the end of each block are for unplanned stops.

Usage: python3 make_stop_sheet.py [out.pdf] [TITLE=ROUTE ...]
  default: stop_sheet.pdf next to this script, R-A and R-B x3
  e.g.  make_stop_sheet.py ft.pdf "FT_P proportional=R-A" "FT_H1 high half=R-A"
"""
import os
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.backends.backend_pdf import PdfPages

HERE = os.path.dirname(os.path.abspath(__file__))
ROUTES = {
    "R-A": ["S", "W1", "W2", "W3", "S"],
    "R-B": ["S", "H1", "H2", "H1", "W1", "W2", "W3", "S"],
    # tower loop: lap 1 counter-clockwise (as R-A) to S; 3-point turn in the open area past W1;
    # lap 2 clockwise (W3, W2, W1); back down the S lane, turn past W3 and park on S facing forward
    "TW": ["S", "W1", "W2", "W3", "S", "W3", "W2", "W1", "S"],
}
TAKES = 3
SPARE = 1  # blank rows per block for unplanned stops
COLS = ["Bag ID", "Stop", "Mark", "Ring\n(1/2/3)", "dx cm", "dy cm", "Tyre front\nmm", "Tyre rear\nmm", "Notes"]
WIDTHS = [3.2, 0.9, 0.9, 1.1, 1.0, 1.0, 1.3, 1.3, 5.6]  # relative
SHADE = "0.88"
PER_PAGE = 30  # rows


def blocks(spec=None):
    """spec: list of (title, route); default: every route in ROUTES x TAKES."""
    spec = spec or [(f"{route} take {take}", route) for route in ROUTES for take in range(1, TAKES + 1)]
    for title, route in spec:
        rows = [(str(i + 1), m) for i, m in enumerate(ROUTES[route])] + [("", "")] * SPARE
        yield title, rows


def draw_page(pdf, page_blocks, page_no):
    fig = plt.figure(figsize=(11, 8.5))
    ax = fig.add_axes([0.03, 0.03, 0.94, 0.90])
    ax.set_xlim(0, sum(WIDTHS)); ax.set_ylim(0, PER_PAGE + 1.4); ax.invert_yaxis(); ax.axis("off")
    fig.text(0.03, 0.955, f"Stop sheet → ground_truth/stops.csv   (page {page_no})", fontsize=12, weight="bold")
    fig.text(0.03, 0.935, "Ring = pin inside 1/2/3 cm ring; dx/dy only outside 2 cm. Final S: dx/dy precisely + tyre gaps "
             "(one side; + = gap, − = tyre over tape). Unplanned stop (e.g. long cusp): use a blank row, mark '-'.",
             fontsize=7.5)
    xs = [sum(WIDTHS[:i]) for i in range(len(WIDTHS) + 1)]
    for c, name in enumerate(COLS):
        ax.text((xs[c] + xs[c + 1]) / 2, 0.7, name, ha="center", va="center", fontsize=8, weight="bold")
    y = 1.4
    for title, rows in page_blocks:
        last_s = max(i for i, (_, m) in enumerate(rows) if m == "S")
        for i, (stop, mark) in enumerate(rows):
            for c in range(len(COLS)):
                shade = (c in (4, 5, 6, 7) and i != last_s) or (c == 0 and i > 0)
                ax.add_patch(plt.Rectangle((xs[c], y), WIDTHS[c], 1, fc=SHADE if shade else "white",
                                           ec="0.5", lw=0.5))
            if i == 0:
                ax.text(xs[0] + 0.1, y + 0.5, title, va="center", fontsize=7, color="0.45")
            ax.text((xs[1] + xs[2]) / 2, y + 0.5, stop, ha="center", va="center", fontsize=9)
            ax.text((xs[2] + xs[3]) / 2, y + 0.5, mark, ha="center", va="center", fontsize=9, weight="bold")
            y += 1
        ax.plot([0, xs[-1]], [y, y], color="k", lw=1.5)
    pdf.savefig(fig); plt.close(fig)


def main():
    out = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "stop_sheet.pdf")
    spec = [tuple(a.rsplit("=", 1)) for a in sys.argv[2:]] or None
    pages, cur, n = [], [], 0
    for b in blocks(spec):
        if n + len(b[1]) > PER_PAGE:
            pages.append(cur); cur, n = [], 0
        cur.append(b); n += len(b[1])
    pages.append(cur)
    with PdfPages(out) as pdf:
        for k, p in enumerate(pages, 1):
            draw_page(pdf, p, k)
    print(out)


if __name__ == "__main__":
    main()
