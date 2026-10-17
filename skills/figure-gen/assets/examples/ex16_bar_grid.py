"""ex16 - small-multiple grid of horizontal bar panels (module x top genes).

Rules exercised (2026-10-13):

* the bar thickness is the fixed 4.5 mm from `BAR` - **never scaled to fit a
  cell**: the cell height follows the row count and the whole canvas grows;
* the column count is chosen automatically: among the layouts that keep the
  whole figure inside 1:2 ... 2:1, take the one closest to square;
* panel titles wrap on word boundaries (max 3 lines) and every wrapped line
  stays inside its column - a long title must not widen the canvas;
* one shared x-axis title, per-panel value labels in #555555, no titles.
"""

import math
import os
import sys

import numpy as np

sys.path.insert(0, os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")))
import figure_gen_template as ft          # noqa: E402
import figure_gen_palette as fp           # noqa: E402

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "out")
LW = fp.SVG["stroke_pt"]
FS = 8
rng = np.random.default_rng(11)

MODULES = ["Placeholder module title one",
           "Placeholder module title two with a longer wording",
           "Placeholder module title three",
           "Placeholder module title four",
           "Placeholder module title five",
           "Placeholder module title six",
           "Placeholder module title seven",
           "Placeholder module title eight"]
PANELS = []
for name in MODULES:
    n = int(rng.integers(4, 9))
    genes = ["Gene%d" % (i + 1) for i in range(n)]
    values = np.round(rng.normal(0, 3.0, n), 1)
    order = np.argsort(values)[::-1]           # positive values on top
    PANELS.append((name, [genes[i] for i in order], list(values[order])))


def colour(v):
    return fp.SERIES["blue"] if v >= 0 else fp.SERIES["magenta"]


title_mm = 3.6 * 2                            # two title lines
tick_mm, bottom_mm = 9.0, 12.0
panel_hs = [ft.hbar_geometry(len(p[1]))[0] for p in PANELS]
cell_w = 74.0
cell_hs = [h + title_mm + tick_mm for h in panel_hs]


def shape(n_cols):
    n_rows = int(math.ceil(len(PANELS) / n_cols))
    rh = [max(cell_hs[r * n_cols:(r + 1) * n_cols]) for r in range(n_rows)]
    return n_rows, rh, 4.0 + n_cols * cell_w + (n_cols - 1) * 6.0, \
        6.0 + sum(rh) + (n_rows - 1) * 9.0 + bottom_mm


best, cols = None, 3
for cand in range(1, len(PANELS) + 1):
    _, _, W_, H_ = shape(cand)
    if max(W_, H_) / min(W_, H_) > 2.0:
        continue
    score = abs(math.log(W_ / H_))
    if best is None or score < best:
        best, cols = score, cand
rows, row_h, W, H = shape(cols)

fig = ft.new_figure(W, H)
y_top = H - 6.0
for i, (title, labels, values) in enumerate(PANELS):
    r, c = divmod(i, cols)
    left = 4.0 + c * (cell_w + 6.0)
    gutter = max(ft.label_mm(l) for l in labels) + 2.0
    plot_h = panel_hs[i]
    band_bottom = y_top - row_h[r]
    ax = ft.panel(fig, W, H, left=left + gutter, bottom=band_bottom + tick_mm,
                  width=cell_w - gutter - 4.0, height=plot_h)
    height, thickness, ylim = ft.hbar_geometry(len(labels))
    span = max(abs(v) for v in values) * 1.34
    ypos = range(len(labels))[::-1]
    for yi, val, gene in zip(ypos, values, labels):
        pastel = colour(val)
        ax.barh(yi, val, height=thickness, color=pastel["fill"],
                edgecolor=pastel["edge"], linewidth=LW, zorder=3)
        ax.text(val + (0.02 * span if val >= 0 else -0.02 * span), yi,
                "%+.1f" % val, ha="left" if val >= 0 else "right", va="center",
                fontsize=FS, color="#555555")
    ax.axvline(0, color="#555555", lw=LW, zorder=2)
    ax.set_xlim(-span, span)
    ax.set_ylim(*ylim)
    ax.set_yticks(list(ypos))
    ax.set_yticklabels(labels, fontsize=FS)
    for side in ("top", "right", "left"):
        ax.spines[side].set_visible(False)
    ax.spines["bottom"].set_color("#555555")
    ax.spines["bottom"].set_linewidth(LW)
    ax.tick_params(axis="x", direction="out", length=2.8, width=LW, labelsize=FS, pad=2.0)
    ax.tick_params(axis="y", length=0, pad=1.5)
    fig.text(left / W, (band_bottom + plot_h + tick_mm + 1.0) / H,
             ft.wrap_label(title, 30, 2), fontsize=FS, ha="left", va="bottom",
             color="black", linespacing=1.25)
    if c == cols - 1 or i == len(PANELS) - 1:
        y_top -= row_h[r] + 9.0
fig.text(0.5, 2.0 / H, "log$_2$ fold change", fontsize=10, ha="center",
         va="bottom", color="black")
ft.save(fig, os.path.join(OUT, "ex16_bar_grid"))
