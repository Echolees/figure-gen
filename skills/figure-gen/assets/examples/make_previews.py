"""Refresh assets/previews/ from the example PNGs at ONE uniform mm scale.

Scaling every example to the same pixel height in a contact sheet is misleading:
a 210 mm tall figure then shows its 8 pt text at half the size of a 70 mm figure.
This script renders all examples at `PX_PER_MM`, so the preview shows the real
relative text and marker sizes.  The scale is chosen so that the smallest house
feature (the 0.7 mm spacer between two bars) still survives the downscale.
"""

import os
import sys

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "out")
PREV = os.path.normpath(os.path.join(HERE, "..", "previews"))
PX_PER_MM = 3.6
# 0.7 mm between the bars of a group is 2.5 px here; at the old 2.6 px/mm it was
# 1.8 px and a LANCZOS downscale merged neighbouring bars into one another, which
# reads as "the bars overlap" in the contact sheet (2026-10-13).

CANVAS_MM = {
    # 65 mm rule: 65x65 first; when content does not fit, one side stays at 65
    "ex1_scatter_panels": (130, 130),
    "ex2_heatmap": (65, 118.6),     # 30 rows + sample labels + tight colour bar
    "ex3_dotplot": (130, 195),
    "ex4_multipanel_qc": (130, 130),
    "ex5_boxplot_jitter": (62.3, 65),   # width follows the fixed box geometry
    "ex6_line_ci_band": (65, 65),
    "ex7_forest_plot": (100, 65),
    "ex8_survival_km": (65, 65),
    "ex9_correlation_matrix": (65, 65),
    "ex10_stacked_composition": (34.5, 65),
    "ex11_bar_vs_control": (38.5, 65),
    "ex12_bar_pairwise": (40.5, 65),
    "ex13_bar_ranked": (56, 65),
    "ex14_ranked_significance_outline": (74.9, 81.5),
    "ex15_direction_counts": (71.5, 59.5),
    "ex16_bar_grid": (238, 227.1),
    "ex17_box_grid": (110.1, 123.2),
    "ex18_caption_and_key": (68.2, 61.3),
    "ex19_grouped_bar_rules": (65.7, 65.0),
    "ex20_cell_pathway_map": (178.4, 177.7),
}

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
    for name, (w_mm, h_mm) in CANVAS_MM.items():
        src = os.path.join(OUT, name + ".png")
        if not os.path.exists(src):
            sys.exit("missing %s - run the ex*.py scripts first" % src)
        # guard: the declared canvas must match the SVG that was actually produced,
        # otherwise the preview would be stretched (this bit us once with ex10)
        svg = os.path.join(OUT, name + ".svg")
        if os.path.exists(svg):
            import re
            head = open(svg, encoding="utf-8").read(600)
            m = re.search(r'width="([0-9.]+)pt"\s+height="([0-9.]+)pt"', head)
            if m:
                real = (float(m.group(1)) * 25.4 / 72.0, float(m.group(2)) * 25.4 / 72.0)
                if abs(real[0] - w_mm) > 0.2 or abs(real[1] - h_mm) > 0.2:
                    sys.exit("canvas mismatch for %s: declared %sx%s mm, SVG is %.1fx%.1f mm"
                             % (name, w_mm, h_mm, real[0], real[1]))
        im = Image.open(src).convert("RGB")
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
