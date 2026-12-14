"""ex5 - box + jitter: two conditions across four markers.

Rules exercised: **fixed box geometry** (a box is exactly as wide as a bar,
`ft.box_geometry()`), canvas width follows the boxes, L-frame, duo-tone boxes,
0.5 pt median/whiskers, translucent jittered points (dense-scatter exception),
direct p-value annotation, no title.
"""

import os
import sys

import numpy as np
from scipy.stats import ttest_ind
from matplotlib.lines import Line2D    # noqa: E402

sys.path.insert(0, os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")))
import figure_gen_template as ft          # noqa: E402
import figure_gen_palette as fp           # noqa: E402

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "out")
rng = np.random.default_rng(4)
LW = fp.SVG["stroke_pt"]

markers = ["Gene 1", "Gene 2", "Gene 3", "Gene 4"]
conditions = [("A", fp.SERIES["blue"]), ("B", fp.SERIES["magenta"])]
effect = [0.15, 0.55, 0.95, 0.35]
samples = {}

# the panel width comes from the boxes: 4 categories x 11.2 mm + padding = 46.3 mm
panel_w, bw, off, xlim = ft.box_geometry(len(markers), len(conditions))
W, H = 13.0 + panel_w + 3.0, 65.0
fig = ft.new_figure(W, H)
ax = ft.panel(fig, W, H, left=13, bottom=14, width=panel_w, height=42)

for gi, (name, pastel) in enumerate(conditions):
    for mi in range(len(markers)):
        centre = mi + (gi - (len(conditions) - 1) / 2.0) * 2.0 * off
        vals = rng.normal(8 + gi * effect[mi], 0.55, 8)
        samples[mi, gi] = vals
        ax.boxplot([vals], positions=[centre], widths=bw, patch_artist=True,
                   showfliers=False,
                   medianprops=dict(color="black", lw=LW),
                   boxprops=dict(facecolor=pastel["fill"], edgecolor=pastel["edge"], lw=LW),
                   whiskerprops=dict(color=pastel["edge"], lw=LW),
                   capprops=dict(color=pastel["edge"], lw=LW))
        ax.scatter(rng.normal(centre, 0.05, vals.size), vals, s=4,
                   facecolor=pastel["edge"], edgecolor="none",
                   alpha=0.55, zorder=3)

# Independent observations in this example. Show the unadjusted two-sided Welch p.
for mi in range(len(markers)):
    p = ttest_ind(samples[mi, 0], samples[mi, 1], equal_var=False).pvalue
    txt = f"$p$ = {p:.2g}"
    # two annotation rows so neighbouring labels cannot collide
    ax.text(mi, 11.75 if mi % 2 == 0 else 11.15, txt, ha="center", va="bottom",
            fontsize=8)

ax.set_xticks(np.arange(len(markers)))
ax.set_xticklabels(markers, fontsize=8)
ax.set_ylabel("log$_2$ (signal)", fontsize=10)
ax.set_ylim(5.5, 12.3)
ax.set_xlim(*xlim)
ft.finish(ax, frame="L")

handles = [Line2D([], [], marker="s", linestyle="none", markersize=5,
                  markerfacecolor=p["fill"], markeredgecolor=p["edge"],
                  markeredgewidth=LW, label=name) for name, p in conditions]
ax.legend(handles=handles, loc="lower right", frameon=False, fontsize=8,
          handletextpad=0.4, labelspacing=0.3, borderpad=0.2)

ft.save(fig, os.path.join(OUT, "ex5_boxplot_jitter"), allow_opacity=True)
