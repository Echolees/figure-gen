# SVG figure specification: absolute final-size edition

> This file is the normative execution contract for figure generation.
> [`style_reference.md`](style_reference.md) records measurement provenance
> only. If the documents disagree, this file wins.

## 1. Fixed output values

| Item | Required value | Applies to |
|---|---|---|
| Default stroke | **0.5 pt** | Axes, ticks, bar/box edges, error bars, caps, dashed rules, leader lines, legend frames, cell outlines, and colour-bar frames |
| Dense-scatter marker edge | **0.25 pt** | Volcano, MA, PCA, UMAP, and dispersion markers only |
| Text | **8 pt or 10 pt** | 8 pt: ticks, legend, notes, captions, and value labels; 10 pt: axis titles, units, and key statistics |
| Canvas | **Final printed size, 1:1** | Use measured canvases for vertical bars (§3.3) and enrichment (§6.3); start other panels at 65 x 65 mm |
| Output master | **Vector SVG** | Never rescale the exported SVG later |
| Artwork | **One top-level `<g>`** | All panels together, no subgroups, clipping paths or masks |

Sub- and superscripts use **0.7 x** the base size: 7 pt with 10 pt text and
5.6 pt with 8 pt text. The checker recognises these reduced sizes separately.

## 2. Units and coordinate system

### 2.1 Conversion

| Value | pt | mm | CSS px at 96 dpi |
|---|---:|---:|---:|
| House stroke | 0.5 | 0.1764 | 0.667 |
| Small text | 8 | 2.822 | 10.667 |
| Large text | 10 | 3.528 | 13.333 |

### 2.2 One SVG user unit must equal one point

Matplotlib's default form is preferred:

```xml
<svg width="240.945pt" height="204.094pt"
     viewBox="0 0 240.945 204.094">
```

Here `stroke-width="0.5"` is 0.5 pt and `font-size="8"` is 8 pt.

A physical millimetre canvas with a point-based viewBox is also valid:

```xml
<svg width="85mm" height="72mm"
     viewBox="0 0 240.945 204.094">
```

This is valid only when `viewBox width / physical width in pt = 1`.

### 2.3 Scaling failures

| Failure | Consequence | Fix |
|---|---|---|
| Change physical width without changing the viewBox | One user unit becomes a different number of points; strokes and text scale together and miss the house values | Re-emit at the intended size or scale the viewBox consistently |
| Provide only `viewBox`, without physical `width` and `height` | The final size is undefined and layout software may scale arbitrarily | Add `width` and `height` with units |
| Drag-resize an SVG in Word, PowerPoint, Illustrator, or Inkscape | 0.5 pt strokes and 8/10 pt text no longer match the contract | Return to the script, change the canvas, and regenerate |

`vector-effect="non-scaling-stroke"` locks strokes but not text and is not part
of this specification.

## 3. Canvas and layout

### 3.1 Base footprint

For vertical bars and enrichment columns, use the content-sized layouts in §3.3 and §6.3.
The reference unit is **U = 65 mm**, the footprint of one panel including its
axis titles, tick labels, legend, and any table below the axis.

| Content | Preferred canvas |
|---|---|
| One panel | **65 x 65 mm** |
| 2-4 panels | **130 x 130 mm** |
| 5-9 panels | **195 x 195 mm** |

If the square layout does not fit, determine which dimension overflows and
keep the other side at **65 mm**:

- Vertical overflow: use `65 x H`, such as a 30-row heatmap at `65 x 130`.
- Horizontal overflow: use `W x 65`, such as a forest plot at `100 x 65`.
- Overflow in both dimensions: move up to the next square layout and try
  again.

The canvas must be the smallest rectangle that fits the content. Do not round
up to a visually convenient size. The overall aspect ratio must remain within
**1:2 to 2:1**. Avoid narrow strips such as 1:3 or 3:1.

### 3.2 Plot area

- Keep the plotting area close to square whenever the chart type permits.
- Count every visible component when deciding whether the canvas fits: axis
  titles, tick labels, wrapped labels, legends, annotations, captions, colour
  bars, and tables.
