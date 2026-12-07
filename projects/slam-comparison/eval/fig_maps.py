#!/usr/bin/env python3
"""Paper figures F3 (course) and F4/F5 (maps A-D with their trajectories), print size (IEEE, 7 pt).

    python fig_maps.py            (eval venv)  -> ~/Projects/a1/data/eval/figs/f3_course.png, f4_maps.png

Both are drawn in the S frame (x = along S's heading, up the page; y = left), each from one R-B take
(F3: RB_1, F4: RB_3):
  F3: B's map of that take as the backdrop, the marks, the loop obstacle, and the route R-B as D drove it;
      inset: photo of the robot parked on S (12-03).
  F4: each configuration's final map, with its own estimate of the pointer's path and the marks. C's panel
      is zoomed out to hold its whole path (C loses track on every R-B take).
Maps and paths go into the S frame with each configuration's own pose at the first stop on S
(summary/metric_input.csv, visit 1), the same anchoring as the waypoint error. The pointer sits
pointer_ahead_m in front of base_footprint.
"""
import csv
import math
import os
import sys

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.colors import ListedColormap
from matplotlib.patches import Rectangle
from PIL import Image, ImageOps

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from map_measure import GT, read_csv, to_s_frame  # noqa: E402
from summarize import read_pgm  # noqa: E402

DATA = os.path.expanduser('~/Projects/a1/data/eval')
OUTD = os.path.join(DATA, 'figs')
BAG_COURSE = 'RB_1_20261204_1100'   # F3 backdrop
BAG_MAPS = 'RB_3_20261204_1121'     # F4: C's room is recognizable and its tracking losses visible (user, 12-05)
BAG = BAG_COURSE
TILE = 0.361
PHOTO = os.path.expanduser('~/Projects/a1/data/photos/phone_doc_1/20261203_213422.jpg')
PHOTO_CROP = (0.08, 0.04, 0.86, 0.66)      # kept part of the photo (left, top, right, bottom; fractions)
PHOTO_BOX = (-0.92, -1.98, -3.75, 0.26)    # where it goes (y left, x bottom, y right, x top; S frame, the unmapped corner)
PHOTO_MARKS = {'S': (0.71, 0.60)}   # label positions, fractions of the full photo
CFGS = [('A', 'A (slam_toolbox)'), ('B1', 'B (RTAB-Map lidar)'), ('C', 'C (RTAB-Map RGB-D)'), ('D', 'D (fused)')]
YL, XL = (2.25, -3.85), (-2.65, 2.55)      # S frame view: y (left) on the horizontal, reversed; x up
MAPC = ListedColormap(['white', '0.86', 'black'])
PATHC = 'tab:blue'
MARKC = 'tab:red'


def start_pose(cfg):
    st = read_csv(os.path.join(DATA, BAG, 'summary', 'metric_input.csv'))[0]
    return [float(st[f'{cfg}_{a}']) for a in ('x', 'y', 'yaw')], float(st['pointer_ahead_m'])


def map_raster(ax, cfg, base, ptr):
    """Whole trinary map (free / unknown / occupied) as a mesh in the S frame."""
    d = os.path.join(DATA, BAG, cfg)
    meta = {}
    with open(os.path.join(d, 'map.yaml')) as f:
        for line in f:
            if ':' in line:
                k, v = line.split(':', 1)
                meta[k.strip()] = v.strip()
    res = float(meta['resolution'])
    ox, oy, _ = [float(v) for v in meta['origin'].strip('[]').split(',')]
    img = read_pgm(os.path.join(d, meta.get('image', 'map.pgm')))
    h, w = img.shape
    cls = np.where(img < 50, 2, np.where(img > 250, 0, 1))
    jj, ii = np.meshgrid(np.arange(w + 1), np.arange(h + 1))
    mx, my = ox + jj * res, oy + (h - ii) * res              # pgm row 0 = top = largest y
    s = to_s_frame(np.column_stack([mx.ravel(), my.ravel()]), base, ptr)
    X, Y = s[:, 0].reshape(mx.shape), s[:, 1].reshape(mx.shape)
    ax.pcolormesh(Y, X, cls, cmap=MAPC, vmin=-0.5, vmax=2.5, shading='flat', rasterized=True)


def pointer_path(cfg, base, ptr):
    with open(os.path.join(DATA, BAG, cfg, 'traj.csv')) as f:
        r = list(csv.DictReader(f))
    x = np.array([float(a['map_x']) for a in r]); y = np.array([float(a['map_y']) for a in r])
    yaw = np.array([float(a['map_yaw']) for a in r])
    return to_s_frame(np.column_stack([x + ptr * np.cos(yaw), y + ptr * np.sin(yaw)]), base, ptr)


def marks(ax, ms=5, fs=6.5, labels=True):
    for m in read_csv(os.path.join(GT, 'marks.csv')):
        x, y = float(m['x_m']), float(m['y_m'])
        ax.plot(y, x, '+', color=MARKC, ms=ms, mew=1.0, zorder=5)
        if labels:
            ax.annotate(m['mark'], (y, x), xytext=(2.5, 2.5), textcoords='offset points', color=MARKC,
                        fontsize=fs, weight='bold', zorder=6)


