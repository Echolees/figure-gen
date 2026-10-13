"""ex19 - grouped bars with within-group comparison rules (65.7 x 65 mm).

Rules exercised (from a grouped-bar figure that took four review rounds):

* `bar_geometry(3, 3)` sizes the panel from the bar constants - three categories
  with three series bars each are 50.7 mm wide, and the returned xlim covers the
  **outermost bar of every group**.  Bar centres come from `ft.bar_positions()`,
  because the helper's third value is HALF the pitch (`x + i * offset` would pull
  4.5 mm bars 1.9 mm into each other);
* every rule connects exactly the two bars whose p-value it reports, and its
  height comes from `ft.group_clearance()`: the tallest **drawn** element (bar top,
  SD whisker or jittered marker) of **every bar the rule passes over** - a rule
  that only clears the two bars it joins cuts straight through the one in between;
* `ft.stack_rules()` lifts overlapping rules one star block at a time, keeps
  `SIG["rule_gap_mm"]` (1.6 mm) between the data and the rule and
  `SIG["star_gap_mm"]` (0.6 mm) between the rule and its label, and returns the
  head-room the axis needs;
* stars are anchored on their glyph ink (`ft.star_ink()`), so the distance a
  reader sees is the distance the constant promises.
"""

import math
import os
import sys

import numpy as np

sys.path.insert(0, os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")))
import figgen_template as ft          # noqa: E402
import figgen_palette as fp           # noqa: E402

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "out")
LW, FS = fp.SVG["stroke_pt"], 8
MARKER_MM = 0.8                        # radius of the s = 16 pt^2 replicate marker

CATEGORIES = ["Group 1", "Group 2", "Group 3"]
SERIES = [("Series A", fp.PAIRS["blue"], fp.SERIES["blue"]),
          ("Series B", fp.PAIRS["orange"], fp.SERIES["orange"]),
          ("Series C", fp.PAIRS["green"], fp.SERIES["green"])]
# mean value per category x series, and the stars the test returned for the
# three series pairs inside each category
MEANS = {(0, 0): 0.23, (0, 1): 0.19, (0, 2): 1.13,
         (1, 0): 0.19, (1, 1): 0.54, (1, 2): 0.72,
         (2, 0): 0.07, (2, 1): 0.42, (2, 2): 1.08}
STARS = {0: {(0, 1): "**", (0, 2): "***", (1, 2): "***"},
         1: {(0, 1): "*", (0, 2): "**"},
         2: {(0, 1): "**", (0, 2): "***", (1, 2): "***"}}

CAPTION = ("bars = mean $\\pm$ SD, points = replicates ($n$ = 3)\n"
           "rules = compared pairs (Tukey HSD within group)")

panel_w, bar_w, offset, xlim = ft.bar_geometry(len(CATEGORIES), len(SERIES))
centres = {cat: ft.bar_positions(cat, len(SERIES), offset)
           for cat in range(len(CATEGORIES))}
left, right = 13.0, 2.0
W, H = left + panel_w + right, 65.0
fig = ft.new_figure(W, H)
ax = ft.panel(fig, W, H, left=left, bottom=10.5 + ft.caption_band_mm(CAPTION),
              width=panel_w, height=fp.BAR["panel_height_mm"])
rng = np.random.default_rng(19)

starts = {}
for cat in range(len(CATEGORIES)):
    for series, (_, colour, point) in enumerate(SERIES):
        vals = np.abs(rng.normal(MEANS[(cat, series)], 0.09 * (1 + cat), 3))
        xpos = centres[cat][series]
        mean, sd = float(vals.mean()), float(vals.std(ddof=1))
        ax.bar(xpos, mean, width=bar_w, color=colour["fill"],
               edgecolor=colour["edge"], linewidth=LW, zorder=2)
        ax.scatter(xpos + rng.normal(0.0, 0.06, vals.size), vals, s=16,
                   facecolor=point["fill"], edgecolor=point["edge"],
                   linewidths=LW, alpha=0.85, zorder=3)
        ax.errorbar(xpos, mean, yerr=sd, fmt="none", ecolor=colour["edge"],
                    elinewidth=LW, capsize=1.5, capthick=LW, zorder=4)
        starts[(cat, series)] = (mean, sd, float(vals.max()))

positions = [x for cat in range(len(CATEGORIES)) for x in centres[cat]]

top0 = max(mean + sd for mean, sd, _ in starts.values()) * 1.08
ylim_top = 0.5 * math.ceil(top0 / 0.5)
for _ in range(4):                     # grow the axis until the rules fit
    unit = fp.BAR["panel_height_mm"] / ylim_top
    tops = [max(mean + sd, peak + MARKER_MM / unit)
            for mean, sd, peak in starts.values()]
    spans = [(centres[cat][i], centres[cat][j])
             for cat in STARS for (i, j) in STARS[cat]]
    floors = [ft.group_clearance(positions, tops, x1, x2) for x1, x2 in spans]
    ys, head_mm = ft.stack_rules(spans, floors, unit)
    needed = max(floors) + head_mm / unit
    if needed <= ylim_top:
        break
    ylim_top = 0.5 * math.ceil(needed / 0.5)

for (x1, x2), y, (cat, (i, j)) in zip(spans, ys,
                                      [(c, p) for c in STARS for p in STARS[c]]):
    ft.sig_compare(ax, x1, x2, y, STARS[cat][(i, j)], fontsize=FS)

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
ft.save(fig, os.path.join(OUT, "ex19_grouped_bar_rules"), allow_opacity=True)