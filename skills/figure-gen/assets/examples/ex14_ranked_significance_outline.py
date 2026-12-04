"""ex14 - ranked bars whose outline encodes significance (NES-style).

Rules exercised:

* fill = direction (first colour for positive, second colour for negative),
  **outline style = significance**: solid for FDR < 0.05, dashed otherwise.
  Never grey-fill a whole figure just because nothing passes FDR - the direction
  is still the result.
* fixed hbar geometry (4.5 mm bars, 6.0 mm pitch), black baseline, value labels
  outside the bar end, legend as a two-row strip, no title.

Canvas: 65 mm wide (bar area) + label gutter + value-label margin.
"""

import os
import sys

sys.path.insert(0, os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")))
import figure_gen_template as ft          # noqa: E402
import figure_gen_palette as fp           # noqa: E402
from matplotlib.lines import Line2D   # noqa: E402
from matplotlib.patches import Patch  # noqa: E402

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "out")
LW = fp.SVG["stroke_pt"]
FS = 8

# name, effect size (positive = higher in group A), FDR
SETS = [("Pathway 01", 1.61, 0.004), ("Pathway 02", 1.42, 0.021),
        ("Pathway 03", 1.13, 0.240), ("Pathway 04", 0.86, 0.610),
        ("Pathway 05", 0.42, 0.930), ("Pathway 06", -0.31, 0.980),
        ("Pathway 07", -0.77, 0.880), ("Pathway 08", -1.05, 0.410),
        ("Pathway 09", -1.34, 0.130), ("Pathway 10", -1.72, 0.062)]
SETS = sorted(SETS, key=lambda r: r[1], reverse=True)   # A-side on top

labels = [r[0] for r in SETS]
values = [r[1] for r in SETS]
panel_h, thickness, ylim = ft.hbar_geometry(len(SETS))
gutter = max(ft.label_mm(l) for l in labels) + 2.0
W, H = gutter + 46.0 + 10.0, panel_h + 20.0
fig = ft.new_figure(W, H)
ax = ft.panel(fig, W, H, left=gutter, bottom=14.0, width=46.0, height=panel_h)

span = max(abs(v) for v in values) * 1.30
ypos = range(len(SETS))[::-1]
for yi, (label, value, fdr) in zip(ypos, SETS):
    pastel = fp.SERIES["blue"] if value >= 0 else fp.SERIES["magenta"]
    ax.barh(yi, value, height=thickness, color=pastel["fill"], edgecolor=fp.INK,
            linestyle=fp.SIGNIFICANCE_LINESTYLE[fdr < 0.05], linewidth=LW, zorder=3)
    off = 0.02 * span
    ax.text(value + off if value >= 0 else value - off, yi, "%+.2f" % value,
            ha="left" if value >= 0 else "right", va="center", fontsize=FS,
            color=fp.INK)

ax.axvline(0, color=fp.INK, lw=LW, zorder=2)
ax.set_xlim(-span, span)
ax.set_ylim(*ylim)
ax.set_yticks(list(ypos))
ax.set_yticklabels(labels, fontsize=FS)
ax.set_xlabel("effect size (positive = higher in A)", fontsize=10)
for side in ("top", "right", "left"):
    ax.spines[side].set_visible(False)
ax.spines["bottom"].set_color(fp.INK)
ax.spines["bottom"].set_linewidth(LW)
ax.tick_params(axis="x", direction="out", length=2.8, width=LW, labelsize=FS, pad=2.0)
ax.tick_params(axis="y", length=0, pad=1.5)

# two-row legend: direction on top, significance below
handles = [Line2D([], [], marker="s", linestyle="none", markersize=5,
                  markerfacecolor=fp.SERIES["blue"]["fill"],
                  markeredgecolor=fp.SERIES["blue"]["edge"], markeredgewidth=LW,
                  label="higher in A"),
           Line2D([], [], marker="s", linestyle="none", markersize=5,
                  markerfacecolor=fp.SERIES["magenta"]["fill"],
                  markeredgecolor=fp.SERIES["magenta"]["edge"], markeredgewidth=LW,
                  label="higher in B"),
           Patch(facecolor=fp.SERIES["blue"]["fill"], edgecolor=fp.INK,
                 linewidth=LW, linestyle=fp.SIGNIFICANCE_LINESTYLE[True], label="FDR < 0.05"),
           Patch(facecolor=fp.SERIES["blue"]["fill"], edgecolor=fp.INK,
                 linewidth=LW, linestyle=fp.SIGNIFICANCE_LINESTYLE[False], label="FDR \u2265 0.05")]
leg = ax.legend(handles=handles, loc="lower right", frameon=False, fontsize=FS,
                ncol=1, handletextpad=0.4, labelspacing=0.25, borderpad=0.2,
                bbox_to_anchor=(1.02, -0.02))
ft.save(fig, os.path.join(OUT, "ex14_ranked_significance_outline"))
