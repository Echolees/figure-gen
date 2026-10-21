"""ex3 - enrichment dot plot, three near-square panels + size legend (130 x 195 mm).

Demonstrates: square plot areas, long category labels in the left gutter,
dot area mapped from Count (12-50 pt^2), 3-step size legend, pastel up/down
colours, L-frame axes.
"""

import os
import sys

import numpy as np

sys.path.insert(0, os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")))
import figure_gen_template as ft          # noqa: E402
import figure_gen_palette as fp           # noqa: E402
from matplotlib.lines import Line2D   # noqa: E402

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "out")
DOT = fp.DOTS
FS = 8

ONTOLOGIES = ["I", "II", "III"]
# 6 terms per direction (12 rows) - same density as a real enrichment panel; a sparse
# 6-row example made the panels look empty and unreadable
TERMS = {
    "I": [("UP", "process 01", 119),
           ("UP", "process 02", 108),
           ("UP", "process 03", 96),
           ("UP", "process 04", 74),
           ("UP", "process 05", 71),
           ("DN", "process 06", 96),
           ("DN", "process 07", 88),
           ("DN", "process 08", 61),
           ("DN", "process 09", 55),
           ("DN", "process 10", 92),
           ("UP", "process 11", 84),
           ("DN", "process 12", 58)],
    "II": [("UP", "process 13", 41),
           ("UP", "process 14", 37),
           ("UP", "process 15", 34),
           ("UP", "process 16", 44),
           ("UP", "process 17", 52),
           ("UP", "process 18", 29),
           ("DN", "process 19", 88),
           ("DN", "process 20", 44),
           ("DN", "process 21", 33),
           ("DN", "process 22", 31),
           ("DN", "process 23", 39),
           ("DN", "process 24", 36)],
    "III": [("UP", "process 25", 172),
           ("UP", "process 26", 141),
           ("UP", "process 27", 132),
           ("UP", "process 28", 39),
           ("UP", "process 29", 33),
           ("UP", "process 30", 47),
           ("DN", "process 31", 96),
           ("DN", "process 32", 78),
           ("DN", "process 33", 55),
           ("DN", "process 34", 51),
           ("DN", "process 35", 45),
           ("DN", "process 36", 29)],
}

# vertical overflow: width stays 130 mm (2 units), height is what the three
# stacked 12-row panels plus their x-axis labels actually need
W, H = 130.0, 195.0
body = 40.0
# bottom row, middle row, top row - the top row leaves room for its caption
LAYOUT = {"I": (60.0, 152.0), "II": (60.0, 88.0), "III": (60.0, 24.0)}
fig = ft.new_figure(W, H)
counts_all = [c for rows in TERMS.values() for _, _, c in rows]
c_min, c_max = min(counts_all), max(counts_all)


def short_label(text, limit=24):
    """Keep 8 pt category labels inside the ~37 mm left gutter."""
    if len(text) <= limit:
        return text
    return text[:limit].rsplit(" ", 1)[0].rstrip(",;") + "\u2026"


for k, ont in enumerate(ONTOLOGIES):
    rows = TERMS[ont]
    left, bottom = LAYOUT[ont]
    ax = ft.panel(fig, W, H, left=left, bottom=bottom, width=body, height=body)
    y = np.arange(len(rows))[::-1]
    xs = []
    for yi, (direction, term, count) in zip(y, rows):
        pastel = fp.PASTELS["yellow"] if direction == "UP" else fp.PASTELS["blue"]
        size = ft.dot_sizes([count], c_min, c_max)[0]
        # stand-in for -log10(padj): saturated curve, stays inside the axis
        x = 16 + 22 * (count / float(c_max)) ** 0.5
        xs.append(x)
        ax.scatter([x], [yi], s=size, facecolor=pastel["fill"],
                   edgecolor=pastel["edge"], linewidths=DOT["edge_lw"], zorder=3)
    ax.set_yticks(y)
    ax.set_yticklabels(["%s | %s" % (d, short_label(t)) for d, t, _ in rows], fontsize=FS)
    ax.set_ylim(-0.7, len(rows) - 0.3)
    # leave room for the marker radius so the outermost dot is never clipped
    ax.set_xlim(0, max(xs) * 1.12)
    ax.set_xlabel("$-\\log_{10}$ adjusted $p$", fontsize=10)
    ft.finish(ax, frame="L")
    ax.text(1.0, 1.0, "Set %s" % ont, transform=ax.transAxes, fontsize=FS,
            ha="right", va="bottom", color="#404040")

# compact legend: both rows right-aligned to the plot edge, in the bottom margin
counts = [c_min, int(round((c_min + c_max) / 2)), c_max]
ft.legend_strip(fig, W, H, right_mm=126.0, bottom_mm=2.0,
                direction_items=[("up", fp.PASTELS["yellow"]),
                                 ("down", fp.PASTELS["blue"])],
                size_counts=counts,
                size_values=[float(ft.dot_sizes([c], c_min, c_max)[0]) for c in counts],
                fontsize=FS)

ft.save(fig, os.path.join(OUT, "ex3_dotplot"))
