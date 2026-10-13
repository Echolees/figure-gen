"""ex19 - grouped bars with within-group comparison rules (65.7 x 65 mm).

Rules exercised (2026-10-13, from a real qPCR figure that took four review
rounds to get right):

* `bar_geometry(3, 3)` sizes the panel from the bar constants - three age groups
  with three tissue bars each are 50.7 mm wide, and the returned xlim covers the
  **outermost bar of every group**;
* every rule connects exactly the two bars whose p-value it reports, and its
  height comes from `ft.group_clearance()`: the tallest **drawn** element (bar top,
  SD whisker or jittered marker) of **every bar the rule passes over** - a rule
  that only clears the two bars it joins cuts straight through the one in between;
* `ft.stack_rules()` lifts overlapping rules one star block at a time and returns
  the head-room the axis needs, so a label never touches the rule above it;
* stars are anchored on their glyph ink (`ft.star_ink`), i.e. they sit 0.25 mm
  above their rule instead of floating over it.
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

AGES = ["10 day", "1 month", "1 year"]
TISSUES = [("Duodenum", fp.PAIRS["blue"], fp.SERIES["blue"]),
           ("Jejunum", fp.PAIRS["orange"], fp.SERIES["orange"]),
           ("Liver", fp.PAIRS["green"], fp.SERIES["green"])]
# mean expression per age x tissue, and the stars the test returned for the
# three tissue pairs inside each age group
MEANS = {(0, 0): 0.23, (0, 1): 0.19, (0, 2): 1.13,
         (1, 0): 0.19, (1, 1): 0.54, (1, 2): 0.72,
         (2, 0): 0.07, (2, 1): 0.42, (2, 2): 1.08}
STARS = {0: {(0, 1): "**", (0, 2): "***", (1, 2): "***"},
         1: {(0, 1): "*", (0, 2): "**"},
         2: {(0, 1): "**", (0, 2): "***", (1, 2): "***"}}

panel_w, bar_w, bar_step, xlim = ft.bar_geometry(len(AGES), len(TISSUES))
left, right = 13.0, 2.0
W, H = left + panel_w + right, 65.0
cap = ft.caption_band_mm("bars = mean $\\pm$ SD, points = replicates ($n$ = 3)")
fig = ft.new_figure(W, H)
ax = ft.panel(fig, W, H, left=left, bottom=10.5 + cap, width=panel_w,
              height=fp.BAR["panel_height_mm"])
rng = np.random.default_rng(19)

starts = {}                            # (group, series) -> (mean, sd, drawn top)
for group, age in enumerate(AGES):
    for series, ((tissue, colour, point)) in enumerate(TISSUES):
        vals = rng.normal(MEANS[(group, series)], 0.09 * (1 + group), 3)
        vals = np.abs(vals)
        xpos = group + (series - 1) * bar_step
        mean, sd = float(vals.mean()), float(vals.std(ddof=1))
        ax.bar(xpos, mean, width=bar_w, color=colour["fill"],
               edgecolor=colour["edge"], linewidth=LW, zorder=2)
        ax.scatter(xpos + rng.normal(0.0, 0.06, vals.size), vals, s=16,
                   facecolor=point["fill"], edgecolor=point["edge"],
                   linewidths=LW, alpha=0.85, zorder=3)
        ax.errorbar(xpos, mean, yerr=sd, fmt="none", ecolor=colour["edge"],
                    elinewidth=LW, capsize=1.5, capthick=LW, zorder=4)
        starts[(group, series)] = (mean, sd, float(vals.max()))

positions = [group + (series - 1) * bar_step for group in range(len(AGES))
             for series in range(len(TISSUES))]

MM_PER_UNIT_EPS = 0.0                  # filled in below, once the axis is known
top0 = max(mean + sd for mean, sd, _ in starts.values()) * 1.08
ylim_top = 0.5 * math.ceil(top0 / 0.5)
for _ in range(4):                     # grow the axis until the rules fit
    unit = fp.BAR["panel_height_mm"] / ylim_top
    tops = [max(mean + sd, peak + MARKER_MM / unit)
            for mean, sd, peak in starts.values()]
    spans = [(group + (i - 1) * bar_step, group + (j - 1) * bar_step)
             for group in STARS for (i, j) in STARS[group]]
    floors = [ft.group_clearance(positions, tops, x1, x2, pad_mm=0.0)
              for x1, x2 in spans]
    ys, head_mm = ft.stack_rules(spans, floors, unit)
    needed = max(floors) + head_mm / unit
    if needed <= ylim_top:
        break
    ylim_top = 0.5 * math.ceil(needed / 0.5)

for (x1, x2), y, (group, (i, j)) in zip(spans, ys,
                                        [(g, p) for g in STARS for p in STARS[g]]):
    ft.sig_compare(ax, x1, x2, y, STARS[group][(i, j)], fontsize=FS)

ax.set_xlim(*xlim)
ax.set_ylim(0, ylim_top)
ax.set_yticks(np.arange(0.0, ylim_top + 1e-9, 0.5))
ax.set_xticks(range(len(AGES)))
ax.set_xticklabels(AGES, fontsize=FS)
ax.set_xlabel("Age", fontsize=10)
ax.set_ylabel("relative mRNA", fontsize=10)
ft.finish(ax, frame="L", fontsize=FS)

ft.legend_rows(fig, W, H, right_mm=left + panel_w, bottom_mm=H - 6.7,
               rows=[[(t, c) for t, c, _ in TISSUES]], fontsize=FS)
ft.caption(fig, W, H, "bars = mean $\\pm$ SD, points = replicates ($n$ = 3)\n"
                      "rules = compared pairs (Tukey HSD within age)")
ft.save(fig, os.path.join(OUT, "ex19_grouped_bar_rules"), allow_opacity=True)