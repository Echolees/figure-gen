"""ex2 - z-score heatmap, final style (2026-10-13).

Rules shown:

* sample labels rotated 90 deg **below** the matrix, **no group strip / no group
  names** (the sample-name prefix carries the grouping);
* blue -> white -> second-colour ramp built from the scatter edge colours,
  no separators between cells (same-colour cell outline kills the pcolormesh
  seams);
* the colour range adapts: +/-1.5 by default, tightened to the 98th percentile
  of |z| (floor 0.8) when the matrix is flatter than that - otherwise every cell
  sits in the pale middle of the ramp;
* colour bar right under the labels, exactly as wide as the matrix, ticks below.

The matrix here is deliberately flat (|z| p98 ~ 1.0), so the range tightens.
"""

import os
import sys

import numpy as np

sys.path.insert(0, os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")))
import figure_gen_template as ft          # noqa: E402
import figure_gen_palette as fp           # noqa: E402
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
labels = ["A_%d" % (i + 1) for i in range(4)] + ["B_%d" % (i + 1) for i in range(4)]
cmap = LinearSegmentedColormap.from_list("figure-gen_div", HM["stops"])

# adaptive colour range (see references/svg_spec.md section 6.2)
p98 = float(np.percentile(np.abs(z), 98))
lim = HM["vmax"] if p98 >= 1.25 else max(0.8, float(np.ceil(p98 * 10) / 10))
vmin, vmax = -lim, lim

# 65 mm wide; the height is what 30 rows plus the label band and colour bar need
label_band = ft.col_label_extent_mm(labels, 90) + 12.0
W, H = 65.0, 99.0 + 2.5 + label_band
fig = ft.new_figure(W, H)
ax = ft.panel(fig, W, H, left=22, bottom=label_band, width=36, height=99)
xx, yy = np.meshgrid(np.arange(cols + 1), np.arange(rows + 1))
im = ax.pcolormesh(xx, yy, z, cmap=cmap, vmin=vmin, vmax=vmax,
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

# colour bar: horizontal, right under the sample labels, as wide as the matrix
axcb = ft.panel(fig, W, H, left=22, bottom=10, width=36, height=3.0)
grad = np.linspace(vmin, vmax, 160).reshape(1, -1)
axcb.pcolormesh(np.linspace(0, 1, 161), [0, 1], grad, cmap=cmap,
                vmin=vmin, vmax=vmax, shading="flat",
                edgecolors="face", linewidth=LW, antialiased=False)
axcb.set_xlim(0, 1)
axcb.set_yticks([])
axcb.set_xticks([0, 0.5, 1.0])
axcb.set_xticklabels(["%g" % vmin, "0", "+%g" % vmax])
axcb.tick_params(axis="x", length=2.8, width=LW, labelsize=FS, pad=1.5)
for side in axcb.spines.values():
    side.set_linewidth(LW)
axcb.text(-0.03, 0.5, HM["colorbar"]["label"], transform=axcb.transAxes,
          fontsize=FS, ha="right", va="center")
ft.save(fig, os.path.join(OUT, "ex2_heatmap"))
