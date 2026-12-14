"""ex11 - single-series bars, every treatment compared with the control.

Each significance marker is a 0.5 pt rule drawn **between the two bars that were
compared** (control -> treatment) with the label centred right above it.  Nested
comparisons stack one star block at a time, and the clearance over the data, the
pitch and the axis head-room all come from `ft.place_rules()` - the same recipe as
ex12 and ex19, so bar figures with significance rules stay identical across files.
Mapping (* p<0.05, ** p<0.01, *** p<0.001) belongs in the figure caption.
"""

import os
import sys

import numpy as np
from matplotlib.ticker import MaxNLocator
from scipy.stats import tukey_hsd

sys.path.insert(0, os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")))
import figure_gen_template as ft          # noqa: E402
import figure_gen_palette as fp           # noqa: E402

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "out")
LW, FS = fp.SVG["stroke_pt"], 8
MARKER_MM = 0.8                        # radius of the s = 16 pt^2 replicate marker
fill, edge = fp.pair("blue")
rng = np.random.default_rng(3)

groups = ["Ctrl", "T1", "T2", "T3"]
simulation_means = np.array([12.4, 34.1, 27.6, 41.2])
# Replace these simulated observations with one sample array per group.
samples = [rng.normal(mu, 2.2, 6) for mu in simulation_means]
values = np.array([v.mean() for v in samples])
err = np.array([v.std(ddof=1) for v in samples])
pvalues = tukey_hsd(*samples).pvalue
pairs = [(0, i) for i in range(1, len(groups))]
comparisons = [(a, b, ft.significance(pvalues[a, b])) for a, b in pairs]

# Stage at 65 mm and fit the final height after drawing all labels and keys.
panel_w, bar_w, _, xlim = ft.bar_geometry(len(groups))
W, H = 11 + panel_w + 2, 65.0
fig = ft.new_figure(W, H)
ax = ft.panel(fig, W, H, left=11, bottom=16.5, width=panel_w,
              height=fp.BAR["panel_height_mm"])

x = np.arange(len(groups))
ax.bar(x, values, width=bar_w, facecolor=fill, edgecolor=edge, linewidth=LW,
       zorder=2)
peaks = []
for xi, points in zip(x, samples):
    peaks.append(float(points.max()))
    ax.scatter(xi + ft.jitter_offsets(points.size, bar_w, rng), points, s=16,
               facecolor=fp.PASTELS["blue"]["fill"],
               edgecolor=fp.PASTELS["blue"]["edge"], linewidths=LW,
               alpha=0.85, zorder=3)
# error bars sit ON TOP of the points (zorder 4), never hidden by them
ax.errorbar(x, values, yerr=err, fmt="none", ecolor=edge, elinewidth=LW,
            capsize=1.5, capthick=LW, zorder=4)

# rules: 1.6 mm above the tallest drawn element each rule passes over, stars 0.6 mm
# above their rule, stacked one star block apart; the axis grows only if it must
tops = [max(v + e, p) for v, e, p in zip(values, err, peaks)]
ylim_top, ys = ft.place_rules(comparisons, list(x), tops,
                              fp.BAR["panel_height_mm"], marker_mm=MARKER_MM, fontsize=FS)
ax.set_ylim(0, ylim_top)
ax.yaxis.set_major_locator(MaxNLocator(nbins=6, steps=[1, 2, 2.5, 5, 10]))
for (a, b, s), y in zip(comparisons, ys):
    ft.sig_compare(ax, a, b, y, s)

ax.set_xlim(*xlim)
ax.set_xticks(x)
ax.set_xticklabels(groups, fontsize=FS, rotation=30, ha="right",
                   rotation_mode="anchor")
ax.set_ylabel("Value (%)", fontsize=10)
ft.finish(ax, frame="L")
ft.caption(fig, W, H, "Mean ± SD, Tukey HSD\n* < .05, ** < .01, *** < .001")
ft.save(fig, os.path.join(OUT, "ex11_bar_vs_control"), allow_opacity=True, fit_bar_height=True)
