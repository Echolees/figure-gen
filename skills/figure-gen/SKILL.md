---
name: figure-gen
description: Draw, regenerate or restyle data figures (bar, box, line, scatter, volcano, MA, PCA, heatmap, enrichment dot plot, multi-panel) as publication-ready SVG in a fixed house style - final printed size, 0.5 pt strokes, Arial 8/10 pt text, low-saturation pastel palette, near-square plot areas. Use whenever a figure, chart, plot, panel, figure batch or figure re-render is requested, including when only an existing raster figure exists.
---

# figure-gen

One style contract for every figure. Different batches stay visually identical only if every
figure imports the same palette module, uses the same axis furniture and passes the same
checker - so never re-invent colours, line widths or font sizes inside a figure script.

## Non-negotiables

1. **Vector SVG at the final printed size** (single panel 85 x 72 mm, ranked bars 100 x 65 mm,
   scatter rows 170 x 70 mm, tall heatmap 85 x 195 mm, dot-plot stack 115 x 210 mm).
   Never rescale an exported SVG afterwards - that breaks strokes and text together.
2. **Every stroke is 0.5 pt** (axes, ticks, bar edges, error bars, dashed rules, marker edges,
   legend frames, cell outlines, colour bars). Caps butt, joins miter.
3. **Text is 8 pt or 10 pt Arial only** (8: ticks, legend, notes, value labels;
   10: axis titles, units, key statistics). Maths sub/superscripts are 0.7x base.
   Nothing bold; `p`, `n`, `r` italic. **No panel letters (a, b, c) anywhere** - panels are
   identified by their axis titles and position.
4. **Colour comes from `assets/figure_gen_palette.py`** - no ad-hoc hex in a figure script.
   Semantic mapping is fixed across a project: blue = first group / down, yellow = second group /
   up, green/purple = extra groups, grey = non-significant. No transparency except rule 6.
5. **Three axis skeletons only**: L-frame (bars/box/line), full box (scatter/correlation),
   no frame + grey `#555555` baseline (ranked bars). No grid, ticks out, bottom/left only,
   no chart titles, no panel letters - use axis titles and direct annotation. Place any legend
   in the empty corner the data leaves free (never on an axis or on top of points); a table under
   the axis (risk table, counts) is drawn as a three-line table locked to the x-axis ticks.
6. **Dense scatter (volcano / MA / PCA)**: low-saturation pastel fills with mid-tone 0.5 pt edges
   and **alpha 0.45-0.85** - the only place opacity is allowed. Marker areas: few points 16 pt^2,
   highlighted subset 10, background cloud 4.
7. **Heatmap (z-score)**: ramp built from the two scatter edge colours (`#5B9BD5` -> white ->
   `#EED243`), `vmin/vmax = +/-1.5`, no separators between cells (same-colour cell outline kills
   pcolormesh seams), one continuous sample strip above the matrix in the same two colours with
   black labels, and a **horizontal colour bar below the matrix, exactly as wide as it**.
8. **Figure size: 65 x 65 mm first.** The reference unit **U = 65 mm** is the footprint of one
   panel *including* its axis titles, tick labels, legend and any table under the axis.
   - **Priority 1: 65 x 65 mm** (1:1) for a single panel; 2-4 panels use 130 x 130, 5-9 use
     195 x 195 (each panel keeps the 65 mm footprint).
   - Priority 2, only when the content really does not fit: decide whether it is the width or the
     height that overflows and **keep the other side at 65 mm** - e.g. 65 x 130 for a tall
     heatmap, 100 x 65 for a forest plot, 65 x 195 for a 50-row heatmap.
   - The canvas is always the **smallest rectangle that fits the content** (trim margins, do not
     round up to a "nice" size), and the ratio stays inside 1:2 ... 2:1.
9. **Enrichment dot plots**: square panels, long category labels in the left gutter (truncated to
   <=30 characters), dot area 12-50 pt^2 mapped from Count, a 3-step size legend, and >=12%
   head-room on the x axis so the outermost dot is never clipped.
