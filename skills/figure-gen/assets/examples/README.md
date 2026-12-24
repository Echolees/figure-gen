# figure-gen examples

The 20 runnable scripts cover the supported figure types. Each script is a
template: change the data and axis titles, but do not introduce a separate set
of colours, stroke widths, or font sizes.

```powershell
cd <skill>\assets\examples
python ex1_scatter_panels.py
```

Each script writes `<name>.svg` (the master deliverable) and `<name>.png` (a
600 dpi preview) to `out/`. It also invokes `scripts/svg_style.py check`; the
script fails if the checker does not end with `result : OK`.

`ft.save()` puts all panels into a single group without clipping paths or masks.
It normalizes every Matplotlib text artist into one continuous
SVG `<text>` object for Illustrator editing. Validate delivered labels with
`scripts/svg_text_check.py figure.svg`; the batch
`scripts/check_figures.py` applies the same text-structure check together with
style and canvas checks.

The examples use Matplotlib, NumPy, Pillow and skia-pathops. Statistical examples and regression tests
also use SciPy (including `stats.logrank` and `stats.tukey_hsd`). Synthetic observations,
summary rows and example tests should be replaced with the project's actual data and design.
The checked local environment uses Python 3.12, Matplotlib 3.9 and SciPy 1.13.

## Canvas policy

Use the measured canvas for vertical bars and enrichment columns. For other chart types start at **65 x 65 mm**. If the content does not fit, identify whether it
overflows horizontally or vertically, keep the other side at **65 mm**, and
extend only the overflowing dimension. Use the smallest canvas that fits and
keep the aspect ratio within **1:2 to 2:1**.

| Script | Canvas | Rules demonstrated |
|---|---|---|
| `ex1_scatter_panels.py` | 130 x 130 (1:1) | PCA / volcano / MA row; two panels above and one centred below; low-saturation fills, opacity, and boxed axes |
| `ex2_heatmap.py` | 65 x 118.6 (vertical overflow) | 30-row z-score heatmap; blue-white-yellow ramp from the scatter edge colours; adaptive range; seam-free cells; no group strip; horizontal colour bar matching the matrix width |
| `ex3_dotplot.py` | content-sized | Three stacked enrichment panels; local row spacing and shared adjusted-p axis; dot area 12-50 pt^2; three-step size legend |
| `ex4_multipanel_qc.py` | 130 x 130 (1:1) | Mixed panel row (bar + box + line), two above and one centred below |
| `ex5_boxplot_jitter.py` | 62.3 x 65 | Box plot plus jittered points; 0.5 pt median/whisker lines; `s=4`, `alpha=0.55`; staggered p-value labels |
| `ex6_line_ci_band.py` | 65 x 65 (1:1) | Time course with a 95% CI band; pre-mixed pale fill; direct group labels at the endpoints |
| `ex7_forest_plot.py` | 100 x 65 (horizontal overflow) | Forest plot; dashed zero line; points with 0.5 pt CI whiskers; right-hand value column; symmetric side labels |
| `ex8_survival_km.py` | 65 x 65 (1:1) | Kaplan-Meier curves; censoring ticks; legend in the free upper-right corner; three-line risk table locked to x ticks |
| `ex9_correlation_matrix.py` | 65 x 65 (1:1) | Spearman correlation matrix using the heatmap ramp; no cell separators; horizontal colour bar matching the matrix width |
| `ex10_stacked_composition.py` | content-sized | Four-colour stacked composition bars; 0.5 pt white separators; direct percentage labels |
| `ex11_bar_vs_control.py` | content-sized | Bars versus control with Tukey HSD and measured axis headroom; centred star via `sig_compare` |
| `ex12_bar_pairwise.py` | content-sized | Selected Tukey HSD comparisons with automatic axis range |
| `ex13_bar_ranked.py` | 56 x 65 | Ranked horizontal bars plus a significance column; 4.5 mm bar thickness and 6.0 mm row pitch |
| `ex14_ranked_significance_outline.py` | 74.9 x 81.5 | Ranked bars: fill encodes direction, edge encodes significance (black FDR < 0.05; grey FDR >= 0.05) |
| `ex15_direction_counts.py` | 71.5 x 63.5 | Stacked direction counts; every segment has an edge; counts printed outside the bar as `A/B/n.s.` |
| `ex16_bar_grid.py` | 238 x 227.1 | Small-multiple bar grid; fixed 4.5 mm bar thickness; automatic column count; wrapped titles |
| `ex17_box_grid.py` | 110.1 x 123.2 | Small-multiple box grid; box width equals bar width; canvas follows fixed box geometry |
| `ex18_caption_and_key.py` | 68.2 x 61.3 | Self-explanatory figure; colour key in a free corner; one-line caption reserved before axes are placed; one shared caption for a series |
| `ex19_grouped_bar_rules.py` | content-sized | Grouped bars with within-group comparisons; rule clearance from `group_clearance()` including jittered points; vertical stacking from `stack_rules()`; stars anchored on glyph ink |
| `ex20_cell_pathway_map.py` | 178.4 x 177.7 (content-driven) | Whole-cell pathway overview; cell outline and compartment trays with text-only titles; pathway cards use fill for direction and edge for significance; balanced columns; two-row key and caption outside the cell |

## Data source

1. Rebuild figures from source data (`*.csv`, `*.tsv`, exported RDS, or the
   equivalent). Do not trace points or lines from an old PNG.
2. When only a raster exists, use
   [`references/style_reference.md`](../../references/style_reference.md) to
   recover proportions and text scale, then re-plot from numbers. State that
   the data were recovered by pixel measurement.
3. Keep one semantic colour mapping across a batch. Import
   `figure_gen_palette` instead of hard-coding hex values in one script.

## After changing constants

After changing any colour or geometry constant in
`assets/figure_gen_palette.py`, rerun every example and refresh
`assets/previews/`, including `figure_gen_examples.png`.

Refresh previews with:

```powershell
python make_previews.py
```

The contact sheet uses a common **3.6 px/mm** scale so apparent font and
marker sizes remain comparable across canvases. Do not scale every example to
the same height.

## Requirements for the examples

1. **Bar geometry:** use `ft.bar_geometry()`, `ft.hbar_geometry()`, or
   `ft.box_geometry()`. Never hard-code data-unit bar widths or shrink fixed
   geometry to force a canvas fit.
2. **Dot plots:** use 10-12 rows per panel, a 12-50 pt^2 area range, labels wrapped to 30 characters per line, and a three-step size legend.
3. **Typography:** ticks, legends, notes, and value labels use 8 pt; axis
   titles and key annotations use 10 pt.
4. **Examples are style masters:** if an example conflicts with
   [`references/svg_spec.md`](../../references/svg_spec.md), fix the example
   before using it as a template.
5. **Canvas:** start at 65 x 65 mm. Preserve one 65 mm side when the content
   overflows, with content-sized exceptions for vertical bars, enrichment columns and the whole-cell overview.
6. **No panel letters:** distinguish panels by axis titles, semantic colours,
   and position. Do not reserve a corner for `a`, `b`, or `c`.
