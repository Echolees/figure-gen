---
name: figure-gen
description: Draw, regenerate or restyle data figures (bar, box, line, scatter, volcano, MA, PCA, heatmap, enrichment dot plot, multi-panel) as publication-ready SVG in a fixed house style - final printed size, 0.5 pt strokes, Arial 8/10 pt text, low-saturation pastel palette, near-square plot areas. Use whenever a figure, chart, plot, panel, figure batch or figure re-render is requested, including when only an existing raster figure exists.
---

# figure-gen

One style contract for every figure. Different batches stay visually identical only if every
figure imports the same palette module, uses the same axis furniture and passes the same
checker - so never re-invent colours, line widths or font sizes inside a figure script.

## Non-negotiables

1. **Vector SVG at the final printed size.** Use rules 9 and 10b for enrichment dot plots and vertical bars. Otherwise start at 65 x 65 mm for one panel, 130 x 130 mm
   for 2-4 panels, and 195 x 195 mm for 5-9 panels. Never rescale an exported SVG afterwards -
   that breaks strokes and text together.
2. **Every default stroke is 0.5 pt** (axes, ticks, bar edges, error bars, dashed rules, legend
   frames, cell outlines, colour bars); dense-scatter marker edges are the 0.25 pt exception in
   rule 13. Caps butt, joins miter.
3. **Text is 8 pt or 10 pt Arial only** (8: ticks, legend, notes, value labels;
   10: axis titles, units, key statistics). Maths sub/superscripts are 0.7x base.
   Nothing bold; `p`, `n`, `r` italic. **No panel letters (a, b, c) anywhere** - panels are
   identified by their axis titles and position.
4. **Colour comes from `assets/figure_gen_palette.py`** - no ad-hoc hex in a figure script.
   Semantic mapping is fixed across a project: blue = first group / down, yellow = second group /
   up, green/purple = extra groups, grey = non-significant. Use opacity only for scatter and replicate points as specified below.
5. **Three axis skeletons only**: L-frame (bars/box/line), full box (scatter/correlation),
   no frame + grey `#555555` baseline (ranked bars). No grid, ticks out, bottom/left only,
   no chart titles, no panel letters - use axis titles and direct annotation. Place any legend
   in the empty corner the data leaves free (never on an axis or on top of points); a table under
   the axis (risk table, counts) is drawn as a three-line table locked to the x-axis ticks.
6. **Dense scatter (volcano / MA / PCA)**: low-saturation pastel fills with mid-tone 0.25 pt edges
   and **alpha 0.45-0.85**. Marker areas: few points 16 pt^2,
   highlighted subset 10, background cloud 4.
7. **Heatmap (z-score)**: ramp built from the two scatter edge colours (`#5B9BD5` -> white ->
   `#EED243`), default `vmin/vmax = +/-1.5` with the adaptive rule in 15, no separators between
   cells (same-colour cell outline kills
   pcolormesh seams), rotated sample labels below the matrix, **no group strip or group names**,
   and a **horizontal colour bar below the labels, exactly as wide as the matrix**.
8. **Figure size: 65 x 65 mm first, except for the content-sized layouts in 9 and 10b.** The reference unit **U = 65 mm** is the footprint of one
   panel *including* its axis titles, tick labels, legend and any table under the axis.
   - **Priority 1: 65 x 65 mm** (1:1) for a single panel; 2-4 panels use 130 x 130, 5-9 use
     195 x 195 (each panel keeps the 65 mm footprint).
   - Priority 2, only when the content really does not fit: decide whether it is the width or the
     height that overflows and **keep the other side at 65 mm** - e.g. 65 x 130 for a tall
     heatmap, 100 x 65 for a forest plot, 65 x 195 for a 50-row heatmap.
   - The canvas is always the **smallest rectangle that fits the content** (trim margins, do not
     round up to a "nice" size), and the ratio stays inside 1:2 ... 2:1.