10. **Bar geometry is a constant, never a per-figure choice** (values in `figure_gen_palette.BAR`):
    every vertical bar is **4.5 mm** wide, the spacer between neighbouring bars/groups is
    **1.5 mm**, and two bars inside one group are separated by **0.7 mm**. Horizontal ranked bars
    use the **same 4.5 mm** thickness with a 1.5 mm spacer (6.0 mm row pitch). The panel keeps
    **1.5 mm between the y axis and the first bar** and **1.5 mm between the last bar and the axis
    end** (`BAR["pad_mm"]`), and is **36 mm tall** (`BAR["panel_height_mm"]`). Use
    `figure_gen_template.bar_geometry()` / `hbar_geometry()`: the *panel width* follows from the
    category count (5 categories -> 31.5 mm), the bar width never changes. For grouped bars the
    returned width covers the **outermost bar of every group** - fixed 2026-10-13, a multi-series
    panel used to be sized from a single bar (~16 mm too narrow) so the outer bars fell off the
    axes; take the bar centres from `ft.bar_positions(category, n_series, offset)` - the
    returned `offset` is **half** a pitch, so `x + i * offset` overlaps the bars.
10b. **Bar charts are sized from the fixed bar geometry, not from the 65 x 65 default**: the
    **vertical (value) side is always 65 mm** (fit the vertical first) and the horizontal side is
    *as wide as the fixed bar width requires* - compress it when there is dead space (5 categories
    -> 30 mm panel + 13 mm of axis labels = 43 mm canvas), widen it when there are more categories
    (10 -> 60 mm panel -> 73 mm canvas). Never shrink the bars to make a figure fit, never leave
    dead space beside the bars.
10e. **Boxes use exactly the bar constants** (`figure_gen_palette.BOX`): box width 4.5 mm, 0.7 mm
    between the boxes inside one category, 1.5 mm between categories, 1.5 mm to each axis end.
    Size the panel from `figure_gen_template.box_geometry(n_categories)` and let the **canvas width
    follow the boxes** (one category with two boxes = 12.7 mm of panel); never shrink a box to
    make a figure fit. A small-multiple grid gives every cell the height its row count needs.
10f. **Panel grids**: bars/boxes keep their fixed geometry, so a grid cell's height follows the
    number of rows and the whole canvas grows with it. Choose the column count automatically -
    among the layouts that keep the whole figure inside 1:2 ... 2:1, take the one closest to
    square - and never let a wrapped title line outgrow its column.
10c. **Raw data points on bars use the scatter look**: pastel fill + mid-tone 0.5 pt edge
    (`PASTELS["blue"]` etc.), `s = 16 pt^2`, alpha 0.85, drawn under the error bars. Take the
    jittered x offsets from **`ft.jitter_offsets(n, bar_width, rng)`**: **uniform** over
    **+/-0.35 bar widths**, so the point *centres* stay inside the bar while the points spread over
    that whole band.  Two traps, both hit on 2026-10-13: scale with the **bar** and never with the
    category slot (a three-series group has a 16.4 mm slot around a 4.5 mm bar; slot-scaled jitter
    puts ~13 % of the markers outside the bars), and draw it **uniform** rather than normal (with
    three replicates a small-sigma normal leaves two thirds of the points in the middle tenth -
    "everything huddled in the centre").  Bars that are single measurements (library size, one
    value per sample) get no points.
