"""ex12 - single-series bars with pairwise comparison rules (40.5 x 65 mm).

Bracket: a plain 0.5 pt rule between the two bars that were compared, no end
stubs, star centred above it.  Clearance, stacking pitch and the axis head-room
come from `ft.place_rules()` - identical to ex11 / ex19.
"""

import os
import sys

import numpy as np

sys.path.insert(0, os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")))
import figure_gen_template as ft          # noqa: E402
import figure_gen_palette as fp           # noqa: E402

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "out")
LW, FS = fp.SVG["stroke_pt"], 8
MARKER_MM = 0.8                        # radius of the s = 16 pt^2 replicate marker
fill, edge = fp.pair("blue")
rng = np.random.default_rng(8)

groups = ["Ctrl", "T1", "T2", "T3"]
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
ax.bar(x, values, width=bar_w, facecolor=fill, edgecolor=edge, linewidth=LW,
       zorder=2)
peaks = []
for xi, v in zip(x, values):
    points = rng.normal(v, 2.6, 6)
    peaks.append(float(points.max()))
    ax.scatter(xi + ft.jitter_offsets(points.size, bar_w, rng), points, s=16,
               facecolor=fp.PASTELS["blue"]["fill"],
               edgecolor=fp.PASTELS["blue"]["edge"], linewidths=LW,
               alpha=0.85, zorder=3)
ax.errorbar(x, values, yerr=err, fmt="none", ecolor=edge, elinewidth=LW,
            capsize=1.5, capthick=LW, zorder=4)

tops = [max(v + e, p) for v, e, p in zip(values, err, peaks)]
ylim_top, ys = ft.place_rules(comparisons, list(x), tops,
                              fp.BAR["panel_height_mm"], 100.0,
                              marker_mm=MARKER_MM, tick_step=20.0, fontsize=FS)
ax.set_ylim(0, ylim_top)
for (a, b, s), y in zip(comparisons, ys):
    ft.sig_compare(ax, a, b, y, s)

ax.set_xlim(*xlim)
ax.set_xticks(x)
ax.set_xticklabels(groups, fontsize=FS, rotation=30, ha="right",
                   rotation_mode="anchor")
ax.set_ylabel("Value (%)", fontsize=10)
ft.finish(ax, frame="L")
ft.save(fig, os.path.join(OUT, "ex12_bar_pairwise"), allow_opacity=True)
