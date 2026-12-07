#!/usr/bin/env python3
"""Figure F1: the robot, sensors and computer labelled (two photos: front three-quarter and rear).

    python fig_robot.py [--slides] [OUT.png]   (eval venv; photos in data/photos/robot_20261205, taken 2026-12-05)

Default: the paper version, drawn at its printed size (one IEEE column, 3.5 in) with short labels (details in
the caption). --slides: large version with longer labels, for slides and the blog.

Label targets are fractions of each photo (x right, y down), placed by eye; label boxes are axes fractions (y up).
"""
import os
import sys

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from PIL import Image, ImageOps

PHOTOS = os.path.expanduser('~/Projects/a1/data/photos/robot_20261205')
SLIDES = '--slides' in sys.argv
ARGS = [a for a in sys.argv[1:] if a != '--slides']
OUT = ARGS[0] if ARGS else os.path.expanduser(f'~/Projects/a1/data/eval/figs/f1_robot{"_slides" if SLIDES else ""}.png')
# short labels for the paper version (same order as PANELS)
SHORT = [['RPLIDAR C1 lidar', 'RGB-D camera', 'stop pointer'], ['Jetson Orin\nNano Super']]
SHORT_POS = [[(0.58, 0.95), (0.73, 0.83), (0.73, 0.10)], [(0.03, 0.62)]]
SHORT_TARGET = {'RGB-D camera': (0.755, 0.305)}   # paper version only: the arrow ends at the camera's edge, not across its face
# (photo, [(label, target (x, y) as photo fractions, text position as axes fractions)])
PANELS = [
    ('20261205_142211.jpg', [
        ('RPLIDAR C1 2D lidar\n10 Hz, scan plane 17 cm', (0.47, 0.11), (0.60, 0.93)),
        ('Nuwa-HP60C RGB-D camera\n24 Hz, tilted 8.5° down', (0.70, 0.37), (0.80, 0.68)),
        ('pointer for the stop\nreadings (front bumper)', (0.755, 0.80), (0.80, 0.12)),
    ]),
    ('20261205_142115.jpg', [
        ('Jetson Orin Nano Super\n(under the lidar)', (0.52, 0.385), (0.60, 0.90)),
    ]),
]


def main():
    size, font, lw = ((10, 4.0), 8.5, 1.3) if SLIDES else ((3.5, 1.42), 6.5, 0.8)
    fig, axs = plt.subplots(1, 2, figsize=size, width_ratios=[1, 1], layout='compressed')
    if not SLIDES:
        fig.get_layout_engine().set(w_pad=0.01, h_pad=0.01, wspace=0.02)
    for p, (ax, (f, labels)) in enumerate(zip(axs, PANELS)):
        if not SLIDES:
            labels = [(t, SHORT_TARGET.get(t, tgt), pos) for t, (_, tgt, _), pos in zip(SHORT[p], labels, SHORT_POS[p])]
        im = ImageOps.exif_transpose(Image.open(os.path.join(PHOTOS, f)))
        im.thumbnail((1400, 1400))
        ax.imshow(im)
        ax.axis('off')
        for text, (tx, ty), (lx, ly) in labels:
            ax.annotate(text, (tx * im.width, ty * im.height), xytext=(lx, ly), textcoords='axes fraction',
                        fontsize=font, ha='left', va='center', annotation_clip=False,
                        bbox=dict(fc='white', ec='0.3', lw=0.4, alpha=0.92, pad=0.2 if not SLIDES else 0.3),
                        arrowprops=dict(arrowstyle='-|>', color='tab:red', lw=lw, shrinkB=1,
                                        mutation_scale=6 if not SLIDES else 10))
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    fig.savefig(OUT, dpi=200 if SLIDES else 400)
    print(OUT)


if __name__ == '__main__':
    main()
