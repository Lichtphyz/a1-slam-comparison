"""Height-coloured views of the tower course (TW_2 top-down, TW_S1 camera frame).

Inputs (exported with rtabmap-export from the replay databases, --opt 2 = the saved optimized poses):
  ~/Projects/a1/data/eval/heightfig/<run>_<cfg>_cloud.ply   (decimation 2, voxel 1 cm, range <= 3 m)
  ~/Projects/a1/data/eval/heightfig/TW_S1_D_{rgb,depth}/<node>.{jpg,png}, <run>_D_camera_poses.txt
--paper: print-size F6 (full IEEE page width) -> ~/Projects/a1/data/eval/figs/f6_towers.png
Height = z in the RTAB-Map map frame (origin = base_footprint at the first pose, Reg/Force3DoF: floor at z ~ 0).
"""
import os, sys
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle
from matplotlib.collections import PolyCollection
from PIL import Image

EVAL = os.path.expanduser('~/Projects/a1/a1-robotics-ws/projects/slam-comparison/eval')
sys.path.insert(0, EVAL)
from map_measure import load_map, to_s_frame

DATA = os.path.expanduser('~/Projects/a1/data/eval')
HF = f'{DATA}/heightfig'
GT = f'{EVAL}/../ground_truth'
OUT = sys.argv[1] if len(sys.argv) > 1 and sys.argv[1] != '--paper' else HF
TW2, TWS1 = 'TW_2_20261204_1731', 'TW_S1_20261204_1720'
TILE, LIDAR_H = 0.361, 0.170
FLOOR = 0.02          # points below this are floor (shown grey)
HMAX = 0.30           # colour scale top
CEIL = 0.35           # costmap depth layer max_obstacle_height: higher points shown dark grey
CMAP = plt.get_cmap('viridis')


def read_ply(path):
    with open(path, 'rb') as f:
        n, props, cur = 0, [], None
        while True:
            line = f.readline().decode().strip()
            if line.startswith('element'):
                cur = line.split()[1]
                if cur == 'vertex':
                    n = int(line.split()[-1])
            elif line.startswith('property') and cur == 'vertex':
                props.append(line.split()[1:])
            if line == 'end_header':
                break
        dt = np.dtype([(p[1], {'float': '<f4', 'uchar': 'u1'}[p[0]]) for p in props])
        return np.frombuffer(f.read(n * dt.itemsize), dtype=dt, count=n)


def quat_to_R(qx, qy, qz, qw):
    return np.array([[1 - 2 * (qy * qy + qz * qz), 2 * (qx * qy - qz * qw), 2 * (qx * qz + qy * qw)],
                     [2 * (qx * qy + qz * qw), 1 - 2 * (qx * qx + qz * qz), 2 * (qy * qz - qx * qw)],
                     [2 * (qx * qz - qy * qw), 2 * (qy * qz + qx * qw), 1 - 2 * (qx * qx + qy * qy)]])


# ---- towers in S frame (same as tower_analysis.ipynb)
obj = pd.read_csv(f'{GT}/objects.csv')
towers = obj[obj.object.str.startswith('T')].copy()
towers['x_m'] = (towers.tile_fwd_min + towers.tile_fwd_max) / 2 * TILE
towers['y_m'] = -(towers.tile_right_min + towers.tile_right_max) / 2 * TILE
towers['half_m'] = (towers.tile_fwd_max - towers.tile_fwd_min) / 2 * TILE
towers = towers.set_index('object')

start = pd.read_csv(f'{DATA}/{TW2}/summary/metric_input.csv')
start = start[start.visit == 1].iloc[0]
PTR = float(start.pointer_ahead_m)
XL, YL = (-0.9, 1.2), (-0.2, 1.0)     # crop around the row, S frame


def first_pose(poses_txt):
    """Optimized pose of the first node (stamp x y z qx qy qz qw id) -> (x, y, yaw)."""
    p = pd.read_csv(poses_txt, sep=' ', comment='#', header=None,
                    names=['t', 'x', 'y', 'z', 'qx', 'qy', 'qz', 'qw', 'id']).sort_values('t').iloc[0]
    return p.x, p.y, np.arctan2(2 * (p.qw * p.qz + p.qx * p.qy), 1 - 2 * (p.qy ** 2 + p.qz ** 2))


CELL, MIN_PTS = 0.02, 3