- Use `fig.add_axes([...])` or `ft.panel(...)` with explicit millimetre
  geometry. Do not use `tight_layout()`, which changes measured proportions.
- Use 130 x 130 mm or 195 x 195 mm grids before considering an elongated
  multi-panel canvas.
- A content-driven canvas is allowed for a whole-cell schematic or another
  genuinely non-chart composition; document the size in the script.

### 3.3 Bar-chart canvas override

Bars and boxes have fixed physical geometry, so their canvases are not forced
to 65 x 65 mm:

- Keep the reference plotting height of 36 mm. For a standalone vertical bar chart,
  pass `fit_bar_height=True` to `ft.save` after placing all labels, keys and captions.
  The final height includes the measured content and 2 mm at each end.
- The horizontal dimension follows the label gutter plus the number of
  categories and the fixed slot width.
- Ten categories may require a canvas wider than 65 mm. Never shrink bar
  width or spacing to preserve a square canvas.

The implementation source of truth is
`assets/figure_gen_template.py`:

```python
panel_w, bar_w, offset, xlim = ft.bar_geometry(n_categories, n_series)
panel_w, box_w, offset, xlim = ft.box_geometry(n_categories, n_series)
panel_w, thickness, ylim = ft.hbar_geometry(n_categories)
```

## 4. Strokes, fills, and vector output

1. Use **0.5 pt** for every default stroke.
2. Dense-scatter marker edges may use **0.25 pt**. No other 0.25 pt elements
   are permitted.
3. Use `stroke-linecap="butt"` and `stroke-linejoin="miter"`.
4. Use `stroke-dasharray="2.1 1.4"` for dashed rules and reference lines.
5. Do not use hairlines, zero-width strokes, filters, shadows, bevels, or 3D
   effects.
6. Every filled data mark must have a matching mid-tone edge unless it is a
   dense background cloud where an edge would inflate the file size.
7. If an element has no fill, write `fill="none"`. If it has no stroke, write
   `stroke="none"`.
8. Do not embed raster images with `<image>`. The master figure must remain
   vector.
9. Opacity is allowed only for overlapping dense-scatter clouds and the
   documented box-jitter variant. Pre-mix pale colours instead of using
   transparency everywhere else.

## 5. Typography

| Role | Size | Style |
|---|---:|---|
| Tick labels, legend, notes, captions, value labels | **8 pt** | Regular |
| Axis titles, units, key statistics | **10 pt** | Regular; italicise statistical symbols |
| Sub- and superscripts | 0.7 x base | Same family as the text |

Additional rules:

- Use `Arial, Helvetica, sans-serif`. For Chinese labels, append
  `Microsoft YaHei` or `SimHei` without increasing the size.
- Use only 8 pt and 10 pt in the main text. Do not introduce 9, 11, or 12 pt.
- Keep text editable as `<text>`; in Matplotlib use `svg.fonttype: none`.
- Italicise `p`, `P`, `n`, and `r`; keep digits and operators upright.
- Use true sub- and superscripts, not literal `_2`.
- Do not use bold text.
- Do not add a chart title.
- **Do not add panel letters (`a`, `b`, `c`) anywhere.** Identify panels by
  axis titles, semantics, and position.
- **Illustrator text structure:** each source `matplotlib.text.Text` artist must
  remain one `<text>` element. Multi-line text uses child `<tspan>` lines.
  Matplotlib's per-glyph `x`, `y`, `dx`, `dy`, or `rotate` coordinate lists
  must be collapsed by `ft.save(...)`. Never deliver text where Illustrator
  would import each letter as a separate object.

## 6. Colour system

### 6.1 Duo-tone data palette

| Series | Fill | Edge |
|---|---|---|
| Blue / first group / down | `#DCE9F7` | `#2F70B7` |
| Orange / second group | `#FDEBD9` | `#CD832E` |
| Green / third group | `#DCF0DC` | `#4F9B5F` |
| Purple / fourth group | `#EFE2FB` | `#8B5FBF` |
| Grey / not significant | `#E8E8E8` | `#7F7F7F` |
| Red / emphasis | `#FBE0E2` | `#C0323F` |

Use `PAIRS[name]` from `assets/figure_gen_palette.py`. Do not write ad-hoc hex
values in a figure script.

