# figure-gen

A Codex skill for publication-ready scientific figures with a fixed house
style. Bar, box, line, scatter, volcano, MA, PCA, heatmap, enrichment dot plot,
forest plot, survival curve, correlation matrix, stacked composition, small
multiples, and whole-cell pathway maps share one visual contract.

Every delivered SVG is generated at its final printed size and checked for
strokes, typography, canvas geometry, embedded raster images, and elements
outside the canvas. One ungroup operation in Illustrator exposes the artwork
for the whole figure. Labels stay editable, including wrapped lines and math.
No nested groups, clipping paths or masks remain.

Preview files live in
[`skills/figure-gen/assets/previews/`](skills/figure-gen/assets/previews/).

## Install

In the Python environment used to draw figures, install the plotting dependencies.
Existing installations with Matplotlib and NumPy only need `skia-pathops` for
vector clipping. Statistical examples and regression tests also use SciPy.

```sh
python -m pip install matplotlib numpy pillow scipy skia-pathops
```

### Option 1: Codex skill installer

```text
$skill-installer -> install from another repo
repo: Echolees/figure-gen
path: skills/figure-gen
```

The skill is installed at `$CODEX_HOME/skills/figure-gen` (normally
`~/.codex/skills/figure-gen`) and becomes available in the next turn.

### Option 2: Clone and copy

```powershell
git clone https://github.com/Echolees/figure-gen.git "$env:TEMP\figure-gen"
Copy-Item "$env:TEMP\figure-gen\skills\figure-gen" `
  "$env:USERPROFILE\.codex\skills\figure-gen" -Recurse
```

The installed directory must be named **`figure-gen`**.

### Option 3: Download the ZIP

Download the repository, then copy `skills/figure-gen` to
`~/.codex/skills/figure-gen`.

## Repository layout

```text
figure-gen/
|-- README.md
|-- CHANGELOG.md
|-- LICENSE
`-- skills/
    `-- figure-gen/
        |-- SKILL.md
        |-- agents/openai.yaml
        |-- references/
        |   |-- svg_spec.md
        |   `-- style_reference.md
        |-- assets/
        |   |-- figure_gen_palette.py
        |   |-- figure_gen_template.py
        |   |-- figure_gen_style.mplstyle
        |   |-- svg_flatten.py
        |   |-- svg_layout.py
        |   |-- svg_text.py
        |   |-- examples/
        |   `-- previews/
        `-- scripts/
            |-- svg_style.py
            |-- svg_text_check.py
            |-- test_regressions.py
            |-- check_figures.py
            `-- fix_svg_fonts.py
