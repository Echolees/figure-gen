# Changelog

All notable changes to figure-gen are documented here.

## 2026-12-24

- Export every panel in one SVG group. Remove nested wrappers and preserve
  label transforms, editable math, multiline text and marker references.
- Use skia-pathops to cut boundary geometry without leaving clipping masks.
  A cut through editable text stops the export before either file is replaced.
- Check the group count, clipping, masks and marker references on individual
  files and batches. Keep axes and legends out of the visible-data check.

## 2026-12-15

- Decode XML entities in Matplotlib source comments before checking math labels.
  Add a regression case for inequality signs and ampersands in editable SVG text.

## 2026-12-14

- Fit vertical bars and enrichment panels to their content. Keep bar widths and
  group spacing fixed, and grow only the rows that need extra label space.
- Compute annotation positions in physical units and report stacks that cannot fit.
- Derive example summaries and statistical labels from the plotted observations,
  handle tied events and censoring, and keep module totals aligned after sorting.
- Preserve the reading order and positions of math labels in editable SVG text.
- Validate text, layout and legend placement before publishing. Restore the
  previous SVG if replacing its companion PNG fails.
- Add eight regression tests and refresh the previews for the 20 examples.

## 2026-10-30

- Preserved each source Matplotlib label as one continuous SVG `<text>` object
  instead of exporting sibling `<text>` elements or per-character positions.
- Added `assets/svg_text.py`; `ft.save(...)` now merges multi-line labels into
  `<tspan>` runs and reflows mathtext sub/superscripts without per-glyph
  `x`, `y`, `dx`, `dy`, or `rotate` lists.
- Added `scripts/svg_text_check.py` and integrated the same text-structure
  validation into `scripts/check_figures.py`.
- Updated the skill specification, example guide, repository README, and all
  20 generated example SVGs.
- Revalidated every example, the 20-file batch, and the skill structure.
  Regenerated previews are pixel-identical to the previous release.

## 2026-10-21

- Translated the skill documentation, example guide, palette comments, style
  comments, and repository README into English.
- Removed legacy product naming and all remaining local-path or historical
  measurement references.
- Removed trial narratives from maintained skill files and kept only current
  operational rules.
- Reconciled contradictions around canvas sizing, 0.25 pt scatter edges,
  heatmap group strips, and bar geometry.
- Kept the runtime behavior and figure geometry unchanged; this release is a
  documentation and metadata cleanup.
- Revalidated all 20 example SVGs and the skill structure.

## 2026-10-20

- Added the whole-cell pathway map template (`ex20_cell_pathway_map.py`).
- Added explicit rules for compartment trays, balanced columns, text-only
  compartment titles, direction/significance encoding, and external captions.
- Refreshed previews and example documentation for 20 templates.

## 2026-10-13

- Finalized fixed bar and box geometry, including grouped-bar widths and
  positions.
- Standardized comparison rules, star glyph placement, and collision clearance.
- Finalized dense-scatter, heatmap, correlation-matrix, and ranked-bar styling.
- Added batch validation for empty figures, format-string leaks, and
  out-of-canvas elements.
