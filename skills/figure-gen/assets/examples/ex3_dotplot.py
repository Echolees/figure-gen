"""ex3 - enrichment dot plot, three near-square panels + size legend.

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

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "out")
DOT = fp.DOTS
FS = 8

# Synthetic input fields: direction, term, hit count and adjusted p-value.
ONTOLOGIES = ["I", "II", "III"]
# 6 terms per direction (12 rows) - same density as a real enrichment panel; a sparse
# 6-row example made the panels look empty and unreadable
TERMS = {
    "I": [("UP", "process 01", 119, 3.98e-31),
           ("UP", "process 02", 108, 1.58e-30),
           ("UP", "process 03", 96, 6.31e-29),
           ("UP", "process 04", 74, 1e-27),
           ("UP", "process 05", 71, 1.58e-27),
           ("DN", "process 06", 96, 6.31e-27),
           ("DN", "process 07", 88, 2e-26),
           ("DN", "process 08", 61, 1e-25),
           ("DN", "process 09", 55, 2.51e-25),
           ("DN", "process 10", 92, 5.01e-25),
           ("UP", "process 11", 84, 1.26e-24),
           ("DN", "process 12", 58, 7.94e-23)],
    "II": [("UP", "process 13", 41, 7.94e-32),
           ("UP", "process 14", 37, 2e-31),
           ("UP", "process 15", 34, 5.01e-31),
           ("UP", "process 16", 44, 2.51e-29),
           ("UP", "process 17", 52, 5.01e-28),
           ("UP", "process 18", 29, 3.16e-27),
           ("DN", "process 19", 88, 1e-25),
           ("DN", "process 20", 44, 6.31e-25),
           ("DN", "process 21", 33, 2e-24),
           ("DN", "process 22", 31, 1e-23),
           ("DN", "process 23", 39, 1.58e-22),
           ("DN", "process 24", 36, 7.94e-22)],
    "III": [("UP", "process 25", 172, 1e-32),
           ("UP", "process 26", 141, 7.94e-31),
           ("UP", "process 27", 132, 6.31e-30),
           ("UP", "process 28", 39, 5.01e-29),
           ("UP", "process 29", 33, 1.26e-28),
           ("UP", "process 30", 47, 7.94e-28),
           ("DN", "process 31", 96, 6.31e-27),
           ("DN", "process 32", 78, 2.51e-26),
           ("DN", "process 33", 55, 1.26e-25),
           ("DN", "process 34", 51, 2e-24),
           ("DN", "process 35", 45, 1.26e-23),
           ("DN", "process 36", 29, 3.98e-23)],
}

# Measure the labels on 40 mm squares before laying out the full column.
body = 40.0
fig = ft.new_figure(body, body)
panels = []
counts_all = [c for rows in TERMS.values() for _, _, c, _ in rows]
c_min, c_max = min(counts_all), max(counts_all)


adjusted = np.array([row[3] for rows in TERMS.values() for row in rows])
if not np.all((adjusted > 0) & (adjusted <= 1)):
    raise ValueError("Supply adjusted p-values in (0, 1], with full precision for small values")
xlim = ft.dot_limits(-np.log10(adjusted))
for ont in ONTOLOGIES:
    rows = TERMS[ont]
    ax = ft.panel(fig, body, body, left=0, bottom=0, width=body, height=body)
    panels.append(ax)
    y = np.arange(len(rows))[::-1]
    for yi, (direction, term, count, padj) in zip(y, rows):
        pastel = fp.PASTELS["yellow"] if direction == "UP" else fp.PASTELS["blue"]
        size = ft.dot_sizes([count], c_min, c_max)[0]
        x = -np.log10(padj)
        ax.scatter([x], [yi], s=size, facecolor=pastel["fill"],
                   edgecolor=pastel["edge"], linewidths=DOT["edge_lw"], zorder=3)
    ax.set_yticks(y)
    ax.set_yticklabels([ft.wrap_label(f"{d} | {t}", width=30, max_lines=3) for d, t, _, _ in rows], fontsize=FS)
    ax.set_ylim(-0.7, len(rows) - 0.3)
    # leave room for the marker radius so the outermost dot is never clipped
    ax.set_xlim(*xlim)
    ax.set_xlabel("$-\\log_{10}$ adjusted $p$", fontsize=10)
    ft.finish(ax, frame="L")
    ax.text(1.0, 1.0, "Set %s" % ont, transform=ax.transAxes, fontsize=FS,
            ha="right", va="bottom", color="#404040")

# compact legend: both rows right-aligned to the plot edge, in the bottom margin
W, H, right = ft.fit_dot_column(fig, panels)
counts = sorted({c_min, int(round((c_min + c_max) / 2)), c_max})
ft.legend_strip(fig, W, H, right_mm=right, bottom_mm=0,
                direction_items=[("up", fp.PASTELS["yellow"]),
                                 ("down", fp.PASTELS["blue"])],
                size_counts=counts,
                size_values=[float(ft.dot_sizes([c], c_min, c_max)[0]) for c in counts],
                fontsize=FS)

ft.save(fig, os.path.join(OUT, "ex3_dotplot"))
