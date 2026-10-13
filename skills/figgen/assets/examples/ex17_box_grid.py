"""ex17 - small-multiple grid of box + jitter panels (fixed box geometry).

Rules exercised (2026-10-13):

* every box is exactly as wide as a bar (4.5 mm) with the bar spacers
  (`ft.box_geometry`); the cell width is the panel width plus a y-axis gutter,
  so the boxes keep their size whatever the category count;
* the canvas width follows the boxes - compress the canvas, never the boxes;
* one panel per category, category title wrapped above the panel (max 3 lines),
  jittered raw points at alpha 0.85 over pastel boxes.
"""

import math
import os
import sys

import numpy as np
from matplotlib.lines import Line2D   # noqa: E402

sys.path.insert(0, os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")))
import figgen_template as ft          # noqa: E402
import figgen_palette as fp           # noqa: E402

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "out")
LW = fp.SVG["stroke_pt"]
FS = 8
rng = np.random.default_rng(7)

CATS = ["Cholesterol synthesis - late", "Bile acid synthesis", "Sterol efflux",
        "Intracellular transfer", "Sterol uptake", "Esterification and lipolysis",
        "Nuclear receptors", "Hedgehog signalling", "FXR-FGF15 axis"]
GROUPS = [("10 day", fp.SERIES["blue"]), ("1 month", fp.SERIES["magenta"])]
VALUES = [[rng.normal(0.35 if g == 0 else -0.35, 0.28, 4) for g in range(2)]
          for _ in CATS]

panel_w, bw, off, xlim = ft.box_geometry(1, len(GROUPS))
gutter_y = 15.0
cell_w = panel_w + gutter_y
cell_h = 26.0
cols = 3
rows = int(math.ceil(len(CATS) / cols))
title_mm = 2 * 3.6
W = 8.0 + cols * cell_w + (cols - 1) * 8.0 + 3.0
H = 5.0 + title_mm + rows * (cell_h + 3.0) + (rows - 1) * 6.0 + 12.0
fig = ft.new_figure(W, H)

for i, (cat, vals) in enumerate(zip(CATS, VALUES)):
    r, c = divmod(i, cols)
    left = 8.0 + c * (cell_w + 8.0)
    top = H - (5.0 + title_mm) - r * (cell_h + 3.0 + 6.0)
    bottom = top - cell_h
    ax = ft.panel(fig, W, H, left=left + gutter_y, bottom=bottom,
                  width=panel_w, height=cell_h)
    for gi, (_, pastel) in enumerate(GROUPS):
        v = vals[gi]
        pos = (xlim[0] + xlim[1]) / 2.0 + (gi - (len(GROUPS) - 1) / 2.0) * 2.0 * off
        bp = ax.boxplot([v], positions=[pos], widths=bw, patch_artist=True,
                        showfliers=False, zorder=2)
        for box in bp["boxes"]:
            box.set(facecolor=pastel["fill"], edgecolor=pastel["edge"], linewidth=LW)
        for key in ("whiskers", "caps", "medians"):
            for artist in bp[key]:
                artist.set(color="black", linewidth=LW)
        ax.scatter(np.full(v.size, pos) + rng.uniform(-0.07, 0.07, v.size), v,
                   s=8, facecolor=pastel["fill"], edgecolor=pastel["edge"],
                   linewidths=LW, alpha=0.85, zorder=3)
    ax.set_xlim(*xlim)
    ax.set_xticks([])
    ax.set_ylabel("module score", fontsize=FS)
    ft.finish(ax, frame="L")
    fig.text(left / W, (top + 1.2) / H, ft.wrap_label(cat, 20, 2), fontsize=FS,
             ha="left", va="bottom", color="black", linespacing=1.25)

handles = [Line2D([], [], marker="s", linestyle="none", markersize=5,
                  markerfacecolor=p["fill"], markeredgecolor=p["edge"],
                  markeredgewidth=LW, label=lab) for lab, p in GROUPS]
ax.legend(handles=handles, loc="lower right", frameon=False, fontsize=FS, ncol=2,
          handletextpad=0.4, labelspacing=0.25, borderpad=0.2,
          bbox_to_anchor=(1.0, -0.05))
ft.save(fig, os.path.join(OUT, "ex17_box_grid"))
