"""ex20 - whole-cell pathway map: one card per pathway inside its compartment.

Rules exercised (full-cell overview type, first used for a jejunal epithelium
10 day vs 1 month comparison, 2026-10-20):

* the cell is drawn once - a rounded plasma membrane with a plain lumen strip
  above it (no brush-border tick marks) - and every compartment is a grey panel
  whose size follows from its card grid, so nothing is stretched to fill
  leftover space;
* one card per pathway: **fill = direction** (blue = higher in the first group /
  positive NES, magenta = higher in the second), **outline = significance**
  (black = FDR < 0.05, grey = FDR >= 0.05, the same rule as the ranked bars),
  and the value is printed inside the card as `NES +x.xx`;
* compartments are identified by their titles alone: no organelle glyphs, so the
  cards (the data) own all the visual weight;
* two key rows (direction, significance) plus a caption sit OUTSIDE the cell in
  the bottom band, which is reserved before anything is drawn;
* a partially filled last row is centred under the full rows above it.
"""

import os
import sys

import numpy as np
from matplotlib.patches import FancyBboxPatch

sys.path.insert(0, os.path.normpath(os.path.join(
    os.path.dirname(os.path.abspath(__file__)), "..")))
import figure_gen_palette as fp          # noqa: E402
import figure_gen_template as ft         # noqa: E402

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "out")
LW, FS, FS_AX = fp.SVG["stroke_pt"], fp.SVG["font_tick"], fp.SVG["font_axis"]
BLUE, SECOND, GREY = fp.SERIES["blue"], fp.SERIES["magenta"], fp.SERIES["grey"]

# --------------------------------------------------------------------------
# layout constants (mm).  The canvas is derived from them, never rounded up.
# --------------------------------------------------------------------------
CARD_W, CARD_H = 36.0, 11.5          # one pathway card
COL_GAP, ROW_GAP = 2.6, 2.4          # card to card
PAD, TITLE_H, TRAY_GAP = 2.5, 6.5, 3.2
CELL_PAD, MARGIN = 3.0, 5.0          # membrane to tray / canvas to membrane
TOP_BAND, BOTTOM_BAND = 8.0, 22.0    # lumen strip / key and caption band
LABEL_WRAP = 22                      # characters that fit one card line

# compartment -> (panel title, where it sits in the cell)
COMPARTMENTS = {
    "apical": ("Apical membrane", "top"),
    "cytosol": ("Cytosol", "left"),
    "er": ("Endoplasmic reticulum", "left"),
    "golgi": ("Golgi / secretion", "left"),
    "mito": ("Mitochondria", "right"),
    "nucleus": ("Nucleus", "right"),
    "lysosome": ("Lysosome", "right"),
    "basolateral": ("Basolateral membrane", "bottom"),
}

# (compartment, cards per row, pathway, NES, FDR < 0.05 ?)
NODES = [
    ("apical", 3, "Receptor-mediated uptake", 1.65, True),
    ("apical", 3, "Amino acid transport", 0.92, False),
    ("apical", 3, "Ion transport", -0.74, False),
    ("cytosol", 2, "Glycolysis", 0.48, False),
    ("cytosol", 2, "Redox / cytochrome P450", -2.32, True),
    ("cytosol", 2, "Pentose phosphate", 0.61, False),
    ("cytosol", 2, "Glutathione metabolism", 0.35, False),
    ("er", 2, "Cholesterol synthesis", -1.37, False),
    ("er", 2, "ER to Golgi transport", -1.79, False),
    ("golgi", 2, "Glycosylation", 0.52, False),
    ("golgi", 2, "Lipoprotein assembly", -0.88, False),
    ("nucleus", 2, "Nuclear receptors", 1.42, False),
    ("nucleus", 2, "Bile acid synthesis", -1.44, False),
    ("mito", 2, "OXPHOS complex I", -2.10, True),
    ("mito", 2, "TCA cycle", -1.73, True),
    ("mito", 2, "Mitochondrial ribosome", -2.00, True),
    ("mito", 2, "Fatty acid beta-oxidation", 1.09, False),
    ("lysosome", 2, "Acid hydrolases", 2.12, True),
    ("lysosome", 2, "Cathepsins", 1.83, True),
    ("basolateral", 2, "Sterol efflux", -1.07, False),
    ("basolateral", 2, "Lipoprotein secretion", -0.81, False),
]