### 6.2 Dense scatter

| Semantic role | Fill | Edge | Marker area | Fill/stroke opacity |
|---|---|---|---:|---:|
| Down / first group | `#AFDAF5` | `#5B9BD5` | 16, 10, or 4 pt^2 | 0.85 / 0.70 / 0.45 |
| Up / second group | `#FCF0C4` | `#EED243` | 16, 10, or 4 pt^2 | 0.85 / 0.70 / 0.45 |
| Third group | `#CCF7CC` | `#7FC986` | 16, 10, or 4 pt^2 | 0.85 / 0.70 / 0.45 |
| Fourth group | `#EBD2FB` | `#B98AE0` | 16, 10, or 4 pt^2 | 0.85 / 0.70 / 0.45 |
| Background / not significant | `#D4D4D4` | none | 4 pt^2 | 0.45 |
| Highlighted point | `#FFB3B8` | `#C0323F` | 12-16 pt^2 | 0.85 |

Rules:

- Few points: use marker area about 16 pt^2.
- Dense clouds: draw the highlighted subset at about 10 pt^2 and keep the
  background at about 4 pt^2.
- Use 0.25 pt edges on visible scatter markers; background clouds may omit an
  edge to reduce file size.
- Do not use a saturated tab10 or viridis fill for dense categories.
- Leave at least 12% head-room beyond the outermost marker on each plotted
  axis.

### 6.3 Enrichment dot plots

- Use equal widths and start square. Call `ft.fit_dot_column` after setting wrapped labels.
  Extra lines increase only their own row's pitch and the containing panel's height.
  Align the footer legend to the returned right edge (ex3).
- Take −log10(adjusted p) from a positive, full-precision probability. Pass the pooled x values
  of comparable panels to `ft.dot_limits`. Use a shared explicit range when required.
  Keep the bar baseline convention separate from the numeric scale of a dot plot.
- Map Count linearly to dot area from **12 to 50 pt^2**.
- Provide a three-step size legend: minimum, middle, maximum.
- Reserve at least 12% x-axis head-room so the largest dot is never clipped.
- Put long category labels in the left gutter and truncate only after the
  available wrapped-line budget is exhausted; the practical limit is 30
  characters per line.
- Use 10-12 rows per panel when the source data support that density.
- Combine the direction key and size legend into two compact rows aligned to
  the right edge of the plotting area.

### 6.4 Heatmaps

The z-score ramp is:

```text
#5B9BD5 -> #8FBBE4 -> #C3DAEE -> #FFFFFF
        -> #F6EFC3 -> #F3E383 -> #EED243
```

- Default range: `vmin = -1.5`, `vmax = +1.5`.
- Compute the 98th percentile of `abs(z)`. If it is below 1.25, tighten the
  symmetric range to that percentile, with a floor of 0.8. If it is 1.25 or
  greater, keep +/-1.5.
- Explicit ranges for correlation and distance matrices override the adaptive
  z-score rule.
- Do not draw white separators between cells. With `pcolormesh`, use
  `edgecolors="face"`, `linewidth=0.5`, and `antialiased=False` to suppress
  anti-aliasing seams without creating a visual grid.
- Do not use `imshow`; it may embed a raster.
- Rotate sample labels 90 degrees below the matrix.
- Do **not** draw a group strip or add group names. Read groups from sample
  name prefixes.
- Put the horizontal colour bar directly below the sample labels, exactly as
  wide as the matrix, with ticks below it.
- Wrap row labels on word boundaries without truncation.

## 7. Fixed geometry and annotation

### 7.1 General axis furniture

| Element | Value |
|---|---:|
| Default tick length, L-frame | 2.8 pt |
| Default tick length, full box | 4.2 pt |
| Tick label padding | 2 pt |
| Error-bar cap width | 3.0 pt total (`capsize=1.5`) |
| Error-bar thickness | 0.5 pt |
| Default scatter diameter | 3.2 pt (`s` about 10 pt^2) |
| Highlighted scatter area | about 26 pt^2 |
| Reference-line dash | 2.1 pt on, 1.4 pt off |

Use one of three axis skeletons:

