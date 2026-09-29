"""ex11 - single-series bars, every treatment compared with the control (38.5 x 65 mm).

Each significance marker is a 0.5 pt rule drawn **between the two bars that were
compared** (control -> treatment) with the label centred above it; nested
comparisons stack at increasing heights. Mapping (* p<0.05, ** p<0.01,
*** p<0.001) belongs in the figure caption.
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
rng = np.random.default_rng(3)

groups = ["Ctrl", "RLS3", "Erastin", "STS"]
values = np.array([12.4, 34.1, 27.6, 41.2])
err = np.array([2.1, 3.8, 3.1, 4.9])
comparisons = [(0, 1, "*"), (0, 2, "**"), (0, 3, "***")]

# bar-chart canvas: vertical side 65 mm; panel = reference bar panel (43 x 36 mm for
# 5 categories); width = label gutter + panel, no dead space
panel_w, bar_w, _, xlim = ft.bar_geometry(len(groups))
W, H = 11 + panel_w + 2, 65.0
fig = ft.new_figure(W, H)
ax = ft.panel(fig, W, H, left=11, bottom=18, width=panel_w,
              height=fp.BAR["panel_height_mm"])

x = np.arange(len(groups))
ax.bar(x, values, width=bar_w, facecolor=fill, edgecolor=edge, linewidth=LW,
       zorder=2)
for xi, v, e in zip(x, values, err):
    # raw observations use the scatter-plot look: pastel fill + mid-tone edge
    ax.scatter(rng.normal(xi, 0.055, 6), rng.normal(v, 2.2, 6), s=16,
               facecolor=fp.PASTELS["blue"]["fill"],
               edgecolor=fp.PASTELS["blue"]["edge"], linewidths=LW,
               alpha=0.85, zorder=3)
# error bars sit ON TOP of the points (zorder 4), never hidden by them
ax.errorbar(x, values, yerr=err, fmt="none", ecolor=edge, elinewidth=LW,
            capsize=1.5, capthick=LW, zorder=4)

base = float((values + err).max())
step = base * 0.20                      # room for one line of labels between rules
ax.set_ylim(0, base + step * (len(comparisons) + 0.8))
for i, (a, b, s) in enumerate(comparisons):
    # rule spans the two compared bars, label centred on it
    ft.sig_compare(ax, a, b, base + step * (i + 1), s)

ax.set_xlim(*xlim)
ax.set_xticks(x)
ax.set_xticklabels(groups, fontsize=FS, rotation=30, ha="right",
                   rotation_mode="anchor")
ax.set_ylabel("Cell death (%)", fontsize=10)
ft.finish(ax, frame="L")
ft.save(fig, os.path.join(OUT, "ex11_bar_vs_control"), allow_opacity=True)
