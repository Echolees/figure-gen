---
name: figgen
description: Draw, regenerate or restyle data figures (bar, box, line, scatter, volcano, MA, PCA, heatmap, enrichment dot plot, multi-panel) as publication-ready SVG in a fixed house style - final printed size, 0.5 pt strokes, Arial 8/10 pt text, low-saturation pastel palette, near-square plot areas. Use whenever a figure, chart, plot, panel, figure batch or figure re-render is requested, including when only an existing raster figure exists.
---

# FigGen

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
4. **Colour comes from `assets/figgen_palette.py`** - no ad-hoc hex in a figure script.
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
10. **Bar geometry is a constant, never a per-figure choice** (values in `figgen_palette.BAR`):
    every vertical bar is **4.5 mm** wide, the spacer between neighbouring bars/groups is
    **1.5 mm**, and two bars inside one group are separated by **0.7 mm**. Horizontal ranked bars
    use the **same 4.5 mm** thickness with a 1.5 mm spacer (6.0 mm row pitch). The bar panel is
    The panel keeps **1.5 mm between the y axis and the first bar** and **1.5 mm between the last
    bar and the axis end** (`BAR["pad_mm"]`), and is **36 mm tall** (`BAR["panel_height_mm"]`). Use
    `figgen_template.bar_geometry()` / `hbar_geometry()`: the *panel width* follows from the
    category count (5 categories -> 31.5 mm), the bar width never changes.
10b. **Bar charts are sized from the fixed bar geometry, not from the 65 x 65 default**: the
    **vertical (value) side is always 65 mm** (fit the vertical first) and the horizontal side is
    *as wide as the fixed bar width requires* - compress it when there is dead space (5 categories
    -> 30 mm panel + 13 mm of axis labels = 43 mm canvas), widen it when there are more categories
    (10 -> 60 mm panel -> 73 mm canvas). Never shrink the bars to make a figure fit, never leave
    dead space beside the bars.
10c. **Raw data points on bars use the scatter look**: pastel fill + mid-tone 0.5 pt edge
    (`PASTELS["blue"]` etc.), `s = 16 pt^2`, alpha 0.85, jitter ~0.11 slot, drawn under the error
    bars. Bars that are single measurements (library size, one value per sample) get no points.
10d. **Significance marker = plain rule + label** (`figgen_template.sig_line` for one bar,
    `sig_compare` for a pair): a **0.5 pt horizontal rule with no end stubs** that spans exactly the
    **two bars the p-value was computed between**, with the label centred right above it at the
    fixed `SIG["star_gap_mm"] = 0.5 mm`. Nested comparisons stack at increasing heights. **Error
    bars are drawn on top of the points** (points `zorder=3`, error bars `zorder=4`) so the points
    never hide them.
11. **Every delivered figure must pass the checker**: `scripts/svg_style.py check fig.svg`
    (add `--allow-opacity` for dense scatter) and print `result : OK`.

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

   Shared helpers: `assets/figgen_template.py` (`new_figure`, `panel`, `finish`, `letter`,
   `dot_sizes`, `save`), palette and geometry constants: `assets/figgen_palette.py`,
   rcParams: `assets/figgen_style.mplstyle`.
4. Save through `ft.save(fig, stem)` - it writes `<stem>.svg` (master) + `<stem>.png` (600 dpi
   preview) and runs the checker itself, raising if the result is not OK.
5. Deliver the SVG plus the script; keep the PNG only as a preview.

## Batch consistency

- One palette module per project; a new colour means editing `figgen_palette.py` (and re-running
  the examples), not editing a single figure.
- Same canvas sizes, same axis skeleton per chart type, same semantic colours across all figures
  of a batch; panel letters restart per figure.
- After touching any constant or template, re-run all four examples and refresh
  `assets/previews/figgen_examples.png`, so the documented look and the actual look never drift.

## Boundaries

- Raster (PNG/TIFF) or PDF output only when explicitly requested; the SVG is always the master.
- Overriding the house style requires an explicit user instruction - follow the user and state
  which rules were overridden in the hand-off.