1. **L-frame:** left and bottom spines, black; bars, boxes, lines.
2. **Full box:** all four spines; scatter, correlation, heatmap outer frame.
3. **No frame:** no spines; grey `#555555` baseline for ranked bars.

No grid is allowed by default. Ticks point outward and appear only on the
left and bottom axes. Do not add chart titles.

### 7.2 Bars

All values come from `figure_gen_palette.BAR`:

| Element | Fixed value |
|---|---:|
| Vertical bar width | **4.5 mm** |
| Gap between neighbouring bars or groups | **1.5 mm** |
| Gap between bars inside one group | **0.7 mm** |
| Horizontal bar thickness | **4.5 mm** |
| Horizontal row pitch | **6.0 mm** |
| Reference bar-panel height | **36 mm** |
| First/last bar to axis edge | **1.5 mm** |

Use the helpers:

```python
panel_w, bar_w, offset, xlim = ft.bar_geometry(n_categories, n_series)
centres = ft.bar_positions(category, n_series, offset)
```

The returned `offset` is half the pitch between neighbouring bars. Never
derive bar positions with hand-written `centre +/- k` arithmetic.

Grouped bar canvases must include the outermost bar in every group. Never
compute panel width from a single bar when `n_series >= 2`.

Jittered raw points on bars:

- Marker area: 16 pt^2.
- Alpha: 0.85.
- Fill: pastel; edge: matching mid-tone, 0.5 pt.
- Draw points at `zorder=3` and error bars at `zorder=4`.
- Use `ft.jitter_offsets(n, bar_width, rng)`, which samples uniformly inside
  +/-0.35 bar widths. Do not scale jitter to the category slot.
- Bars that represent a single measurement (for example library size) do not
  get raw points; say so in the caption.

### 7.3 Boxes

Boxes use the same constants as bars:

| Element | Fixed value |
|---|---:|
| Box width | **4.5 mm** |
| Two boxes inside a category | **0.7 mm** apart |
| Gap between categories | **1.5 mm** |
| First/last box to axis edge | **1.5 mm** |

Use `ft.box_geometry(n_categories, n_series)`. A small-multiple grid gives
each cell the height required by its row count; do not compress boxes to fit
an arbitrary canvas.

### 7.4 Significance annotations

- Draw a plain horizontal rule, 0.5 pt, with no end stubs.
- Span exactly the two bars or groups used for that comparison.
- Place the rule above the tallest drawn element it crosses: bar top, error
  cap, or topmost jittered marker edge.
- Clearance from the tallest element to the rule is
  `SIG["rule_gap_mm"] = 1.6 mm`.
- Clearance from the rule to the rendered asterisk ink is
  `SIG["star_gap_mm"] = 0.6 mm`.
- Use `ft.place_rules(comparisons, positions, tops, panel_height_mm, marker_mm=...)`.
  By default the tallest label or data mark has 2.5 mm of space above it. Choose tick
  intervals independently. A supplied upper limit acts as a minimum for shared axes.
  Recompute positions using the final shared limit. If stacked comparisons consume the
  available height, increase the plotting height or split the comparisons across panels.
- Use Arial's normal `*` glyph. Do not switch to Symbol font.
- Put the symbol-to-p-value mapping in the caption.

Valid alternatives to stars are direct values such as `RR 2.16` and an
italic `p < 1e-10`, but use one convention consistently within a batch.

### 7.5 Ranked bars

- Use 4.5 mm bar thickness and 6.0 mm row pitch.
- Use no left spine and a grey `#555555` bottom baseline.
- Fill encodes direction; edge encodes significance:
  - Black edge: FDR < 0.05.
  - Grey edge `#9A9A9A`: FDR >= 0.05.
- Do not grey out every non-significant bar; that destroys the direction
  encoding.
- Put value labels at the outer end of the bar in `#555555`.

### 7.6 Captions and keys

- Every delivered figure must be interpretable without the manuscript
  caption.
- Reserve the caption band before placing axes, using
  `ft.caption_band_mm(text)`.
- Use `ft.caption(...)`; it measures rendered width and raises rather than
  letting text run outside the canvas.