def height_raster(ax, ply, base):
    """Top-down height grid: 2 cm cells, 90th-percentile height of the points in the cell (>= 3 points)."""
    v = read_ply(ply)
    xy = to_s_frame(np.column_stack([v['x'], v['y']]).astype(float), base, PTR)
    z = v['z'].astype(float)
    keep = (xy[:, 0] > XL[0]) & (xy[:, 0] < XL[1]) & (xy[:, 1] > YL[0]) & (xy[:, 1] < YL[1])
    df = pd.DataFrame({'i': np.floor((xy[keep, 0] - XL[0]) / CELL).astype(int),
                       'j': np.floor((xy[keep, 1] - YL[0]) / CELL).astype(int), 'z': z[keep]})
    g = df.groupby(['i', 'j']).z.agg(['size', lambda s: s.quantile(0.9)])
    g.columns = ['n', 'h']
    g = g[g.n >= MIN_PTS].reset_index()
    ni, nj = int(np.ceil((XL[1] - XL[0]) / CELL)), int(np.ceil((YL[1] - YL[0]) / CELL))
    img = np.ones((ni, nj, 3))
    col = CMAP(np.clip(g.h / HMAX, 0, 1))[:, :3]
    floor, high = (g.h < FLOOR).values, (g.h > CEIL).values
    col[floor] = 0.88; col[high] = 0.55
    img[g.i, g.j] = col
    ax.imshow(img, origin='lower', extent=[YL[0], YL[1], XL[0], XL[1]], interpolation='nearest')


def tower_boxes(ax):
    for name, t in towers.iterrows():
        h = t.half_m
        ax.add_patch(Rectangle((t.y_m - h, t.x_m - h), 2 * h, 2 * h, fc='none', ec='r', lw=1.0, zorder=4))
        ax.annotate(f'{name} {t.height_m * 100:.1f}', (t.y_m + h + 0.02, t.x_m), xytext=(0, 0),
                    textcoords='offset points', fontsize=7, color='r', va='center', ha='right', zorder=5)


def fig_topdown(c_db_dir, c_label):
    fig, axs = plt.subplots(1, 3, figsize=(15, 6.2), layout='compressed')
    pts, res = load_map(f'{DATA}/{TW2}/B1')
    base = (start['B1_x'], start['B1_y'], start['B1_yaw'])
    p = to_s_frame(pts, base, PTR)
    k = (p[:, 0] > XL[0]) & (p[:, 0] < XL[1]) & (p[:, 1] > YL[0]) & (p[:, 1] < YL[1])
    # each occupied cell as a filled res x res square: corners in the map frame, then into the S frame
    h = res / 2
    quads = [to_s_frame(c + np.array([[-h, -h], [h, -h], [h, h], [-h, h]]), base, PTR)[:, ::-1] for c in pts[k]]
    axs[0].add_collection(PolyCollection(quads, facecolor=CMAP(LIDAR_H / HMAX), edgecolor='none'))   # lidar-plane colour
    axs[0].set_title('B. RTAB lidar\noccupied cells (5 cm), coloured at lidar-plane height (17 cm)', fontsize=10)
    height_raster(axs[1], f'{HF}/{TW2}_D_near_cloud.ply', first_pose(f'{HF}/{TW2}_D_poses.txt'))
    axs[1].set_title('D. RTAB fused, full run\ndepth height grid (2 cm cells)', fontsize=10)
    height_raster(axs[2], f'{HF}/{TW2}_C_near_cloud.ply', first_pose(f'{HF}/{TW2}_C_near_poses.txt'))
    axs[2].set_title(f'C. RTAB RGB-D, {c_label}\ndepth height grid (2 cm cells)', fontsize=10)
    for ax in axs:
        tower_boxes(ax)
        ax.set_xlim(YL[1], YL[0]); ax.set_ylim(*XL); ax.set_aspect('equal'); ax.grid(alpha=0.3)
        ax.set_xlabel('y, left (m)')
    axs[0].set_ylabel('x, along S heading (m)')
    sm = plt.cm.ScalarMappable(cmap=CMAP, norm=plt.Normalize(0, HMAX))
    cb = fig.colorbar(sm, ax=axs[1:], pad=0.01, aspect=30, label='height above floor (m)')
    cb.ax.axhline(LIDAR_H, color='r', lw=2)
    cb.ax.text(-0.2, LIDAR_H, 'lidar\nplane', color='r', va='center', ha='right', fontsize=8, transform=cb.ax.get_yaxis_transform())
    fig.suptitle(f'{TW2}: tower row top-down, S frame. Red boxes = towers (label: height cm). Depth points within '
                 f'1.2 m of the camera only.\nCell colour = 90th-percentile height of its points (>= {MIN_PTS}); '
                 'light grey = floor (< 2 cm), dark grey = above 35 cm (costmap ceiling)', fontsize=10)
    fig.savefig(f'{OUT}/tower_height_topdown.png', dpi=130, bbox_inches='tight')
    plt.close(fig)


