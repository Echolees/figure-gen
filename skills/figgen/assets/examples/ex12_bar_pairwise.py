"""ex12 - single-series bars with pairwise comparison rules (40.5 x 65 mm).

Bracket: horizontal 0.5 pt line + 2 mm stubs, stars centred above the line.
Nested comparisons are stacked at increasing heights.
"""

import os
import sys

import numpy as np

sys.path.insert(0, os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")))
import figgen_template as ft          # noqa: E402
import figgen_palette as fp           # noqa: E402

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "out")
LW, FS = fp.SVG["stroke_pt"], 8
fill, edge = fp.pair("blue")
rng = np.random.default_rng(8)

groups = ["Ctrl", "MFF KO", "DRP1 KO", "MFF + DRP1"]
values = np.array([17.8, 43.6, 29.4, 51.7])
err = np.array([2.0, 4.1, 3.2, 5.0])
comparisons = [(0, 1, "**"), (0, 2, "*"), (0, 3, "***")]

# vertical side fixed at 65 mm; width = label gutter + 4 x 8.6 mm panel
panel_w, bar_w, _, xlim = ft.bar_geometry(len(groups))
W, H = 13 + panel_w + 2, 65.0
fig = ft.new_figure(W, H)
ax = ft.panel(fig, W, H, left=13, bottom=20, width=panel_w,
              height=fp.BAR["panel_height_mm"])

x = np.arange(len(groups))
ax.bar(x, values, width=bar_w, facecolor=fill, edgecolor=edge, linewidth=LW, zorder=2)
for xi, v in zip(x, values):
    ax.scatter(rng.normal(xi, 0.05, 6), rng.normal(v, 2.6, 6), s=16,
               facecolor=fp.PASTELS["blue"]["fill"],
               edgecolor=fp.PASTELS["blue"]["edge"], linewidths=LW,
               alpha=0.85, zorder=3)
ax.errorbar(x, values, yerr=err, fmt="none", ecolor=edge, elinewidth=LW,
            capsize=1.5, capthick=LW, zorder=4)


base = float((values + err).max())
step = base * 0.20                      # room for one line of stars between brackets
ax.set_ylim(0, base * 1.78)             # set the range before drawing the brackets
for i, (a, b, s) in enumerate(comparisons):
    ft.sig_compare(ax, a, b, base + step * (i + 1), s)

ax.set_xlim(*xlim)
ax.set_xticks(x)
ax.set_xticklabels(groups, fontsize=FS, rotation=30, ha="right",
                   rotation_mode="anchor")
ax.set_ylabel("Cell death (%)", fontsize=10)
ft.finish(ax, frame="L")
ft.save(fig, os.path.join(OUT, "ex12_bar_pairwise"))