9. **Enrichment dot plots.** Read Count and adjusted p from the same record. Use Count
   for 12-50 pt^2 area and −log10(adjusted p) for x. Set a common linear scale with
   `ft.dot_limits(all_x)` across comparable panels. Preserve a specified reference range.
   Start with equal-width squares. Wrap terms at 8 pt, then call `ft.fit_dot_column(fig, panels)`.
   It adds space locally at wrapped rows. Align the shared legend to the returned right edge (ex3).
10. **Bar geometry is a constant, never a per-figure choice** (values in `figure_gen_palette.BAR`):
    every vertical bar is **4.5 mm** wide, the spacer between neighbouring bars/groups is
    **1.5 mm**, and two bars inside one group are separated by **0.7 mm**. Horizontal ranked bars
    use the **same 4.5 mm** thickness with a 1.5 mm spacer (6.0 mm row pitch). The panel keeps
    **1.5 mm between the y axis and the first bar** and **1.5 mm between the last bar and the axis
    end** (`BAR["pad_mm"]`), and is **36 mm tall** (`BAR["panel_height_mm"]`). Use
    `figure_gen_template.bar_geometry()` / `hbar_geometry()`: the *panel width* follows from the
    category count (5 categories -> 31.5 mm), the bar width never changes. For grouped bars the
    returned width covers the **outermost bar of every group**; take the bar centres from
    `ft.bar_positions(category, n_series, offset)` rather than hand-rolled offset arithmetic.
10b. **Vertical bar charts use a content-sized canvas.** Keep physical bar geometry and the
   reference 36 mm plotting height. Width follows the label gutter and fixed category slots.
   Call `ft.save(..., fit_bar_height=True)` after adding ticks, significance marks, legends
   and captions. It gives the rendered content 2 mm of outer padding above and below. When
   a series requires aligned axes, use shared top and bottom extents across its members.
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
    that whole band. Scale jitter with the **bar**, never with the category slot, and keep the
    distribution **uniform**, not normal. Bars that are single measurements (library size, one
    value per sample) get no points.
10d. **Significance marker = plain rule + label** (`figure_gen_template.sig_line` for one bar,
    `sig_compare` for a pair): a **0.5 pt horizontal rule with no end stubs** that spans exactly the
    **two bars the p-value was computed between**. The star is anchored on its **glyph ink**
    (`ft.star_ink`), not on the font line box: matplotlib's "bottom" anchor sits on the descent line
    while Arial's asterisk ink starts 1.20 mm above the baseline, so line-box anchoring leaves the
    star visibly detached from its rule.
    `SIG["star_gap_mm"] = 0.6 mm` is therefore the distance a reader actually sees, and the
    rule itself sits `SIG["rule_gap_mm"] = 1.6 mm` above the tallest drawn element the rule
    passes over.

    For zero-based positive bars, call **`ft.place_rules(comparisons, positions, tops,
    panel_height_mm, marker_mm=...)`** to get `(ylim_top, ys)`. Include every bar's highest
    point or error cap in `tops`. The solver reserves 2.5 mm above the tallest visible item,
    accounts for overlapping spans and the ink of each label, and raises if a stack cannot fit.
    Keep tick spacing independent of the axis limit. Use explicit `ylim_top` only for a required
    minimum or to align comparable panels. For shared scales solve all panels first, then
    recompute rule positions at the maximum upper limit. Preserve the zero baseline.
    **Error bars are drawn on top of the points**
    (points `zorder=3`,
    error bars `zorder=4`) so the points never hide them. The star glyph is Arial's `*` (U+002A) -
    do not switch to the Symbol font: `symbol.ttf` has no Unicode cmap, so matplotlib (and
    Illustrator) cannot select its asterisk at all.
11. **Every delivered figure must pass the checker**: `scripts/svg_style.py check fig.svg`
    (add `--allow-opacity` for dense scatter) and print `result : OK`.

12. **Fill and stroke always come as a pair.** Every bar, stacked segment (including the grey
    "not significant" one), box, legend swatch and any explicit strip carries its pastel fill plus
    the matching mid-tone 0.5 pt edge. The only elements without an edge are the dense background
    clouds (volcano / MA / dispersion) - that is a file-size exception, not a style choice.