- Put an 8 pt caption at the lower edge, usually in `#555555`.
- Put a legend in a genuinely empty corner. If no corner is free, use a
  right-aligned `legend_strip(...)` in the reserved bottom band.
- A series of related panels repeats one identical caption/key; do not invent
  a different caption per panel.

## 8. Standard implementation workflow

```python
import sys
from pathlib import Path

sys.path.insert(0, str(Path("assets").resolve()))
import figure_gen_template as ft
import figure_gen_palette as fp

fig = ft.new_figure(65, 65)
ax = ft.panel(fig, 65, 65, left=13, bottom=14, width=43, height=42)

# Plot here. Use fp colours and ft geometry helpers.

ft.save(fig, "fig")
```

`ft.save(...)` writes:

- `fig.svg` as the vector master;
- `fig.png` as a 600 dpi preview;
- a style-check result that must end with `result : OK`.

The SVG exporter merges multiline labels first, then moves transforms onto the
individual objects in paint order. A single root-level `<defs>` holds styles
and shared marker paths. At panel edges, `skia-pathops` intersects painted
geometry with the boundary. Fully hidden marks disappear. A cut stroke becomes
a filled vector outline separate from the fill, with its original width recorded
for validation. Ordinary strokes stay editable as strokes. If a label would be
cut, move it inside the panel or explicitly position it outside with
`clip_on=False`. Export fails before replacing either file in that case.

For dense scatter:

```python
ft.save(fig, "fig", allow_opacity=True)
```

For mixed 0.25/0.5 pt strokes:

```python
ft.save(fig, "fig", stroke="0.25,0.5",
        allow_opacity=True)
```

Then validate the original file with
`scripts/svg_style.py check --stroke 0.25,0.5 --allow-opacity`.

## 9. Automated validation

Single file:

```powershell
python scripts/svg_style.py check fig.svg
python scripts/svg_style.py check dense_scatter.svg `
  --stroke 0.25,0.5 --allow-opacity
```

Automatic repair:

```powershell
python scripts/svg_style.py fix fig.svg --out fig.fixed.svg
```

Machine-readable report:

```powershell
python scripts/svg_style.py check fig.svg --json report.json
```

The checker parses SVG/CSS style rules and converts user units through
`viewBox / physical width in pt`. It detects stretched SVGs, wrong stroke
widths, disallowed font sizes, non-Arial font stacks, missing text sizes,
embedded raster images, filters, and unexpected opacity.

Batch validation:

```powershell
python scripts/check_figures.py "outputs/*/figures/*.svg"
python scripts/check_figures.py "figs/*.svg" --allow-opacity
python scripts/check_figures.py "figs/*.svg" `
  --stroke-exceptions "volcano*.svg:0.25,0.5" --allow-opacity
```

The batch check rejects empty matches, missing data marks, text outside the canvas,
overlapping labels, broken math and leaked formatting tokens. It targets Matplotlib SVGs.
The text check compares the math source and the exported glyph order, including inline
italics and trailing scripts. Inspect original source data when assessing statistical validity.

`ft.save` also checks legends against a separate render of plotted marks. Both files are
written into a private staging directory beside the target. A failure during validation
preserves the previous pair. A failure replacing the PNG rolls the SVG back.

### Statistical consistency

- Keep identifiers, counts, denominators and test results in a single row when sorting (ex15).
- Reuse source tests or compute them according to the experiment. Draw sample points, means,
  SD and comparisons from the same observations. Report the comparison family and adjustment.
- In Kaplan–Meier plots use the risk set immediately before each unique time. Apply all
  events together, then mark censorings on the updated curve. Compute the log-rank p-value
  from those same observations. Undefined tests must be labelled as unavailable.
- Run `python scripts/test_regressions.py` from a writable directory when changing the helpers.

## 10. Delivery checklist

1. SVG has physical `width` and `height` plus a viewBox with one user unit per
   point.
