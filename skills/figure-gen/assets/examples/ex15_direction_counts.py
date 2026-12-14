"""ex15 - stacked direction counts with the label outside the bar.

Rules exercised:

* three segments - higher in A (first colour), higher in B (second colour),
  not significant (grey) - every segment gets its fill + a matching 0.5 pt edge
  (no white separators: the outlines already split them);
* the counts are printed as ONE compact label at the outer end of the bar
  (`A / B / n.s.`, e.g. `28/37/62`) instead of numbers inside the segments,
  which overlap as soon as a segment is narrow;
* fixed hbar geometry (4.5 mm / 6.0 mm pitch), grey baseline, x axis with ~1/3
  head-room so the longest label stays inside the canvas.
"""

import os
import sys

sys.path.insert(0, os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")))
import figure_gen_template as ft          # noqa: E402
import figure_gen_palette as fp           # noqa: E402
from matplotlib.lines import Line2D   # noqa: E402

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "out")
LW = fp.SVG["stroke_pt"]
FS = 8

# Keep each total attached to its module through sorting.
# module, higher in A, higher in B, total tested
ROWS = [("Module 1", 20, 1, 24), ("Module 2", 13, 0, 15), ("Module 3", 9, 0, 10),
        ("Module 4", 4, 5, 12), ("Module 5", 1, 6, 12), ("Module 6", 2, 3, 14)]
ROWS.sort(key=lambda row: row[1] - row[2], reverse=True)
labels, n_a, n_b, TOTALS = zip(*ROWS)
n_ns = [total - a - b for _, a, b, total in ROWS]
if min(*n_a, *n_b, *n_ns) < 0:
    raise ValueError("Negative module count or total smaller than the sum of A and B")

panel_h, thickness, ylim = ft.hbar_geometry(len(ROWS))
gutter = max(ft.label_mm(l) for l in labels) + 2.0
W, H = gutter + 46.0 + 10.0, panel_h + 26.0
fig = ft.new_figure(W, H)
ax = ft.panel(fig, W, H, left=gutter, bottom=23.0, width=46.0, height=panel_h)

xmax = max(TOTALS) * 1.34
ypos = range(len(ROWS))[::-1]
for yi, a, b, ns in zip(ypos, n_a, n_b, n_ns):
    ax.barh(yi, a, height=thickness, color=fp.SERIES["blue"]["fill"],
            edgecolor=fp.SERIES["blue"]["edge"], linewidth=LW, zorder=3)
    ax.barh(yi, b, left=a, height=thickness, color=fp.SERIES["magenta"]["fill"],
            edgecolor=fp.SERIES["magenta"]["edge"], linewidth=LW, zorder=3)
    if ns > 0:
        ax.barh(yi, ns, left=a + b, height=thickness, color=fp.SERIES["grey"]["fill"],
                edgecolor=fp.SERIES["grey"]["edge"], linewidth=LW, zorder=2)
    ax.text(a + b + ns + 0.02 * xmax, yi, "%d/%d/%d" % (a, b, ns), ha="left",
            va="center", fontsize=FS, color="#555555")

ax.set_xlim(0, xmax)
ax.set_ylim(*ylim)
ax.set_yticks(list(ypos))
ax.set_yticklabels(labels, fontsize=FS)
ax.set_xlabel("genes higher in A / B / n.s.", fontsize=10)
for side in ("top", "right", "left"):
    ax.spines[side].set_visible(False)
ax.spines["bottom"].set_color("#555555")
ax.spines["bottom"].set_linewidth(LW)
ax.tick_params(axis="x", direction="out", length=2.8, width=LW, labelsize=FS, pad=2.0)
ax.tick_params(axis="y", length=0, pad=1.5)

handles = [Line2D([], [], marker="s", linestyle="none", markersize=5,
                  markerfacecolor=p["fill"], markeredgecolor=p["edge"],
                  markeredgewidth=LW, label=lab)
           for lab, p in (("higher in A", fp.SERIES["blue"]),
                          ("higher in B", fp.SERIES["magenta"]),
                          ("not significant", fp.SERIES["grey"]))]
fig.legend(handles=handles, loc="lower right", frameon=False, fontsize=FS, ncol=2,
          handletextpad=0.4, labelspacing=0.25, borderpad=0.2,
          bbox_to_anchor=(0.98, 0.02))
ft.save(fig, os.path.join(OUT, "ex15_direction_counts"))
