"""ex3 - enrichment dot plot, three near-square panels + size legend (115 x 210 mm).

Demonstrates: square plot areas, long category labels in the left gutter,
dot area mapped from Count (8-34 pt^2), 3-step size legend, pastel up/down
colours, L-frame axes.
"""

import os
import sys

import numpy as np

sys.path.insert(0, os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")))
import figgen_template as ft          # noqa: E402
import figgen_palette as fp           # noqa: E402
from matplotlib.lines import Line2D   # noqa: E402

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "out")
DOT = fp.DOTS
FS = 8

ONTOLOGIES = ["BP", "CC", "MF"]
# 6 terms per direction (12 rows) - same density as a real GO panel; a sparse
# 6-row example made the panels look empty and unreadable
TERMS = {
    "BP": [("UP", "leukocyte cell-cell adhesion", 119),
           ("UP", "regulation of T cell activation", 108),
           ("UP", "leukocyte proliferation", 96),
           ("UP", "fatty acid metabolic process", 74),
           ("UP", "lymphocyte proliferation", 71),
           ("DN", "extracellular matrix organization", 96),
           ("DN", "renal system development", 88),
           ("DN", "mesenchyme development", 61),
           ("DN", "kidney development", 55),
           ("DN", "extracellular structure organization", 92),
           ("UP", "leukocyte cell-cell adhesion reg.", 84),
           ("DN", "extracellular encapsulating structure", 58)],
    "CC": [("UP", "oxidoreductase complex", 41),
           ("UP", "myelin sheath", 37),
           ("UP", "immunoglobulin complex", 34),
           ("UP", "apical plasma membrane", 44),
           ("UP", "cluster of actin-based cell projections", 52),
           ("UP", "brush border", 29),
           ("DN", "collagen-containing extracellular matrix", 88),
           ("DN", "basement membrane", 44),
           ("DN", "collagen trimer", 33),
           ("DN", "sarcolemma", 31),
           ("DN", "cell leading edge", 39),
           ("DN", "membrane microdomain", 36)],
    "MF": [("UP", "active transmembrane transporter activity", 172),
           ("UP", "secondary active transmembrane transporter", 141),
           ("UP", "active monoatomic ion transmembrane transporter", 132),
           ("UP", "antigen binding", 39),
           ("UP", "lyase activity", 33),
           ("UP", "non-membrane spanning protein tyrosine kinase", 47),
           ("DN", "extracellular matrix structural constituent", 96),
           ("DN", "growth factor binding", 78),
           ("DN", "extracellular matrix binding", 55),
           ("DN", "glycosaminoglycan binding", 51),
           ("DN", "cell adhesion molecule binding", 45),
           ("DN", "heparin binding", 29)],
}

# vertical overflow: width stays 130 mm (2 units), height is what the three
# stacked 12-row panels plus their x-axis labels actually need
W, H = 130.0, 195.0
body = 40.0
LAYOUT = {"BP": (60.0, 154.0), "CC": (60.0, 90.0), "MF": (60.0, 26.0)}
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
    ax.set_xlabel("$-\\log_{10}$ BH-adjusted $p$", fontsize=10)
    ft.finish(ax, frame="L")
    ax.text(1.0, 1.06, "GO %s" % ont, transform=ax.transAxes, fontsize=FS,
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
