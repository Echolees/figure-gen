"""ex9 - Spearman correlation matrix (65 x 65 mm).

Rules exercised: box frame, the same blue-white-yellow ramp used by the z-score
heatmap (vmin/vmax = -1/+1), no separators between cells (same-colour outline),
horizontal colour bar below the matrix and exactly as wide as it.
"""

import os
import sys

import numpy as np
from scipy.stats import spearmanr
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap

sys.path.insert(0, os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")))
import figure_gen_template as ft          # noqa: E402
import figure_gen_palette as fp           # noqa: E402

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "out")
HM = fp.HEATMAP
LW = fp.SVG["stroke_pt"]
FS = 8

labels = ["Gene 1", "Gene 2", "Gene 3", "Gene 4",
          "Gene 5", "Gene 6", "Gene 7", "Gene 8"]
rng = np.random.default_rng(9)
base = rng.normal(0, 1, (60, len(labels)))
base[:, 1] += 0.8 * base[:, 0]
base[:, 3] += 0.6 * base[:, 2]
base[:, 6] += 0.7 * base[:, 5]
r = spearmanr(base, axis=0).statistic

fig = ft.new_figure(65, 65)
ax = ft.panel(fig, 65, 65, left=20, bottom=18, width=39, height=39)
cmap = LinearSegmentedColormap.from_list("figure-gen_div", HM["stops"])
n = len(labels)
xx, yy = np.meshgrid(np.arange(n + 1), np.arange(n + 1))
im = ax.pcolormesh(xx, yy, r, cmap=cmap, vmin=-1, vmax=1,
                   edgecolors="face", linewidth=LW, antialiased=False)
ax.set_xlim(0, n)
ax.set_ylim(n, 0)
ax.set_xticks(np.arange(n) + 0.5)
ax.set_xticklabels(labels, rotation=90, fontsize=FS)
ax.set_yticks(np.arange(n) + 0.5)
ax.set_yticklabels(labels, fontsize=FS)
ax.tick_params(axis="both", length=0, width=LW, pad=1.5)
for side in ax.spines.values():
    side.set_linewidth(LW)

axcb = ft.panel(fig, 65, 65, left=20, bottom=7, width=39, height=3.0)
grad = np.linspace(-1, 1, 160).reshape(1, -1)
axcb.pcolormesh(np.linspace(0, 1, 161), [0, 1], grad, cmap=cmap, vmin=-1, vmax=1,
                shading="flat", edgecolors="face", linewidth=LW, antialiased=False)
axcb.set_xlim(0, 1)
axcb.set_yticks([])
axcb.set_xticks([0, 0.5, 1.0])
axcb.set_xticklabels(["-1", "0", "+1"])
axcb.tick_params(axis="x", length=2.8, width=LW, labelsize=FS, pad=1.5)
for side in axcb.spines.values():
    side.set_linewidth(LW)
axcb.text(-0.03, 0.5, "Spearman $\\rho$", transform=axcb.transAxes, fontsize=FS,
          ha="right", va="center")

ft.save(fig, os.path.join(OUT, "ex9_correlation_matrix"))
