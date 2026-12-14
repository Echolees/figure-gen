"""Refresh assets/previews/ from the example PNGs at ONE uniform mm scale.

Scaling every example to the same pixel height in a contact sheet is misleading:
a 210 mm tall figure then shows its 8 pt text at half the size of a 70 mm figure.
This script renders all examples at `PX_PER_MM`, so the preview shows the real
relative text and marker sizes.  The scale is chosen so that the smallest house
feature (the 0.7 mm spacer between two bars) still survives the downscale.
"""

import os
import sys
import xml.etree.ElementTree as ET

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "out")
PREV = os.path.normpath(os.path.join(HERE, "..", "previews"))
PX_PER_MM = 3.6
# 0.7 mm between the bars of a group is 2.5 px here, enough to survive the
# contact-sheet downscale without merging neighbouring bars.

ROWS = [["ex1_scatter_panels", "ex2_heatmap", "ex3_dotplot"],
        ["ex4_multipanel_qc", "ex7_forest_plot"],
        ["ex5_boxplot_jitter", "ex6_line_ci_band", "ex8_survival_km",
         "ex9_correlation_matrix", "ex10_stacked_composition"],
        ["ex11_bar_vs_control", "ex12_bar_pairwise", "ex13_bar_ranked"],
        ["ex14_ranked_significance_outline", "ex15_direction_counts",
         "ex17_box_grid"],
        ["ex16_bar_grid", "ex18_caption_and_key", "ex19_grouped_bar_rules"],
        ["ex20_cell_pathway_map"]]


def main():
    os.makedirs(PREV, exist_ok=True)
    scaled = {}
    for name in (name for row in ROWS for name in row):
        src = os.path.join(OUT, name + ".png")
        if not os.path.exists(src):
            sys.exit("missing %s - run the ex*.py scripts first" % src)
        # The final SVG supplies the physical size, including measured margins.
        svg = ET.parse(os.path.join(OUT, name + ".svg")).getroot()
        w_mm, h_mm = [float(svg.get(k).removesuffix("pt")) * 25.4 / 72.0
                      for k in ("width", "height")]
        im = Image.open(src).convert("RGB")
        if abs(im.width - im.height * w_mm / h_mm) > 1 + w_mm / h_mm:
            sys.exit("PNG and SVG proportions differ for %s" % name)
        size = (max(1, int(w_mm * PX_PER_MM)), max(1, int(h_mm * PX_PER_MM)))
        im = im.resize(size, Image.LANCZOS)
        im.save(os.path.join(PREV, name + ".png"), optimize=True)
        scaled[name] = im
        print("preview %-20s %s" % (name, size))

    gap = 18
    widths = [sum(scaled[n].width for n in row) + gap * (len(row) + 1) for row in ROWS]
    heights = [max(scaled[n].height for n in row) + gap * 2 for row in ROWS]
    sheet = Image.new("RGB", (max(widths), sum(heights)), "white")
    y = 0
    for row, height in zip(ROWS, heights):
        x = gap
        for name in row:
            sheet.paste(scaled[name], (x, y + gap))
            x += scaled[name].width + gap
        y += height
    out = os.path.join(PREV, "figure_gen_examples.png")
    sheet.save(out, optimize=True)
    print("sheet", sheet.size, os.path.getsize(out))


if __name__ == "__main__":
    main()