def camera_overlay(node=22):
    """Colour image, depth, inferred height per pixel and the dimmed height overlay for one TW_S1 D node."""
    rgb = np.asarray(Image.open(f'{HF}/TW_S1_D_rgb/{node}.jpg').convert('RGB')).astype(float) / 255
    depth = np.asarray(Image.open(f'{HF}/TW_S1_D_depth/{node}.png')).astype(float) / 1000.0   # mm -> m
    H, W = depth.shape
    fx, fy, cx, cy = 589.81, 589.609, 338.086, 238.065    # from the database's calibration (640 x 480)
    sx, sy = W / 640.0, H / 480.0
    cam = pd.read_csv(f'{HF}/{TWS1}_D_camera_poses.txt', sep=' ', comment='#', header=None,
                      names=['t', 'x', 'y', 'z', 'qx', 'qy', 'qz', 'qw', 'id']).set_index('id').loc[node]
    R = quat_to_R(cam.qx, cam.qy, cam.qz, cam.qw)
    u, v = np.meshgrid(np.arange(W), np.arange(H))
    Z = depth
    X = (u - cx * sx) * Z / (fx * sx)
    Y = (v - cy * sy) * Z / (fy * sy)
    P = np.stack([X, Y, Z], -1) @ R.T + [cam.x, cam.y, cam.z]
    hgt = P[..., 2]
    valid = (depth > 0.15) & (depth < 3.0)
    if rgb.shape[:2] != depth.shape:
        rgb = np.asarray(Image.fromarray((rgb * 255).astype(np.uint8)).resize((W, H))).astype(float) / 255
    over = rgb * 0.45 + 0.55 * rgb.mean(-1, keepdims=True)          # dim, desaturated base
    m = valid & (hgt >= FLOOR)
    col = CMAP(np.clip(hgt / HMAX, 0, 1))[..., :3]
    m &= hgt <= CEIL
    over[m] = 0.25 * over[m] + 0.75 * col[m]
    return rgb, depth, hgt, valid, over, v, H


def fig_camera(node=22):
    rgb, depth, hgt, valid, over, v, H = camera_overlay(node)
    fig, axs = plt.subplots(1, 3, figsize=(18, 4.6), layout='compressed')
    axs[0].imshow(rgb); axs[0].set_title(f'1. Colour image ({TWS1}, node {node})', fontsize=10)
    fig.colorbar(plt.cm.ScalarMappable(), ax=axs[0]).ax.set_visible(False)   # same panel size
    dimg = np.ma.masked_where(~valid, depth)
    dc = plt.get_cmap('turbo_r').copy(); dc.set_bad('0.15')
    im = axs[1].imshow(dimg, cmap=dc, vmin=0.15, vmax=3.0)
    axs[1].set_title('2. Depth image: distance from the camera\n(black = no depth return)', fontsize=10)
    fig.colorbar(im, ax=axs[1], label='distance (m)')
    axs[2].imshow(over)
    lv = valid & (np.abs(hgt - LIDAR_H) < 0.004)
    yy, xx = np.nonzero(lv)
    axs[2].scatter(xx, yy, s=0.3, color='r')
    axs[2].set_title('3. Inferred height above floor (depth + camera pose)\n'
                     'red = 17 cm lidar plane; floor, > 35 cm, no depth: grey', fontsize=10)
    for a in axs: a.axis('off')
    sm = plt.cm.ScalarMappable(cmap=CMAP, norm=plt.Normalize(0, HMAX))
    cb = fig.colorbar(sm, ax=axs[2], label='height above floor (m)')
    cb.ax.axhline(LIDAR_H, color='r', lw=2)
    fig.savefig(f'{OUT}/tower_height_camera.png', dpi=130, bbox_inches='tight')
    plt.close(fig)
    return hgt[valid & (hgt < FLOOR)].std(), np.median(hgt[valid & (depth < 1.0) & (v > H * 0.8)])