CAPTION = ("Whole-cell map: one representative gene set per pathway, placed in the compartment where it acts.\n"
           "A positive NES means higher in the first group; complete gene sets stay in the per-analysis tables.")


def tray_shape(n_cards, per_row):
    """(width, height, rows) of a compartment panel holding `n_cards` cards."""
    per_row = max(1, min(per_row, int(n_cards)))
    rows = int(np.ceil(n_cards / float(per_row)))
    width = per_row * CARD_W + (per_row - 1) * COL_GAP + 2 * PAD
    height = TITLE_H + rows * CARD_H + (rows - 1) * ROW_GAP + 2 * PAD
    return width, height, rows


# --------------------------------------------------------------------------
# drawing
# --------------------------------------------------------------------------
def card(ax, x, y, label, nes, significant):
    """One pathway card: fill = direction, outline = significance, value = NES."""
    ax.add_patch(FancyBboxPatch((x, y), CARD_W, CARD_H,
                                boxstyle="round,pad=0,rounding_size=1.4",
                                facecolor=BLUE["fill"] if nes > 0 else SECOND["fill"],
                                edgecolor="black" if significant else GREY["edge"],
                                linewidth=LW, zorder=3))
    for i, line in enumerate(ft.wrap_label(label, LABEL_WRAP, 2).split("\n")):
        ax.text(x + 2.0, y + CARD_H - 2.9 - i * 3.6, line, fontsize=FS,
                ha="left", va="center", zorder=4)
    ax.text(x + CARD_W - 2.0, y + 2.9, "NES " + ft.fmt_num(nes, "{:+.2f}"),
            fontsize=FS, ha="right", va="center", zorder=4)


def tray(ax, x, y, part, title):
    """A compartment: grey panel + title + the cards it contains."""
    width, height, _ = tray_shape(len(part["nodes"]), part["per_row"])
    cols = max(1, min(part["per_row"], len(part["nodes"])))
    ax.add_patch(FancyBboxPatch((x, y), width, height,
                                boxstyle="round,pad=0,rounding_size=2.0",
                                facecolor=fp.PAIRS["grey"]["fill"],
                                edgecolor=fp.PAIRS["grey"]["edge"],
                                linewidth=LW, zorder=1))
    y_title = y + height - PAD - TITLE_H / 2
    ax.text(x + PAD, y_title, title, fontsize=FS_AX, ha="left", va="center",
            zorder=4)
    for i, (label, nes, significant) in enumerate(part["nodes"]):
        row, col = divmod(i, cols)
        in_row = min(cols, len(part["nodes"]) - row * cols)     # may be partial
        slack = (cols - in_row) * (CARD_W + COL_GAP) / 2.0
        card(ax, x + PAD + slack + col * (CARD_W + COL_GAP),
             y + height - PAD - TITLE_H - CARD_H - row * (CARD_H + ROW_GAP),
             label, nes, significant)


def stack(ax, names, parts, x, top):
    y = top
    for name in names:
        _, height, _ = tray_shape(len(parts[name]["nodes"]), parts[name]["per_row"])
        y -= height
        tray(ax, x, y, parts[name], COMPARTMENTS[name][0])
        y -= TRAY_GAP
    return y


def stack_height(names, parts):
    return (sum(tray_shape(len(parts[n]["nodes"]), parts[n]["per_row"])[1]
                for n in names) + TRAY_GAP * (len(names) - 1))


