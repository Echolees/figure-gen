"""ex18 - one key and one caption make a single figure self-explanatory (2026-10-13).

Rules exercised:

* the colour key ("higher in A" / "higher in B") sits in the empty corner the
  data leaves free - the bars run left at the top and right at the bottom, so
  the key goes to the top right, clear of the axis and of the data;
* a one-line caption at the foot of the canvas states what the numbers are,
  so the file can be read without the manuscript caption;
* the caption band (``ft.caption_band_mm()``) is added to the bottom margin
  *before* the axes are placed, so the caption can never collide with the axis
  title or the tick labels;
* a series of such figures repeats the SAME caption line and the SAME key -
  the caption belongs to the series, not to one panel.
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

# module, mean log2 fold change (positive = higher in B, negative = higher in A)
ROWS = [("Sterol efflux", -2.49), ("Esterification", -1.20), ("Bile acid export", -0.83),
        ("Sterol sensing", 0.14), ("Hedgehog signalling", 0.86),
        ("Synthesis, late steps", 2.40)]

CAPTION_TEXT = "values = mean log$_2$ FC (B / A); one caption for the whole series"

labels = [r[0] for r in ROWS]
values = [r[1] for r in ROWS]
colours = [fp.SERIES["blue"] if v <= 0 else fp.SERIES["magenta"] for v in values]

panel_h, thickness, ylim = ft.hbar_geometry(len(ROWS))
gutter = max(ft.label_mm(l) for l in labels) + 2.0
cap_mm = ft.caption_band_mm(CAPTION_TEXT)          # reserve the caption band first
W = gutter + 46.0 + 10.0
H = panel_h + 13.0 + cap_mm + 3.0
fig = ft.new_figure(W, H)
ax = ft.panel(fig, W, H, left=gutter, bottom=13.0 + cap_mm, width=46.0, height=panel_h)

span = max(abs(v) for v in values) * 1.30
ypos = list(range(len(ROWS)))[::-1]
for yi, val, col in zip(ypos, values, colours):
    ax.barh(yi, val, height=thickness, color=col["fill"], edgecolor=col["edge"],
            linewidth=LW, zorder=3)
    off = 0.02 * span
    ax.text(val + (off if val >= 0 else -off), yi, "%+.1f" % val,
            ha="left" if val >= 0 else "right", va="center", fontsize=FS,
            color="#555555", zorder=4)

ax.axvline(0, color="#555555", lw=LW, zorder=2)
ax.set_ylim(*ylim)
ax.set_xlim(-span, span)
ax.set_yticks(ypos)
ax.set_yticklabels(labels, fontsize=FS)
ax.set_xlabel("mean log$_2$ FC (B / A)", fontsize=10)
for side in ("top", "right", "left"):
    ax.spines[side].set_visible(False)
ax.spines["bottom"].set_color("#555555")
ax.spines["bottom"].set_linewidth(LW)
ax.tick_params(axis="x", direction="out", length=2.8, width=LW, labelsize=FS, pad=2.0)
ax.tick_params(axis="y", length=0, pad=1.5)

# the key goes into the corner the data leaves free
handles = [Line2D([], [], marker="s", linestyle="none", markersize=5,
                  markerfacecolor=p["fill"], markeredgecolor=p["edge"],
                  markeredgewidth=LW, label=lab)
           for lab, p in (("higher in A", fp.SERIES["blue"]),
                          ("higher in B", fp.SERIES["magenta"]))]
ax.legend(handles=handles, loc="upper right", frameon=False, fontsize=FS, ncol=1,
          handletextpad=0.4, labelspacing=0.25, borderpad=0.2)

ft.caption(fig, W, H, CAPTION_TEXT)
ft.save(fig, os.path.join(OUT, "ex18_caption_and_key"))