10d. **Significance marker = plain rule + label** (`figure_gen_template.sig_line` for one bar,
    `sig_compare` for a pair): a **0.5 pt horizontal rule with no end stubs** that spans exactly the
    **two bars the p-value was computed between**. The star is anchored on its **glyph ink**
    (`ft.star_ink`), not on the font line box: matplotlib's "bottom" anchor sits on the descent line
    while Arial's asterisk ink starts 1.20 mm above the baseline, so line-box anchoring leaves the
    star ~1.9 mm off its rule and touching the rule stacked above it (measured 2026-10-13).
    `SIG["star_gap_mm"] = 0.6 mm` is therefore the distance a reader actually sees, and the
    rule itself sits `SIG["rule_gap_mm"] = 1.6 mm` above the tallest drawn element the rule
    passes over (0.25 mm read as "welded on", 0.6 mm keeps the star attached but separate).

    **Call `ft.place_rules(comparisons, positions, tops, panel_height_mm, ylim_top,
    marker_mm=..., tick_step=...)` for the whole job** - it returns `(ylim_top, ys)`: the clearance
    over every bar each rule passes over (bar top, SD whisker or the **topmost jittered marker**,
    plus the drawn marker edge - with a small n the highest point often beats mean + SD), the stacked
    heights (pitch = the ink height + 2 x `SIG["star_pad_mm"]`, so each star ends up centred between
    its own rule and the next one up) and the axis growth.  **ex11, ex12 and ex19 all call it**, so
    bar figures with significance rules look identical across files.  The building blocks are
    `ft.group_clearance()` and `ft.stack_rules(spans, floors, mm_per_unit)` - never place rules with
    hand-rolled `base + step * i` arithmetic (2026-10-13: that left ex11/ex12's rules 4 mm off the
    data while ex19 used 1.6 mm). **Error bars are drawn on top of the points** (points `zorder=3`,
    error bars `zorder=4`) so the points never hide them. The star glyph is Arial's `*` (U+002A) -
    do not switch to the Symbol font: `symbol.ttf` has no Unicode cmap, so matplotlib (and
    Illustrator) cannot select its asterisk at all.
11. **Every delivered figure must pass the checker**: `scripts/svg_style.py check fig.svg`
    (add `--allow-opacity` for dense scatter) and print `result : OK`.

12. **Fill and stroke always come as a pair.** Every bar, stacked segment (including the grey
    "not significant" one), box, legend swatch and group strip carries its pastel fill plus the
    matching mid-tone 0.5 pt edge. The only elements without an edge are the dense background
    clouds (volcano / MA / dispersion) - that is a file-size exception, not a style choice.

13. **Scatter markers use a 0.25 pt edge** (volcano, MA, PCA, dispersion); axes, dashes, bars,
    boxes, leaders and dot plots stay at 0.5 pt. Validate such a file with
    `svg_style.py check fig.svg --stroke 0.25,0.5 --allow-opacity` (or with `save(..., stroke=...)`,
    or `check=False` plus `scripts/check_figures.py`).

14. **Labels are complete.** Row and category labels wrap on word boundaries (2-3 lines) and are
    only shortened when the line budget is exhausted; every wrapped line - including the last -
    must fit inside the label gutter, and the gutter is sized from the **widest line**, not from
    the whole label. Never truncate while lines are still available, and never let a long label
    widen or overflow the canvas (`figure_gen_template.wrap_label` / `label_mm`).

15. **Heat maps (final style, 2026-10-13)**: sample labels rotated 90 deg **below** the matrix;
    **no group strip and no group names**; the colour bar sits right under the labels, exactly as
    wide as the matrix, with its ticks below. Row labels wrap without truncation. The colour range
    is +/-1.5 by default, but **tightened to the data (98th percentile of |z|, floor 0.8) whenever
    that percentile is below 1.25**, so a flat matrix still spans a wide part of the ramp; the
    colour-bar ticks follow the chosen range. Explicit vmin/vmax (correlation, distance) win.

16. **Significance is encoded with the outline, not by greying a series out**: in ranked bar
    figures (NES-style) the fill shows direction and the edge shows significance - black edge for
    FDR < 0.05, grey edge for FDR >= 0.05. Stacked count bars print one compact label at the outer
    end of the bar (`10 day / 1 month / n.s.`, e.g. `28/37/62`) instead of numbers inside the
    segments - narrow segments otherwise overlap.

17. **Every delivered figure explains itself; a series shares one caption.** A single figure
    carries the colour key it needs (`legend_rows` / `legend_strip`, or a project wrapper such as
    `direction_key()` / `group_key()`), placed in the empty corner the data leaves free; when the
    encoding is not obvious from the axes alone, a one-line caption at the foot of the canvas
    (`figure_gen_template.caption()`, with `caption_band_mm()` reserved in the bottom margin first;
    `caption()` measures the rendered width and **raises** when a line does not fit - matplotlib
    does not clip `fig.text`, so an over-long caption otherwise runs off the canvas silently).
    A reader must be able to interpret the file without the manuscript caption. Figures that
    belong to one series - the modules of a programme, the genes of a gene set, the panels of one
    canvas - repeat **one identical** caption block; never a different key or caption per panel.

