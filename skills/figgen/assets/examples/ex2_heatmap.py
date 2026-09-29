"""ex2 - z-score heatmap with a group strip and a horizontal colour bar (85 x 195 mm).

Rules shown: blue -> white -> yellow ramp taken from the scatter edge colours,
vmin/vmax = +/-1.5 (clipped), no separators between cells (same-colour cell
outline kills the pcolormesh seams), group strip in the same two colours with
black labels, colour bar below the matrix and exactly as wide as it.
"""

import os
import sys

import numpy as np

sys.path.insert(0, os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")))
import figgen_template as ft          # noqa: E402
import figgen_palette as fp           # noqa: E402
import matplotlib.pyplot as plt       # noqa: E402
from matplotlib.colors import LinearSegmentedColormap   # noqa: E402

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "out")
HM = fp.HEATMAP
LW = fp.SVG["stroke_pt"]
FS = 8

rng = np.random.default_rng(3)
rows, cols = 30, 8        # 30 rows keeps the whole figure near-square (see layout below)
block = np.concatenate([np.ones(4), -np.ones(4)])
z = np.outer(rng.normal(0.9, 0.35, rows), block) + rng.normal(0, 0.45, (rows, cols))
z = np.clip(z, HM["clip"][0], HM["clip"][1])
genes = ["Gene%02d" % (i + 1) for i in range(rows)]
labels = ["10D_%d" % (i + 1) for i in range(4)] + ["1M_%d" % (i + 1) for i in range(4)]
cmap = LinearSegmentedColormap.from_list("figgen_div", HM["stops"])

# whole-figure ratio ~0.96: matrix + group strip + colour bar + labels
# portrait: one side stays at 65 mm, height is what the 30 rows need
W, H = 65.0, 130.0
fig = ft.new_figure(W, H)
ax = ft.panel(fig, W, H, left=22, bottom=27, width=36, height=99)
xx, yy = np.meshgrid(np.arange(cols + 1), np.arange(rows + 1))
im = ax.pcolormesh(xx, yy, z, cmap=cmap, vmin=HM["vmin"], vmax=HM["vmax"],
                   edgecolors="face", linewidth=LW, antialiased=False)
ax.set_xlim(0, cols)
ax.set_ylim(rows, 0)
ax.set_xticks(np.arange(cols) + 0.5)
ax.set_xticklabels(labels, rotation=90, fontsize=FS)
ax.set_yticks(np.arange(rows) + 0.5)
ax.set_yticklabels(genes, fontsize=FS)
ax.tick_params(axis="both", length=0, width=LW, pad=1.5)
for side in ax.spines.values():
    side.set_visible(False)

# sample-group strip: same two colours as the matrix ends, one continuous bar
axg = ft.panel(fig, W, H, left=22, bottom=127, width=36, height=2.6)
axg.add_patch(plt.Rectangle((0, 0), 4, 1, facecolor=HM["stops"][0], edgecolor="none"))
axg.add_patch(plt.Rectangle((4, 0), 4, 1, facecolor=HM["stops"][-1], edgecolor="none"))
axg.add_patch(plt.Rectangle((0, 0), 8, 1, facecolor="none", edgecolor="#404040",
                            linewidth=LW))
axg.set_xlim(0, cols)
axg.set_ylim(0, 1)
axg.axis("off")
axg.text(2, 1.5, "WT_10D", ha="center", va="bottom", fontsize=FS, color="black")
axg.text(6, 1.5, "WT_1M", ha="center", va="bottom", fontsize=FS, color="black")

# colour bar: horizontal, under the matrix, exactly as wide as the matrix
axcb = ft.panel(fig, W, H, left=22, bottom=10, width=36, height=3.0)
grad = np.linspace(HM["vmin"], HM["vmax"], 160).reshape(1, -1)
axcb.pcolormesh(np.linspace(0, 1, 161), [0, 1], grad, cmap=cmap,
                vmin=HM["vmin"], vmax=HM["vmax"], shading="flat",
                edgecolors="face", linewidth=LW, antialiased=False)
axcb.set_xlim(0, 1)
axcb.set_yticks([])
axcb.set_xticks([0, 0.5, 1.0])
axcb.set_xticklabels(["%g" % HM["vmin"], "0", "+%g" % HM["vmax"]])
axcb.tick_params(axis="x", length=2.8, width=LW, labelsize=FS, pad=1.5)
for side in axcb.spines.values():
    side.set_linewidth(LW)
axcb.text(-0.03, 0.5, HM["colorbar"]["label"], transform=axcb.transAxes,
          fontsize=FS, ha="right", va="center")
ft.save(fig, os.path.join(OUT, "ex2_heatmap"))
