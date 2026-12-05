"""ex10 - cell-composition stacked bars (34.5 x 65 mm).

Rules exercised: L-frame, four pastel categories, 0.5 pt white separators between
segments, direct percentage labels for the dominant class, compact right-aligned
legend strip under the axis.
"""

import os
import sys

import numpy as np

sys.path.insert(0, os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")))
import figure_gen_template as ft          # noqa: E402
import figure_gen_palette as fp           # noqa: E402

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "out")
LW = fp.SVG["stroke_pt"]
FS = 8

conditions = ["Cond 1", "Cond 2", "Cond 3"]
classes = [("Class 1", fp.PASTELS["blue"]), ("Class 2", fp.PASTELS["yellow"]),
           ("Class 3", fp.PASTELS["green"]), ("Class 4", fp.PASTELS["purple"])]
parts = np.array([[54, 68, 61],
                  [18, 14, 17],
                  [20, 12, 15],
                  [8, 6, 7]], dtype=float)
parts = parts / parts.sum(axis=0, keepdims=True) * 100

fig = ft.new_figure(65, 65)
# bar-chart canvas rule: vertical side 65 mm, width = gutter + fixed-geometry panel
panel_w, bar_w, _, xlim = ft.bar_geometry(len(conditions))
W, H = 13 + panel_w + 2, 65.0
fig = ft.new_figure(W, H)
ax = ft.panel(fig, W, H, left=13, bottom=18, width=panel_w, height=38)

x = np.arange(len(conditions))
bottom = np.zeros(len(conditions))
for (name, pastel), row in zip(classes, parts):
    ax.bar(x, row, bottom=bottom, width=bar_w, facecolor=pastel["fill"],
           edgecolor="white", linewidth=LW, label=name)
    for xi, (b, v) in enumerate(zip(bottom, row)):
        if v >= 12:
            ax.text(xi, b + v / 2, "%.0f" % v, ha="center", va="center", fontsize=FS)
    bottom += row

ax.set_xlim(*xlim)
ax.set_xticks(x)
# a 6.0 mm slot cannot hold a 4-character horizontal label -> rotate (as ex11/ex12)
ax.set_xticklabels(conditions, fontsize=FS, rotation=30, ha="right",
                   rotation_mode="anchor")
ax.set_ylabel("Composition (%)", fontsize=10)
ax.set_ylim(0, 100)
ax.set_yticks([0, 25, 50, 75, 100])
ft.finish(ax, frame="L")

# 4 classes on a 34.5 mm-wide canvas: wrap into two right-aligned rows
ft.legend_rows(fig, W, H, right_mm=W - 2.0, bottom_mm=3.0,
               rows=[[(name, pastel) for name, pastel in classes[:2]],
                     [(name, pastel) for name, pastel in classes[2:]]],
               fontsize=FS)

ft.save(fig, os.path.join(OUT, "ex10_stacked_composition"))