def frame(ax, yl=YL, xl=XL):
    ax.set_facecolor('0.86')                                   # outside the map raster = unknown
    ax.set_xlim(*yl); ax.set_ylim(*xl); ax.set_aspect('equal')
    ax.tick_params(length=2, pad=1, labelsize=6)


def photo_inset(ax):
    im = ImageOps.exif_transpose(Image.open(PHOTO)).convert('RGB')
    l, t, r, b = PHOTO_CROP
    im = im.crop((round(l * im.width), round(t * im.height), round(r * im.width), round(b * im.height)))
    im.thumbnail((1000, 1000))
    y0, x0, y1, x1 = PHOTO_BOX
    w, h = YL[1] - YL[0], XL[1] - XL[0]                        # axes fractions (the horizontal axis is reversed)
    ia = ax.inset_axes([(y0 - YL[0]) / w, (x0 - XL[0]) / h, (y1 - y0) / w, (x1 - x0) / h], zorder=7)
    ia.imshow(im, aspect='auto'); ia.set_xticks([]); ia.set_yticks([])
    for m, (u, v) in PHOTO_MARKS.items():
        ia.text((u - l) / (r - l), 1 - (v - t) / (b - t), m, transform=ia.transAxes, color=MARKC, fontsize=6.5,
                weight='bold', ha='center', va='bottom',
                bbox=dict(fc='white', ec='none', alpha=0.7, pad=0.6))


def fig_course():
    base, ptr = start_pose('B1')
    fig, ax = plt.subplots(figsize=(3.5, 3.05), layout='compressed')
    map_raster(ax, 'B1', base, ptr)
    for k in range(-12, 12):                                   # floor-tile grid
        ax.axvline(k * TILE, color='0.6', lw=0.25, zorder=1)
        ax.axhline(k * TILE, color='0.6', lw=0.25, zorder=1)
    o = [r for r in read_csv(os.path.join(GT, 'objects.csv')) if r['object'] == 'obstacle'][0]
    y0, y1 = sorted((-float(o['tile_right_min']) * TILE, -float(o['tile_right_max']) * TILE))
    x0, x1 = float(o['tile_fwd_min']) * TILE, float(o['tile_fwd_max']) * TILE
    ax.add_patch(Rectangle((y0, x0), y1 - y0, x1 - x0, fc='0.55', ec='k', lw=0.6, zorder=3,
                           label='loop obstacle (0.45 m high)'))
    p = pointer_path('D', *start_pose('D'))
    ax.plot(p[:, 1], p[:, 0], color=PATHC, lw=0.6, zorder=4, label='route R-B, as driven (D)')
    marks(ax)
    ax.annotate('', (0, 0.42), (0, 0.04), arrowprops=dict(arrowstyle='->', color=MARKC, lw=1.0), zorder=6)
    ax.text(1.05, -2.2, 'room', fontsize=6.5, ha='center', style='italic')
    ax.text(-2.15, 2.05, 'hallway', fontsize=6.5, ha='center', style='italic')
    frame(ax)
    ax.set_xlabel('y, left of S heading (m)', fontsize=7); ax.set_ylabel('x, along S heading (m)', fontsize=7)
    photo_inset(ax)
    ax.legend(loc='lower right', fontsize=5.5, framealpha=0.9, borderpad=0.3, handlelength=1.5)
    out = os.path.join(OUTD, 'f3_course.png')
    fig.savefig(out, dpi=400); plt.close(fig)
    print(out)


def fig_maps():
    fig, axs = plt.subplots(1, 4, figsize=(7.16, 1.7), layout='compressed')
    for ax, (cfg, title) in zip(axs, CFGS):
        base, ptr = start_pose(cfg)
        map_raster(ax, cfg, base, ptr)
        p = pointer_path(cfg, base, ptr)
        ax.plot(p[:, 1], p[:, 0], color=PATHC, lw=0.5, zorder=4)
        marks(ax, ms=4, fs=5.5, labels=ax is axs[0])
        if cfg == 'C':
            m = 0.4
            yl = (max(YL[0], p[:, 1].max() + m), min(YL[1], p[:, 1].min() - m))
            xl = (min(XL[0], p[:, 0].min() - m), max(XL[1], p[:, 0].max() + m))
            frame(ax, yl, xl)
            title += ', zoomed out'
        else:
            frame(ax)
        ax.set_title(title, fontsize=7, pad=2)
        ax.set_xlabel('y, left (m)', fontsize=6.5, labelpad=1)
    axs[0].set_ylabel('x, along S heading (m)', fontsize=6.5, labelpad=1)
    out = os.path.join(OUTD, 'f4_maps.png')
    fig.savefig(out, dpi=400); plt.close(fig)
    print(out)


if __name__ == '__main__':
    plt.rcParams.update({'font.size': 7})
    os.makedirs(OUTD, exist_ok=True)
    BAG = BAG_COURSE
    fig_course()
    BAG = BAG_MAPS
    fig_maps()