def main():
    parts = {}
    for compartment, per_row, label, nes, significant in NODES:
        parts.setdefault(compartment, {"per_row": per_row, "nodes": []})
        parts[compartment]["nodes"].append((label, nes, significant))
    columns = {}
    for name in parts:
        columns.setdefault(COMPARTMENTS[name][1], []).append(name)

    tray_w2 = tray_shape(9, 2)[0]                      # width of a two-card panel
    interior_w = max(2 * tray_w2 + TRAY_GAP,
                     max(tray_shape(len(parts[n]["nodes"]), parts[n]["per_row"])[0]
                         for n in columns["top"] + columns["bottom"]))
    top_h = max(tray_shape(len(parts[n]["nodes"]), parts[n]["per_row"])[1]
                for n in columns["top"])
    bottom_h = max(tray_shape(len(parts[n]["nodes"]), parts[n]["per_row"])[1]
                   for n in columns["bottom"])
    middle_h = max(stack_height(columns["left"], parts),
                   stack_height(columns["right"], parts))
    interior_h = top_h + TRAY_GAP + middle_h + TRAY_GAP + bottom_h

    W = 2 * MARGIN + 2 * CELL_PAD + interior_w
    H = TOP_BAND + CELL_PAD + interior_h + CELL_PAD + BOTTOM_BAND
    fig = ft.new_figure(W, H)
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set_xlim(0, W)
    ax.set_ylim(0, H)
    ax.axis("off")

    # plasma membrane + the lumen label above it (no brush-border ticks)
    cell_x0, cell_x1 = MARGIN, W - MARGIN
    cell_y0, cell_y1 = BOTTOM_BAND, H - TOP_BAND
    ax.add_patch(FancyBboxPatch((cell_x0, cell_y0), cell_x1 - cell_x0,
                                cell_y1 - cell_y0,
                                boxstyle="round,pad=0,rounding_size=6.0",
                                facecolor="white", edgecolor="black",
                                linewidth=LW, zorder=0))
    ax.text(cell_x0 + 2.0, cell_y1 + 4.0, "Intestinal lumen", fontsize=FS_AX,
            ha="left", va="center", zorder=4)

    ix0, ix1 = cell_x0 + CELL_PAD, cell_x1 - CELL_PAD
    iy1 = cell_y1 - CELL_PAD
    y = iy1 - top_h
    for name in columns["top"]:
        width = tray_shape(len(parts[name]["nodes"]), parts[name]["per_row"])[0]
        tray(ax, (ix0 + ix1 - width) / 2.0, y, parts[name],
             COMPARTMENTS[name][0])
    middle_top = y - TRAY_GAP
    stack(ax, columns["left"], parts, ix0, middle_top)
    stack(ax, columns["right"], parts, ix0 + tray_w2 + TRAY_GAP, middle_top)
    y = middle_top - middle_h - TRAY_GAP - bottom_h
    for name in columns["bottom"]:
        width = tray_shape(len(parts[name]["nodes"]), parts[name]["per_row"])[0]
        tray(ax, (ix0 + ix1 - width) / 2.0, y, parts[name],
             COMPARTMENTS[name][0])

    # keys + caption, outside the cell at the foot of the canvas
    ft.caption(fig, W, H, CAPTION)
    rows = [[("higher in A", BLUE), ("higher in B", SECOND)],
            [("FDR < 0.05", {"fill": BLUE["fill"], "edge": "black"}),
             ("FDR >= 0.05", {"fill": BLUE["fill"], "edge": GREY["edge"]})]]
    ft.legend_rows(fig, W, H, right_mm=W - MARGIN, bottom_mm=12.2, rows=rows,
                   fontsize=FS, row_mm=3.2, pad_mm=0.6)
    ft.save(fig, os.path.join(OUT, "ex20_cell_pathway_map"))
    print("canvas: %.1f x %.1f mm, %d cards in %d compartments"
          % (W, H, len(NODES), len(parts)))


if __name__ == "__main__":
    main()