2. `svg_style.py check` returns `result : OK`.
3. All default strokes are 0.5 pt; only dense-scatter marker edges use 0.25 pt.
4. Main text uses only 8 pt and 10 pt Arial; `p`, `P`, `n`, and `r` are italic.
5. Fills and edges are paired; no ad-hoc colours.
6. No raster image, filter, shadow, or unnecessary transparency.
7. Canvas is final-size and uses explicit axis rectangles.
8. No chart title, grid, or panel letters.
9. Bars and boxes follow fixed physical geometry.
10. Labels wrap completely and remain inside their gutters.
11. Captions and keys are present and legible without the manuscript caption.
12. The whole batch passes `check_figures.py` with no empty figures or
    out-of-canvas elements.
13. Deliver the SVG and the generating script; keep PNG only as a preview.
14. `scripts/svg_text_check.py` reports every label as Illustrator-friendly
    continuous text (one `<text>` per source label, no per-glyph position lists).
15. The SVG contains one top-level artwork group, no other `<g>` elements,
    and no clipping paths, masks or dangling marker references.

## 11. Extended chart conventions

These chart types follow the same canvas, colour, typography, and vector
contract:

| Chart | Axis skeleton | Colour | Key rules |
|---|---|---|---|
| Box + jitter | L-frame | Duo-tone | 0.5 pt median/whiskers; jittered points `s=4`, `alpha=0.55`; stagger adjacent p-value labels |
| Line / time course | L-frame | Duo-tone | 0.5 pt line; pre-mixed pale CI band with `linewidth=0`; marker `s` about 16; direct labels at endpoints |
| Forest plot | Bottom axis only | Duo-tone | Point `s` about 16 with 0.5 pt CI whiskers; dashed zero line; category labels left; value column right in `#555555` |
| Kaplan-Meier | L-frame | Duo-tone | Post-step curve, 0.5 pt; censor ticks as `marker="|"`; log-rank p at 10 pt; three-line risk table below the axis |
| Correlation matrix | Full box | Blue-white-yellow heatmap ramp | `vmin/vmax = +/-1`; no separators; horizontal colour bar same width as matrix; `Spearman r` label |
| Stacked composition | L-frame | Four pastel colours | Fixed physical bar width; 0.5 pt white separators; label segments >=12% directly |
| Dot / enrichment plot | L-frame | Pastel family | See section 6.3 |
| Pie / doughnut | No frame | Duo-tone or pastel | 0.5 pt white separators; direct labels with 0.5 pt leaders; use stacked bars above five categories |
| Network / pathway | No frame | Grey background plus semantic colours | 0.5 pt node outline and edges; label only key nodes; two-row key |
| Whole-cell pathway map | No frame, custom cell outline | Grey trays plus semantic cards | Fill = direction, edge = significance; text-only compartment titles; balanced equal-height columns; key and caption outside cell |
| Density / distribution | L-frame | Duo-tone | 0.5 pt curve; pre-mixed pale fill; no black histogram frame |

Do not use 3D charts, ridge plots, or dual y-axes in the house style. Split
the comparison into separate 2D panels instead.

### 11.1 Multi-panel rules

1. Use one palette system per figure and one semantic colour mapping across
   all panels.
2. Prefer direct annotation. Use a legend only when four or more items require
   explanation or the colour mapping is not obvious.
3. Never add panel letters. Panel titles, axis titles, and position must carry
   the interpretation.
4. Check every new chart type with `svg_style.py check`; use
   `--allow-opacity` only for valid dense-scatter or box-jitter panels.
5. Put a legend in the free corner of the specific data pattern. Do not move a
   legend onto an axis, tick label, or point.
6. Tables below an axis use a three-line format: top, header, and bottom rules,
   all 0.5 pt and exactly as wide as the plotting area. Lock columns to x ticks
   and use a uniform row pitch of about 3.5-4 mm.
7. For symmetric comparisons, use a symmetric x range `[-L, +L]` and place
   side labels at `-L/2` and `+L/2`, centred on each side.
8. Stacked count bars print one compact label outside the bar, not separate
   numbers inside narrow segments. Reserve right-side head-room for the
   longest label.
9. Every filled component carries a fill/edge pair except dense background
   clouds. This includes every stacked segment, box, legend swatch, and any
   explicit strip component.
10. A figure series uses one identical caption and key. Do not repeat
    slightly different versions for each panel.
11. When an existing raster is the only source, reconstruct values and
    geometry according to `style_reference.md`; never trace it as fake vector
    artwork.