STRIPS = [('B (lidar)', f'{DATA}/{TW2}/B1', 'B1'), ('C (RGB-D)', f'{DATA}/{TW2}/C', 'C'),
          ('D (fused)', f'{DATA}/{TW2}/D', 'D'),
          ('D, no free-space clearing', f'{DATA}/exp_raytrace/{TW2}/D', 'D')]
SX, SY = (0.92, -0.55), (0.13, 0.60)     # strip crop, S frame: x left to right as the camera sees the row


def map_strip(ax, d, cfg, starts):
    pts, res = load_map(d)
    st = starts[d]
    base = (st[f'{cfg}_x'], st[f'{cfg}_y'], st[f'{cfg}_yaw'])
    p = to_s_frame(pts, base, PTR)
    k = (p[:, 0] < SX[0] + 0.1) & (p[:, 0] > SX[1] - 0.1) & (p[:, 1] > SY[0] - 0.1) & (p[:, 1] < SY[1] + 0.1)
    h = res / 2
    quads = [to_s_frame(c + np.array([[-h, -h], [h, -h], [h, h], [-h, h]]), base, PTR) for c in pts[k]]
    ax.add_collection(PolyCollection(quads, facecolor='k', edgecolor='none'))
    for name, t in towers.iterrows():
        hh = t.half_m
        ax.add_patch(Rectangle((t.x_m - hh, t.y_m - hh), 2 * hh, 2 * hh, fc='none', ec='r', lw=0.6, zorder=4))
    ax.set_xlim(*SX); ax.set_ylim(*SY); ax.set_aspect('equal')
    ax.tick_params(length=2, pad=1, labelsize=6)


def fig_f6_paper(node=22, out=None):
    """Print-size F6: robot's view of the row (colour, inferred height) left; map strips of the row right."""
    plt.rcParams.update({'font.size': 7})
    rgb, depth, hgt, valid, over, v, H = camera_overlay(node)
    starts = {}
    for _, d, _ in STRIPS:
        mi = pd.read_csv(os.path.join(os.path.dirname(d), 'summary', 'metric_input.csv'))
        starts[d] = mi[mi.visit == 1].iloc[0]
    fig = plt.figure(figsize=(7.16, 2.3), layout='compressed')
    left, right = fig.subfigures(1, 2, width_ratios=[1.3, 2.6], wspace=0.0)
    pa = left.subplots(2, 1)
    pa[0].imshow(rgb); pa[0].set_title("Robot's camera at the tower row", fontsize=7, pad=2)
    pa[1].imshow(over)
    lv = valid & (np.abs(hgt - LIDAR_H) < 0.004)
    yy, xx = np.nonzero(lv)
    pa[1].scatter(xx, yy, s=0.05, color='r', rasterized=True)
    pa[1].set_title('Height from its depth image', fontsize=7, pad=2)
    for a in pa: a.axis('off')
    sm = plt.cm.ScalarMappable(cmap=CMAP, norm=plt.Normalize(0, HMAX))
    cb = left.colorbar(sm, ax=pa, pad=0.02, aspect=22, shrink=0.85)
    cb.set_label('height above floor (m)', fontsize=6.5, labelpad=1)
    cb.ax.tick_params(labelsize=6, length=2)
    cb.ax.axhline(LIDAR_H, color='r', lw=1.2)
    axs = right.subplots(2, 2, sharex=True, sharey=True).ravel()
    for ax, (label, d, cfg) in zip(axs, STRIPS):
        map_strip(ax, d, cfg, starts)
        ax.set_title(label, fontsize=7, pad=9 if ax in axs[:2] else 2)
    for ax in axs[:2]:
        for name, t in towers.iterrows():
            ax.annotate(f'{t.height_m * 100:g}', (t.x_m, t.y_m + t.half_m), xytext=(0, 1.5),
                        textcoords='offset points', ha='center', va='bottom', fontsize=5.5, color='r')
    for ax in axs[2:]:
        ax.set_xlabel('x, along S heading (m)')
    for ax in axs[::2]:
        ax.set_ylabel('y, left (m)')
    out = out or f'{DATA}/figs/f6_towers.png'
    fig.savefig(out, dpi=400)
    plt.rcParams.update(plt.rcParamsDefault)
    print(out)


if __name__ == '__main__' and '--paper' in sys.argv:
    fig_f6_paper()
    sys.exit()

if __name__ == '__main__':
    fig_topdown(sys.argv[2] if len(sys.argv) > 2 else '', sys.argv[3] if len(sys.argv) > 3 else 'first 175 s (one lap)')
    print('floor height std / median near-floor', fig_camera())
    print('written to', OUT)
