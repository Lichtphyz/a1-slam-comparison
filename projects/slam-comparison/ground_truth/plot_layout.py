#!/usr/bin/env python3
"""Approximate room layout around the course (walls, furniture, doors), simple and detailed.

Layout is APPROXIMATE (+/- 0.5 tile), placed from the 2026-12-03 course photos using the marks
as references, then corrected by hand (single top wall, hallway 1.4 m wall to wall). Good for
diagrams; not ground truth. Marks and the obstacle come from marks.csv / objects.csv.
Tiles: x = right of S heading, y = along it; 1 tile = 0.361 m.

Usage: python3 plot_layout.py [out.png]   (default: course_layout.png next to this script)
"""
import csv
import os
import sys
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle
HERE = os.path.dirname(os.path.abspath(__file__))
T = 0.361
with open(os.path.join(HERE, "marks.csv")) as f:
    m = {r["mark"]: (float(r["tile_right"]), float(r["tile_fwd"])) for r in csv.DictReader(f)}
with open(os.path.join(HERE, "objects.csv")) as f:
    o = next(csv.DictReader(f))
    obst = (float(o["tile_right_min"]), float(o["tile_fwd_min"]), float(o["tile_right_max"]), float(o["tile_fwd_max"]))
# approximate layout (tiles)
TOP=6.3; HW=1.4/T  # single top wall; hallway 1.4 m wall to wall
HY0=TOP-HW
OPEN=[("laundry room (open floor)",-3.8,-6.3,1.2,TOP),("hallway (wall to wall, 1.4 m)",1.2,HY0,10.0,TOP)]
WALLS=[(-5.5,-6.6,-5.5,TOP),(-5.5,TOP,10.0,TOP),(-5.5,-6.6,3.2,-6.6),(3.2,-6.6,3.2,0.7),
       (1.2,0.7,3.2,0.7),(1.2,0.7,1.2,3.4),(1.2,3.4,1.6,3.4),(1.6,3.4,1.6,HY0),(1.6,HY0,10.0,HY0),
       (1.2,5.6,1.6,5.6),(1.2,5.6,1.2,TOP),(1.6,5.6,1.6,TOP),(10.0,HY0,10.0,TOP)]
FURN=[("washer + dryer",1.2,-6.6,3.2,-2.6,"#c9d6e8"),("base cabinets",1.5,-2.6,3.2,0.7,"#e8dcc9"),
      ("drawers",-5.5,-4.6,-3.8,-1.5,"#e8dcc9"),("box",-5.5,-1.5,-3.9,1.6,"#d9c3a0"),
      ("cabinet",-5.5,1.6,-3.8,4.7,"#e8dcc9"),
      ("bookshelf",1.8,TOP-0.85,8.0,TOP,"#c8a882"),("stair step",6.8,HY0,10.0,HY0+0.5,"#bbbbbb")]
DOORS=[("closet door (step up)",-4.2,TOP,-1.7,TOP),("door (shut)",-5.3,-6.6,-3.0,-6.6),("end door (shut)",10.0,3.2,10.0,5.4),
       ("door, open (against wall)",1.2,5.75,-1.0,5.75)]
def base(ax,title):
    for i in range(-7,12): ax.axvline(i,color="0.9",lw=0.5,zorder=0)
    for j in range(-8,8): ax.axhline(j,color="0.9",lw=0.5,zorder=0)
    x0,y0,x1,y1=obst
    ax.add_patch(Rectangle((x0,y0),x1-x0,y1-y0,fc="0.35",alpha=0.7,zorder=2)); ax.text((x0+x1)/2,(y0+y1)/2,"obstacle",rotation=90,ha="center",va="center",color="w",fontsize=7,zorder=3)
    for k,(x,y) in m.items():
        ax.add_patch(Rectangle((x-0.11,y-0.11),0.22,0.22,fc="w",ec="tab:blue",lw=1.5,zorder=4)); ax.plot(x,y,"k+",ms=7,zorder=5)
        ax.text(x+0.18,y+0.18,k,fontsize=8,weight="bold",color="tab:blue",zorder=6)
    ax.annotate("",xy=(0,0.9),xytext=(0,0.15),arrowprops=dict(arrowstyle="-|>",color="r",lw=2),zorder=6)
    ax.set_xlim(-6.5,11); ax.set_ylim(-7.5,7.3); ax.set_aspect("equal")
    ax.set_xlabel("tiles right of S heading (1 tile = 0.361 m)"); ax.set_ylabel("tiles along S heading")
    ax.set_title(title,fontsize=10)
fig,axs=plt.subplots(1,2,figsize=(15,7.5))
a=axs[0]; base(a,"Simple: open floor, two rectangles (approx. ±0.5 tile)")
for name,x0,y0,x1,y1 in OPEN:
    a.add_patch(Rectangle((x0,y0),x1-x0,y1-y0,fill=False,ec="k",lw=2.5,zorder=1)); a.text(x0+0.2,y1-0.5,name,fontsize=8)
a=axs[1]; base(a,"Detailed: walls, furniture, doors (from photos, approx. ±0.5 tile)")
for x0,y0,x1,y1 in WALLS: a.plot([x0,x1],[y0,y1],color="k",lw=2.5,zorder=1,solid_capstyle="round")
for name,x0,y0,x1,y1,c in FURN:
    a.add_patch(Rectangle((x0,y0),x1-x0,y1-y0,fc=c,ec="0.4",lw=0.8,zorder=1))
    a.text((x0+x1)/2,(y0+y1)/2,name,ha="center",va="center",fontsize=6.5,rotation=90 if (y1-y0)>(x1-x0)*1.3 else 0,zorder=2)
for name,x0,y0,x1,y1 in DOORS:
    a.plot([x0,x1],[y0,y1],color="tab:brown",lw=3,zorder=2)
    a.text((x0+x1)/2,(y0+y1)/2+(0.3 if y0==y1 else 0),name,ha="center",fontsize=6,color="tab:brown",rotation=90 if x0==x1 else 0,zorder=3)
a.text(8.4,HY0-0.8,"stairs (up)",fontsize=7,ha="center")
out = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "course_layout.png")
fig.tight_layout(); fig.savefig(out, dpi=100); print(out)
