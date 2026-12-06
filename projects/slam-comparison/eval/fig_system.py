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
    """Top-down layout: sensors, EKF, three input lines, the four configurations, Nav2."""
    fs = 6.5
    fig, ax = plt.subplots(figsize=(3.5, 2.6))
    ax.set_xlim(0, 3.5); ax.set_ylim(0, 2.6); ax.axis('off')
    fig.subplots_adjust(0, 0, 1, 1)
    COL = {'odom': '0.2', 'lidar': 'tab:blue', 'cam': 'tab:green'}
    BUS = {'odom': 1.62, 'lidar': 1.47, 'cam': 1.32}
    # sensors
    for x0, t, ec in [(0.03, 'wheel speed\n+ steering', '0.25'), (0.9, 'IMU yaw\n(Madgwick)', '0.25'),
                      (1.77, '2D lidar\n10 Hz', COL['lidar']), (2.64, 'RGB-D camera\n24 Hz', COL['cam'])]:
        box(ax, x0, 2.2, 0.83, 0.37, t, fc='#eef3f8', ec=ec, fs=fs)
    box(ax, 0.03, 1.8, 1.7, 0.24, 'EKF (robot_localization)', fc='#f6f6f6', fs=fs)
    arrow(ax, (0.445, 2.2), (0.445, 2.04)); arrow(ax, (1.315, 2.2), (1.315, 2.04))
    ax.text(0.95, 1.665, 'odometry, 30 Hz', fontsize=5.5, ha='left', va='bottom', color=COL['odom'])
    # input lines
    X0, X1 = 0.445, 3.05
    ax.plot([0.88, 0.88], [1.8, BUS['odom']], color=COL['odom'], lw=0.9)
    ax.plot([X0, X1], [BUS['odom']] * 2, color=COL['odom'], lw=0.9)
    for k, xs in (('lidar', 1.85), ('cam', 2.72)):          # drops between the configuration columns
        ax.plot([xs, xs], [2.2, BUS[k]], color=COL[k], lw=0.9)
        ax.plot([X0, X1], [BUS[k]] * 2, color=COL[k], lw=0.9)
    # configurations
    cfg = [('A', 'slam_toolbox', 'scan matching', ('odom', 'lidar')),
           ('B', 'RTAB-Map', 'lidar ICP', ('odom', 'lidar')),
           ('C', 'RTAB-Map', 'visual\nodometry', ('odom', 'cam')),
           ('D', 'RTAB-Map', 'lidar ICP,\nRGB-D map', ('odom', 'lidar', 'cam'))]
    xs = [0.445, 1.315, 2.185, 3.055]
    for (name, pkg, how, ins), x in zip(cfg, xs):
        ax.plot([x, x], [1.12, BUS['odom']], color='0.7', lw=0.5, zorder=1)
        for k in ins:
            ax.plot(x, BUS[k], 'o', color=COL[k], ms=3.2, zorder=3)
        box(ax, x - 0.415, 0.66, 0.83, 0.46, f'{name}  {pkg}\n{how}',
            fc='#fff7e6' if name in 'BD' else 'white', fs=fs)
    # Nav2
    box(ax, 0.9, 0.04, 2.57, 0.42, 'Nav2, live on the robot\ncostmaps: lidar layer (+ depth layer for D)\nHybrid-A* planner, RPP controller',
        fc='#fff7e6', fs=fs)
    for x in (xs[1], xs[3]):
        arrow(ax, (x, 0.66), (x, 0.46))
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    fig.savefig(OUT, dpi=400)
    print(OUT)


if __name__ == '__main__':
    main()
