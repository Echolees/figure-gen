# Changelog

All notable changes to figure-gen are documented here.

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
