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
    fig, ax = plt.subplots(figsize=(3.5, 2.0))
    ax.set_xlim(0, 12); ax.set_ylim(0.1, 6.5); ax.axis('off')
    fig.subplots_adjust(0, 0, 1, 1)
    ys = [4.75, 3.55, 2.3, 1.05]                   # configuration rows A-D
    sens = {'wheel': (5.75, 'wheel speed\n+ steering'), 'imu': (4.6, 'IMU yaw\n(Madgwick)'),
            'lidar': (2.95, '2D lidar\n10 Hz'), 'cam': (1.65, 'RGB-D camera\n24 Hz')}
    for k, (y, t) in sens.items():
        box(ax, 0.03, y - 0.45, 2.07, 0.9, t, fc='#eef3f8', fs=5.5)
    box(ax, 2.45, 4.4, 1.4, 1.75, 'EKF\nrobot_\nlocalization', fc='#f6f6f6', fs=5.5)
    arrow(ax, (2.1, 5.75), (2.45, 5.75)); arrow(ax, (2.1, 4.6), (2.45, 4.75))
    BUS = {'odom': 4.35, 'lidar': 4.8, 'cam': 5.25}
    ax.plot([3.85, BUS['odom']], [5.3, 5.3], color='0.25', lw=0.8)
    ax.text(4.05, 5.42, 'wheel/IMU odometry, 30 Hz', ha='left', va='bottom', fontsize=5)
    ax.plot([BUS['odom']] * 2, [ys[-1], 5.3], color='0.25', lw=0.8)
    for k, y in (('lidar', 2.95), ('cam', 1.65)):
        ax.plot([2.1, BUS[k]], [y, y], color='0.25', lw=0.8)
        ax.plot([BUS[k]] * 2, [ys[-1], ys[0]], color='0.25', lw=0.8)
    ax.text(3.2, 3.02, 'scans', ha='center', va='bottom', fontsize=5)
    ax.text(3.2, 1.72, 'RGB + depth', ha='center', va='bottom', fontsize=5)
    cfg = [('A', 'slam_toolbox', 'scan matching', ('odom', 'lidar')),
           ('B', 'RTAB-Map', 'lidar ICP', ('odom', 'lidar')),
           ('C', 'RTAB-Map', 'RGB-D visual odometry', ('odom', 'cam')),
           ('D', 'RTAB-Map', 'lidar ICP; lidar + RGB-D map', ('odom', 'lidar', 'cam'))]
    for (name, pkg, how, ins), y in zip(cfg, ys):
        ax.plot([BUS['odom'], 5.6], [y, y], color='0.6', lw=0.5, zorder=1)
        for k in ins:
            ax.plot(BUS[k], y, 'o', color='0.15', ms=2.4, zorder=3)
        box(ax, 5.6, y - 0.45, 3.95, 0.9, f'{name}  {pkg}\n{how}', fs=5.5, ha='left',
            fc='#fff7e6' if name in 'BD' else 'white')
    box(ax, 9.95, 0.6, 2.0, 4.6, 'Nav2\n(on the robot,\nB and D)\n\ncostmaps:\nlidar layer\n+ depth layer\n(D only)\n\nHybrid-A*\nplanner,\nRPP controller',
        fc='#fff7e6', fs=5)
    for y in (ys[1], ys[3]):
        arrow(ax, (9.55, y), (9.95, y))
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    fig.savefig(OUT, dpi=400)
    print(OUT)


if __name__ == '__main__':
    main()
