"""ex15 - stacked direction counts with the label OUTSIDE the bar (2026-10-13).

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
import figgen_template as ft          # noqa: E402
import figgen_palette as fp           # noqa: E402
from matplotlib.lines import Line2D   # noqa: E402

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "out")
LW = fp.SVG["stroke_pt"]
FS = 8

# module, higher in A, higher in B
ROWS = [("Acid hydrolases", 20, 1), ("Membrane proteins", 13, 0),
        ("Neonatal uptake", 9, 0), ("Cytoskeleton", 4, 5),
        ("Lipid egress", 1, 6), ("Myeloid reference", 2, 3)]
ROWS = sorted(ROWS, key=lambda r: r[1] - r[2], reverse=True)   # A side on top

TOTALS = [24, 15, 10, 12, 12, 14]           # genes tested per module
labels = [r[0] for r in ROWS]
n_a = [r[1] for r in ROWS]
n_b = [r[2] for r in ROWS]
n_ns = [t - a - b for t, (_, a, b) in zip(TOTALS, ROWS)]

panel_h, thickness, ylim = ft.hbar_geometry(len(ROWS))
gutter = max(ft.label_mm(l) for l in labels) + 2.0
W, H = gutter + 46.0 + 10.0, panel_h + 22.0
fig = ft.new_figure(W, H)
ax = ft.panel(fig, W, H, left=gutter, bottom=16.0, width=46.0, height=panel_h)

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
ax.legend(handles=handles, loc="lower right", frameon=False, fontsize=FS, ncol=1,
          handletextpad=0.4, labelspacing=0.25, borderpad=0.2,
          bbox_to_anchor=(1.02, -0.04))
ft.save(fig, os.path.join(OUT, "ex15_direction_counts"))
