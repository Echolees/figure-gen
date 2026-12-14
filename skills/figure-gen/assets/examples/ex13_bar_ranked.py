"""ex13 - ranked single-series horizontal bars with a significance column (56 x 65 mm).

Fits the preferred 65 x 65 mm canvas: short category names, numeric column dropped,
stars in the right margin. A variant with the numeric column needs 90 x 65 mm.
"""

import os
import sys

import numpy as np

sys.path.insert(0, os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")))
import figure_gen_template as ft          # noqa: E402
import figure_gen_palette as fp           # noqa: E402

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "out")
LW, FS = fp.SVG["stroke_pt"], 8
fill, edge = fp.pair("blue")

labels = ["Pathway 1", "Pathway 2", "Pathway 3", "Pathway 4",
          "Pathway 5", "Pathway 6"]
values = np.array([1.95, 1.72, 1.56, 1.41, 1.30, 1.18])
adjusted_p = [0.0004, 0.004, 0.019, 0.038, 0.14, 0.29]
stars = [ft.significance(p) for p in adjusted_p]
y = np.arange(len(labels))[::-1]

# bar-chart canvas rule: vertical side fixed at 65 mm; width = label gutter +
# bar panel + the significance column
panel_h, bar_h, ylim = ft.hbar_geometry(len(labels))
W, H = 22 + 26 + 8, 65.0
fig = ft.new_figure(W, H)
top = (H + panel_h) / 2.0 + 3.0        # centre the fixed-pitch row block, leave room
                                       # below for the tick labels and axis title
ax = ft.panel(fig, W, H, left=22, bottom=top - panel_h, width=26, height=panel_h)

ax.barh(y, values, height=bar_h, facecolor=fill, edgecolor=edge, linewidth=LW, zorder=2)
for yi, s in zip(y, stars):
    ax.text(2.35, yi, s, va="center", ha="center", fontsize=FS)

ax.set_yticks(y)
ax.set_yticklabels(labels, fontsize=FS)
ax.set_ylim(*ylim)                        # 1 mm pad above/below the bar block
ax.set_xlim(0, 2.6)
ax.set_xticks(np.arange(0, 2.5, 0.5))
ax.set_xlabel("Score", fontsize=10)
ax.tick_params(axis="x", labelsize=FS, length=2.8, width=LW, pad=2)
ax.tick_params(axis="y", length=0, pad=3)
for side in ("top", "right", "left"):
    ax.spines[side].set_visible(False)
ax.spines["bottom"].set_color(fp.TEXT["axis_line"])
ax.spines["bottom"].set_linewidth(LW)
ax.text(2.35, len(labels) - 0.35, "sig.", ha="center", va="bottom", fontsize=FS,
        color=fp.TEXT["secondary"])

ft.save(fig, os.path.join(OUT, "ex13_bar_ranked"))