## Workflow

1. Read [references/svg_spec.md](references/svg_spec.md) - the executing standard: canvas and axes
   rectangles, unit/viewBox rules, the "scaled SVG" trap, the exact palette, per-chart geometry,
   annotation conventions, the migration table for chart types not listed here, and the delivery
   checklist.
2. **Data first.** Rebuild figures from the source tables (`*.csv` / `*.tsv` / exported rds).
   Never trace a screenshot: if only a raster exists, measure it and re-plot from numbers
   ([references/style_reference.md](references/style_reference.md) documents the measurement method).
3. Start from the template that matches the chart type and copy it next to the data:

   | chart | template |
   |---|---|
   | PCA + volcano + MA row (scatter) | `assets/examples/ex1_scatter_panels.py` |
   | z-score heatmap | `assets/examples/ex2_heatmap.py` |
   | enrichment dot plot | `assets/examples/ex3_dotplot.py` |
   | mixed-type panel row (bars + box + line) | `assets/examples/ex4_multipanel_qc.py` |
   | box + jittered points | `assets/examples/ex5_boxplot_jitter.py` |
   | time course with CI band | `assets/examples/ex6_line_ci_band.py` |
   | forest plot (effect size + CI) | `assets/examples/ex7_forest_plot.py` |
   | Kaplan-Meier survival + risk table | `assets/examples/ex8_survival_km.py` |
   | correlation matrix | `assets/examples/ex9_correlation_matrix.py` |
   | stacked composition bars | `assets/examples/ex10_stacked_composition.py` |
   | bars vs control, comparison rules + stars | `assets/examples/ex11_bar_vs_control.py` |
   | bars with pairwise comparison rules | `assets/examples/ex12_bar_pairwise.py` |
   | ranked horizontal bars + significance column | `assets/examples/ex13_bar_ranked.py` |
   | ranked bars, direction = fill + significance = outline | `assets/examples/ex14_ranked_significance_outline.py` |
   | stacked direction counts, counts outside the bar | `assets/examples/ex15_direction_counts.py` |
   | small-multiple horizontal-bar grid (fixed bar thickness) | `assets/examples/ex16_bar_grid.py` |
   | small-multiple box grid (fixed box geometry) | `assets/examples/ex17_box_grid.py` |
   | self-explaining caption + colour key (counts inside/outside) | `assets/examples/ex18_caption_and_key.py` |
   | grouped bars + within-group comparison rules | `assets/examples/ex19_grouped_bar_rules.py` |
   | whole-cell pathway map (compartment trays + pathway cards) | `assets/examples/ex20_cell_pathway_map.py` |

   Shared helpers: `assets/figure_gen_template.py` (`new_figure`, `panel`, `finish`, `letter`,
   `dot_sizes`, `save`), palette and geometry constants: `assets/figure_gen_palette.py`,
   rcParams: `assets/figure_gen_style.mplstyle`.
4. Save through `ft.save(fig, stem)` - it writes `<stem>.svg` (master) + `<stem>.png` (600 dpi
   preview) and runs the checker itself, raising if the result is not OK. Pass
   `allow_opacity=True` for dense scatter and `stroke="0.25,0.5"` (with `check=False`) for
   figures whose markers carry 0.25 pt edges.
5. Deliver the SVG plus the script; keep the PNG only as a preview.
6. **Before handing over a batch**, run
   `python scripts/check_figures.py "<folder>/*/figures/*.svg" --allow-opacity` (plus
   `--stroke-exceptions` for the scatter panels): it re-runs the style check and adds
   "not an empty figure" and "nothing outside the canvas".

## Batch consistency

- One palette module per project; a new colour means editing `figure_gen_palette.py` (and re-running
  the examples), not editing a single figure.
- Same canvas sizes, same axis skeleton per chart type, same semantic colours across all figures
  of a batch.
- After touching any constant or template, re-run every example and refresh
  `assets/previews/figure_gen_examples.png`, so the documented look and the actual look never drift.

## Boundaries

- Raster (PNG/TIFF) or PDF output only when explicitly requested; the SVG is always the master.
- Overriding the house style requires an explicit user instruction - follow the user and state
  which rules were overridden in the hand-off.
