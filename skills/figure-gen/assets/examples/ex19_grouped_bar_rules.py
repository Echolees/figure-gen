"""ex19 - grouped bars with within-group comparison rules.

Rules exercised:

* `bar_geometry(3, 3)` sizes the panel from the bar constants - three categories
  with three series bars each are 50.7 mm wide, and the returned xlim covers the
  **outermost bar of every group**.  Bar centres come from `ft.bar_positions()`,
  because the helper's third value is HALF the pitch (`x + i * offset` would pull
  4.5 mm bars 1.9 mm into each other);
* every rule connects exactly the two bars whose p-value it reports, and its
  height comes from `ft.group_clearance()`: the tallest **drawn** element (bar top,
  SD whisker or jittered marker) of **every bar the rule passes over** - a rule
  that only clears the two bars it joins cuts straight through the one in between;
* `ft.place_rules()` is the whole recipe - clearance over every bar a rule
  passes over (including the drawn marker edge), `SIG["rule_gap_mm"]` (1.6 mm)
  between data and rule, `SIG["star_gap_mm"]` (0.6 mm) between rule and label,
  one star block of pitch between stacked rules, and the axis grown only as far
  as the rules need.  ex11 / ex12 call the very same helper;
* stars are anchored on their glyph ink (`ft.star_ink()`), so the distance a
  reader sees is the distance the constant promises.
"""

import os
import sys

import numpy as np
from scipy.stats import tukey_hsd

sys.path.insert(0, os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")))
import figure_gen_template as ft          # noqa: E402
import figure_gen_palette as fp           # noqa: E402

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "out")
LW, FS = fp.SVG["stroke_pt"], 8
MARKER_MM = 0.8                        # radius of the s = 16 pt^2 replicate marker

CATEGORIES = ["Group 1", "Group 2", "Group 3"]
SERIES = [("Series A", fp.PAIRS["blue"], fp.SERIES["blue"]),
          ("Series B", fp.PAIRS["orange"], fp.SERIES["orange"]),
          ("Series C", fp.PAIRS["green"], fp.SERIES["green"])]
# Synthetic group means used only to simulate replicates.
MEANS = {(0, 0): 0.23, (0, 1): 0.19, (0, 2): 1.13,
         (1, 0): 0.19, (1, 1): 0.54, (1, 2): 0.72,
         (2, 0): 0.07, (2, 1): 0.42, (2, 2): 1.08}
N_REPLICATES = 3
CAPTION = (f"Mean ± SD, points = replicates ($n$ = {N_REPLICATES})\n"
           "Tukey HSD within group, ns ≥ .05\n"
           "* < .05, ** < .01, *** < .001")

panel_w, bar_w, offset, xlim = ft.bar_geometry(len(CATEGORIES), len(SERIES))
centres = {cat: ft.bar_positions(cat, len(SERIES), offset)
           for cat in range(len(CATEGORIES))}
left, right = 13.0, 2.0
W, H = left + panel_w + right, 69.0
fig = ft.new_figure(W, H)
ax = ft.panel(fig, W, H, left=left, bottom=10.5 + ft.caption_band_mm(CAPTION),
              width=panel_w, height=fp.BAR["panel_height_mm"])
rng = np.random.default_rng(19)

samples = {}
starts = {}
for cat in range(len(CATEGORIES)):
    for series, (_, colour, point) in enumerate(SERIES):
        vals = np.abs(rng.normal(MEANS[(cat, series)], 0.09 * (1 + cat), N_REPLICATES))
        samples[cat, series] = vals
        xpos = centres[cat][series]
        mean, sd = float(vals.mean()), float(vals.std(ddof=1))
        ax.bar(xpos, mean, width=bar_w, color=colour["fill"],
               edgecolor=colour["edge"], linewidth=LW, zorder=2)
        ax.scatter(xpos + ft.jitter_offsets(vals.size, bar_w, rng), vals, s=16,
                   facecolor=point["fill"], edgecolor=point["edge"],
                   linewidths=LW, alpha=0.85, zorder=3)
        ax.errorbar(xpos, mean, yerr=sd, fmt="none", ecolor=colour["edge"],
                    elinewidth=LW, capsize=1.5, capthick=LW, zorder=4)
        starts[(cat, series)] = (mean, sd, float(vals.max()))

positions = [x for cat in range(len(CATEGORIES)) for x in centres[cat]]

comparisons = []
for cat in range(len(CATEGORIES)):
    groups = [samples[cat, i] for i in range(len(SERIES))]
    pvalues = tukey_hsd(*groups).pvalue
    for i, j in zip(*np.triu_indices(len(groups), k=1)):
        comparisons.append((centres[cat][i], centres[cat][j], ft.significance(pvalues[i, j])))
tops = [max(mean + sd, peak) for mean, sd, peak in starts.values()]
ylim_top, ys = ft.place_rules(comparisons, positions, tops,
                              fp.BAR["panel_height_mm"],
                              marker_mm=MARKER_MM, fontsize=FS)
for (x1, x2, label), y in zip(comparisons, ys):
    ft.sig_compare(ax, x1, x2, y, label)

ax.set_xlim(*xlim)
ax.set_ylim(0, ylim_top)
ax.set_yticks(np.arange(0.0, ylim_top + 1e-9, 0.5))
ax.set_xticks(range(len(CATEGORIES)))
ax.set_xticklabels(CATEGORIES, fontsize=FS)
ax.set_xlabel("Group", fontsize=10)
ax.set_ylabel("Value (a.u.)", fontsize=10)
ft.finish(ax, frame="L", fontsize=FS)

ft.legend_rows(fig, W, H, right_mm=left + panel_w, bottom_mm=H - 6.7,
               rows=[[(name, colour) for name, colour, _ in SERIES]], fontsize=FS)
ft.caption(fig, W, H, CAPTION)
ft.save(fig, os.path.join(OUT, "ex19_grouped_bar_rules"), allow_opacity=True, fit_bar_height=True)