```

## House-style summary

| Item | Required value |
|---|---|
| Default stroke | **0.5 pt** for axes, ticks, bars, boxes, error bars, dashes, legend frames, cell outlines, and bars |
| Scatter marker edge | **0.25 pt** for volcano, MA, PCA, UMAP, and dispersion markers |
| Type | **Arial 8 pt / 10 pt**; 8 pt for ticks, legends, notes, captions, and value labels; 10 pt for axis titles and key statistics |
| Canvas | Fit vertical bars and enrichment columns to their content. For other plots start at **65 x 65 mm**, use 130 x 130 mm for 2-4 panels and 195 x 195 mm for 5-9 panels; for overflow keep one side at 65 mm |
| Bar geometry | 4.5 mm bar width, 1.5 mm between bars/groups, 0.7 mm inside a pair, 1.5 mm to each axis end, 6.0 mm horizontal row pitch |
| Box geometry | The same 4.5 mm width and bar spacers; canvas width follows the boxes |
| Scatter | Low-saturation pastel fill with a mid-tone edge; alpha 0.45-0.85 only for dense clouds; marker areas 16 / 10 / 4 pt^2 |
| Dot plots | Marker area 12-50 pt^2 mapped from Count; three-step size legend; shared linear range across comparable panels with room for marker edges |
| Heatmap | Blue-white-yellow ramp, adaptive +/- range, no cell separators, rotated sample labels below the matrix, no group strip, horizontal colour bar matching the matrix width |
| Significance | A 0.5 pt rule spanning the bars actually compared, star anchored on glyph ink, no end stubs, error bars above jittered points |
| Panel letters | **Never used**; identify panels by axis titles, semantics, and position |
| Illustrator text | One `<text>` object per source label; multi-line labels use `<tspan>` and never contain per-glyph position lists |
| Export | One top-level `<g>` for the entire SVG, no clipping paths or masks, plus a 600 dpi PNG preview |

The complete execution contract is
[`skills/figure-gen/references/svg_spec.md`](skills/figure-gen/references/svg_spec.md).

## Examples

There are 20 runnable templates:

| Template | Canvas (mm) | Content |
|---|---|---|
| `ex1_scatter_panels.py` | 130 x 130 | PCA + volcano + MA row |
| `ex2_heatmap.py` | 65 x 118.6 | 30-row z-score heatmap |
| `ex3_dotplot.py` | content-sized | Three-panel enrichment dot plot |
| `ex4_multipanel_qc.py` | 130 x 130 | Bar + box + line mixed panels |
| `ex5_boxplot_jitter.py` | 62.3 x 65 | Box plot with jittered points |
| `ex6_line_ci_band.py` | 65 x 65 | Time course with 95% CI band |
| `ex7_forest_plot.py` | 100 x 65 | Forest plot with effect sizes and CI |
| `ex8_survival_km.py` | 65 x 65 | Kaplan-Meier curve and risk table |
| `ex9_correlation_matrix.py` | 65 x 65 | Spearman correlation matrix |
| `ex10_stacked_composition.py` | content-sized | Stacked composition bars |
| `ex11_bar_vs_control.py` | content-sized | Bars versus control |
| `ex12_bar_pairwise.py` | content-sized | Selected pairwise comparisons |
| `ex13_bar_ranked.py` | 56 x 65 | Ranked horizontal bars |
| `ex14_ranked_significance_outline.py` | 74.9 x 81.5 | Direction by fill, significance by edge |
| `ex15_direction_counts.py` | 71.5 x 63.5 | Stacked direction counts |
| `ex16_bar_grid.py` | 238 x 227.1 | Horizontal-bar small multiples |
| `ex17_box_grid.py` | 110.1 x 123.2 | Box-plot small multiples |
| `ex18_caption_and_key.py` | 68.2 x 61.3 | Shared caption and colour key |
| `ex19_grouped_bar_rules.py` | content-sized | Grouped bars with comparison rules |
| `ex20_cell_pathway_map.py` | 178.4 x 177.7 | Whole-cell pathway overview |

Tested with Python 3.12, Matplotlib 3.9, SciPy 1.13 and skia-pathops 0.9.2.

Run an example:

```powershell
cd skills/figure-gen/assets/examples
python ex11_bar_vs_control.py
```

The script checks the SVG and legend placement before publishing the SVG and
PNG together under `out/`. If publishing the PNG fails, it restores the previous SVG.

## Validation

Run the regression suite from the repository root with
`python skills/figure-gen/scripts/test_regressions.py`.

```powershell
python skills/figure-gen/scripts/svg_style.py check figure.svg
python skills/figure-gen/scripts/svg_style.py check figure.svg --allow-opacity
python skills/figure-gen/scripts/svg_style.py check scatter.svg `
  --stroke 0.25,0.5 --allow-opacity
python skills/figure-gen/scripts/svg_style.py fix figure.svg --out fixed.svg
python skills/figure-gen/scripts/svg_text_check.py figure.svg
```

Validate a batch:

```powershell
python skills/figure-gen/scripts/check_figures.py "figures/*.svg"
python skills/figure-gen/scripts/check_figures.py "figures/*.svg" `
  --allow-opacity
```

The checker rejects:

- extra groups, artwork outside the group, masks, clipping paths and unresolved marker references
- non-contract stroke widths or font sizes;
- non-Arial font stacks;
- missing physical dimensions or a stretched viewBox;
- embedded raster images or filters;
- text split into sibling line objects or per-character coordinate lists;
- unmatched file patterns, empty figures and damaged math labels;
- literal format strings in labels;
- overlapping labels and text outside the canvas.

## License

MIT. See [LICENSE](LICENSE).
