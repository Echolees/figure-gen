# Reference measurements and provenance

[`svg_spec.md`](svg_spec.md) is the normative output contract. This file
records why the house constants look the way they do and how to recover a
plot from a raster when source data are unavailable. If the two documents
differ, `svg_spec.md` wins.

## Measurement basis

The house style was derived from a small set of publication-style reference
figures:

| Reference type | Structural observations |
|---|---|
| Multi-panel research figure | Small Arial-like text, restrained colour, compact axis furniture, no decorative effects |
| Paired bar chart | Pale fill with a darker matching edge, outward ticks, direct statistical annotation, no chart title |
| Ranked horizontal bars | Grey baseline without a full frame, right-aligned category labels, values outside the bar |
| Square scatter plot | Four-sided frame, near-square plotting area, direct labels, a legend in a free corner |

The source images were enlarged raster renders, not final-size vector files.
Their apparent stroke widths and font sizes are therefore not transferable
directly to print output.

## Normalisation to final size

Text was used as the scale reference. Assuming the reference tick labels
correspond to 8 pt Arial type, the enlarged images imply approximately:

| Measurement | Reference observation | Final house value |
|---|---|---|
| Default stroke | 2-3 raster px in enlarged references | **0.5 pt** |
| Tick labels | 15-24 raster px apparent height | **8 pt** |
| Axis titles and key annotations | slightly larger than tick labels | **10 pt** |
| Simple-axis tick length | about 9 raster px | **2.8 pt** |
| Boxed-axis tick length | about 16-17 raster px | **4.2 pt** |
| Error-bar cap width | about 10 raster px | **3.0 pt** |
| Scatter marker diameter | about 12-13 raster px | **3.2 pt** |
| Dense-scatter marker edge | visibly thinner than axes | **0.25 pt exception** |

To reconstruct a figure from a raster, first identify the plotting rectangle
and axis ticks, then estimate the scale from text:

```text
scale k = measured 8 pt label height (px) / expected 8 pt cap height
target pt = measured px * 0.75 / k
```

Use this only to recover proportions. Re-plot from numbers and state that the
data were recovered by pixel measurement. Never trace a screenshot into a
fake vector chart.

## Colour provenance

The tables record the reference images. Current output uses pure black
(`#000000`) for text and visible strokes while keeping the pastel fills.

The core duo-tone palette combines a pale fill with a darker, related edge:

| Role | Fill | Edge |
|---|---|---|
| First series / blue | `#DCE9F7` | `#2F70B7` |
| Second series / orange | `#FDEBD9` | `#CD832E` |
| Extra series / green | `#DCF0DC` | `#4F9B5F` |
| Extra series / purple | `#EFE2FB` | `#8B5FBF` |
| Background / not significant | `#E8E8E8` | `#7F7F7F` |
| Emphasis / mutant | `#FBE0E2` | `#C0323F` |

The blue fills were identical in the measured bar references and serve as the
anchor for the palette. The two measured dark-blue edges were close but not
identical. The earlier house palette used `#2F70B7` as a common midpoint.

Scatter plots use a separate low-saturation family:

| Role | Fill | Edge |
|---|---|---|
| Down / first group | `#AFDAF5` | `#5B9BD5` |
| Up / second group | `#FCF0C4` | `#EED243` |
| Third group | `#CCF7CC` | `#7FC986` |
| Fourth group | `#EBD2FB` | `#B98AE0` |
| Background | `#D4D4D4` | no edge |
| Highlight | `#FFB3B8` | `#C0323F` |

The heatmap ramp retains the original blue and yellow anchors:
`#5B9BD5` -> white -> `#EED243`. This keeps heatmaps and scatter markers in
the same colour family without returning to saturated defaults.

## Reference-derived rules that remain useful

- Arial-compatible sans-serif text; no bold text.
- No chart title, panel letters, grid, shadow, gradient, or 3D effect.
- White background and clean vector output.
- Use one of three axis skeletons: L-frame, full box, or no frame with a black
  baseline.
- Put a legend in a genuinely empty corner; never cover data or axis text.
- Prefer direct labels over a legend when the encoding is obvious.
- Keep one semantic colour mapping across an entire figure series.

For all final dimensions, stroke widths, typography, chart geometry, and
checker commands, use [`svg_spec.md`](svg_spec.md).
