#!/usr/bin/env python3
"""Paper figure F2: system diagram (sensors -> EKF -> configurations A-D -> map/pose -> Nav2), one column.

    python fig_system.py      (eval venv) -> ~/Projects/a1/data/eval/figs/f2_system.png

Drawn as a bus: three vertical lines (wheel/IMU odometry, lidar scans, RGB-D images) feed the four
configurations; a dot marks each input a configuration uses (Table I of the paper). Each configuration gives a map
and a pose; B and D also drive Nav2 on the robot.
"""
import os

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch

OUT = os.path.expanduser('~/Projects/a1/data/eval/figs/f2_system.png')
FS = 6.5


def box(ax, x0, y0, w, h, text, fc='white', ec='0.25', fs=FS, bold=False, ha='center'):
    ax.add_patch(FancyBboxPatch((x0, y0), w, h, boxstyle='round,pad=0.02,rounding_size=0.08', fc=fc, ec=ec, lw=0.7))
    tx = x0 + w / 2 if ha == 'center' else x0 + 0.1
    ax.text(tx, y0 + h / 2, text, ha=ha, va='center', fontsize=fs, weight='bold' if bold else 'normal',
            linespacing=1.15)


def arrow(ax, p, q, color='0.25'):
    ax.annotate('', q, p, arrowprops=dict(arrowstyle='-|>', color=color, lw=0.7, mutation_scale=6,
                                          shrinkA=0, shrinkB=0))


def main():
    """Left-to-right layout: sensors, EKF, three colour-coded input lines, configurations A-D, Nav2."""
    fs = 6
    COL = {'odom': '0.2', 'lidar': 'tab:red', 'cam': 'tab:green'}   # red = lidar, as in the other figures
    fig, ax = plt.subplots(figsize=(3.5, 2.25))
    ax.set_xlim(0, 12); ax.set_ylim(0.15, 6.6); ax.axis('off')
    fig.subplots_adjust(0, 0, 1, 1)
    ys = [4.85, 3.6, 2.3, 1.05]                    # configuration rows A-D
    sens = [('wheel', 5.95, 'wheel speed\n+ steering', '0.25'), ('imu', 4.75, 'IMU yaw\n(Madgwick)', '0.25'),
            ('lidar', 2.95, '2D lidar\n10 Hz', COL['lidar']), ('cam', 1.65, 'RGB-D\ncamera\n24 Hz', COL['cam'])]
    for k, y, t, ec in sens:
        box(ax, 0.03, y - 0.5, 2.1, 1.0, t, fc='#eef3f8', ec=ec, fs=fs)
    box(ax, 2.5, 4.45, 1.4, 1.85, 'EKF', fc='#f6f6f6', fs=6.5)
    arrow(ax, (2.13, 5.95), (2.5, 5.95)); arrow(ax, (2.13, 4.75), (2.5, 4.9))
    BUS = {'odom': 4.35, 'lidar': 4.8, 'cam': 5.25}
    ax.plot([3.9, BUS['odom']], [5.4, 5.4], color=COL['odom'], lw=0.9)
    ax.text(4.1, 5.52, 'odometry, 30 Hz', ha='left', va='bottom', fontsize=5.5, color=COL['odom'])
    ax.plot([BUS['odom']] * 2, [ys[-1], 5.4], color=COL['odom'], lw=0.9)
    for k, y in (('lidar', 2.95), ('cam', 1.65)):
        ax.plot([2.13, BUS[k]], [y, y], color=COL[k], lw=0.9)
        ax.plot([BUS[k]] * 2, [ys[-1], ys[0]], color=COL[k], lw=0.9)
    cfg = [('A', 'slam_toolbox', 'scan matching', ('odom', 'lidar')),
           ('B', 'RTAB-Map', 'lidar ICP', ('odom', 'lidar')),
           ('C', 'RTAB-Map', 'RGB-D visual odometry', ('odom', 'cam')),
           ('D', 'RTAB-Map', 'lidar ICP, RGB-D map', ('odom', 'lidar', 'cam'))]
    for (name, pkg, how, ins), y in zip(cfg, ys):
        ax.plot([BUS['odom'], 5.7], [y, y], color='0.7', lw=0.5, zorder=1)
        for k in ins:
            ax.plot(BUS[k], y, 'o', color=COL[k], ms=3.0, zorder=3)
        box(ax, 5.7, y - 0.5, 3.85, 1.0, f'{name}  {pkg}\n{how}', fs=fs, ha='left',
            fc='#fff7e6' if name in 'BD' else 'white')
    box(ax, 9.95, 0.55, 2.02, 4.8, 'Nav2,\nlive on\nthe robot\n\ncostmaps:\nlidar layer\n(+ depth\nlayer for D)\n\nHybrid-A*\nplanner,\nRPP\ncontroller',
        fc='#fff7e6', fs=5.5)
    for y in (ys[1], ys[3]):
        arrow(ax, (9.55, y), (9.95, y))
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    fig.savefig(OUT, dpi=400)
    print(OUT)


if __name__ == '__main__':
    main()