13. **Scatter markers use a 0.25 pt edge** (volcano, MA, PCA, dispersion); axes, dashes, bars,
    boxes, leaders and dot plots stay at 0.5 pt. Validate such a file with
    `svg_style.py check fig.svg --stroke 0.25,0.5 --allow-opacity` or pass the same widths to `ft.save`.

14. **Labels are complete.** Row and category labels wrap on word boundaries (2-3 lines) and are
    only shortened when the line budget is exhausted; every wrapped line - including the last -
    must fit inside the label gutter, and the gutter is sized from the **widest line**, not from
    the whole label. Never truncate while lines are still available, and never let a long label
    widen or overflow the canvas (`figure_gen_template.wrap_label` / `label_mm`).

14b. **One group for the entire figure.** Export with `ft.save` even for single panels.
    The SVG has one top-level `<g>`, with no subgroups, clipping paths or masks.
    `assets/svg_flatten.py` uses `skia-pathops` to keep only the visible geometry at panel
    boundaries. Install it in the plotting environment with `python -m pip install skia-pathops`.
    If a boundary cuts through a label, reposition the label and export again.

14c. **Text remains one Illustrator object per label.** Every `matplotlib.text.Text` artist must
    become one `<text>` element in the figure group. Multi-line labels use tspans, not sibling
    `<text>` elements, and no `<text>`/`<tspan>` may contain a per-glyph `x`, `y`, `dx`, `dy`, or
    `rotate` list. `ft.save(...)` applies this automatically through `assets/svg_text.py`. This keeps
    axis titles, legends, captions and wrapped labels editable as continuous words or sentences in
    Illustrator. Every delivered SVG must pass `scripts/svg_text_check.py`.

15. **Heat maps**: sample labels rotated 90 deg **below** the matrix;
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
   Use the supplied analysis and comparison design. When raw observations are available,
   derive points, summaries and tests from the same observations. Keep identifiers, totals,
   statistics and labels together when sorting. Example simulations are for demonstration only.
   With summary-only input, plot only supported summaries and supplied inferential results.
   For KM, aggregate ties with the entire risk set before removing censorings (ex8).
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

   Shared helpers: `assets/figure_gen_template.py` (`new_figure`, `panel`, `finish`,
   `dot_sizes`, `save`), palette and geometry constants: `assets/figure_gen_palette.py`,
   rcParams: `assets/figure_gen_style.mplstyle`.
4. Save through `ft.save(fig, stem)` - it writes `<stem>.svg` (master) + `<stem>.png` (600 dpi
   preview) and runs the checker itself, raising if the result is not OK. Pass
   `allow_opacity=True` for dense scatter and `stroke="0.25,0.5"` for
   figures whose markers carry 0.25 pt edges.
5. Deliver the SVG plus the script; keep the PNG only as a preview.
6. **Before handing over a batch**, run
   `python scripts/check_figures.py "<folder>/*/figures/*.svg" --allow-opacity` (plus
   `--stroke-exceptions` for the scatter panels): it re-runs the style check and adds
   text integrity, visible marks, bounds and label collision checks. A pattern matching zero
   files fails. `ft.save` also checks legend overlap on the live plot and stages both files
   before replacing previous output.

## Batch consistency

- One palette module per project; a new colour means editing `figure_gen_palette.py` (and re-running
  the examples), not editing a single figure.
- Same canvas sizes, same axis skeleton per chart type, same semantic colours across all figures
  of a batch.
- After template changes run `python scripts/test_regressions.py`, rerun all examples and refresh
  `assets/previews/figure_gen_examples.png`, so the documented look and the actual look never drift.

## Boundaries

- Raster (PNG/TIFF) or PDF output only when explicitly requested; the SVG is always the master.
- Overriding the house style requires an explicit user instruction - follow the user and state
  which rules were overridden in the hand-off.
