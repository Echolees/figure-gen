"""figure-gen palette and geometry constants.

This module is the single source of truth for colours and fixed plotting
geometry. The hex values originate from measurements of the reference figures
documented in ``references/style_reference.md``. Batches remain visually
identical only when every figure imports these constants instead of
hard-coding its own colours, line widths, or marker sizes.
"""

# --------------------------------------------------------------------------
# Core duo-tone palette: pale fill with a matching mid-tone edge
# --------------------------------------------------------------------------
PAIRS = {
    "blue":   {"fill": "#DCE9F7", "edge": "#2F70B7"},
    "orange": {"fill": "#FDEBD9", "edge": "#CD832E"},
    "green":  {"fill": "#DCF0DC", "edge": "#4F9B5F"},
    "purple": {"fill": "#EFE2FB", "edge": "#8B5FBF"},
    "grey":   {"fill": "#E8E8E8", "edge": "#7F7F7F"},
    "red":    {"fill": "#FBE0E2", "edge": "#C0323F"},
}

# Original sampled values retained for traceability. Use PAIRS for output.
MEASURED = {
    "pic1_blue_edge": "#3C78BA",
    "pic1_orange_edge": "#CD832E",
    "pic2_blue_edge": "#2467B1",
    "shared_blue_fill": "#DCE9F7",
    "shared_orange_fill": "#FDEBD9",
    "pic2_baseline": "#555555",
}

# --------------------------------------------------------------------------
# Legacy categorical marker palette retained for compatibility
# --------------------------------------------------------------------------
MARKERS = {
    "grey": "#D4D4D4",     # background / non-significant points
    "orange": "#FFC080",   # mitochondrial
    "green": "#A0FFA0",    # ER
    "purple": "#DE8BF9",   # sterol-related
    "blue": "#8BCAF3",
    "yellow": "#FFF9CC",
    "red": "#E60012",      # highlighted single point / gene of interest
}

# --------------------------------------------------------------------------
# Pastel scatter palette for volcano, MA, PCA, and UMAP panels.
# Pale fills and thin mid-tone edges remain visible on white.
# --------------------------------------------------------------------------
PASTELS = {
    "blue":   {"fill": "#AFDAF5", "edge": "#5B9BD5"},
    "yellow": {"fill": "#FCF0C4", "edge": "#EED243"},
    "green":  {"fill": "#CCF7CC", "edge": "#7FC986"},
    "purple": {"fill": "#EBD2FB", "edge": "#B98AE0"},
    "grey":   {"fill": "#D4D4D4", "edge": "#9A9A9A"},
    "red":    {"fill": "#FFB3B8", "edge": "#C0323F"},
}

# --------------------------------------------------------------------------
# SERIES: fixed fill/edge pairs for the standard project groups.
# Use SERIES[name]["fill"] and ["edge"] with 0.25 pt point edges. Black is
# reserved for labelled subgroups such as ERM and MitoM.
# --------------------------------------------------------------------------
SERIES = {
    "green":   PASTELS["green"],
    "magenta": {"fill": "#EFA3D2", "edge": "#B23A8F"},
    "blue":    PASTELS["blue"],
    "red":     PASTELS["red"],
    "yellow":  PASTELS["yellow"],
    "purple":  PASTELS["purple"],
    "orange":  {"fill": "#FCD9B8", "edge": "#D08A3A"},
    "teal":    {"fill": "#AEE7DF", "edge": "#3E9C8C"},
    "brown":   {"fill": "#E3D0BF", "edge": "#8A6A4B"},
    "grey":    PASTELS["grey"],
}

# Scatter markers in volcano, MA, PCA, and dispersion plots carry a 0.25 pt
# edge. This is the only documented exception to the 0.5 pt house stroke.
SCATTER_LW_PT = 0.25

# Scatter marker areas are in pt^2.
SCATTER = {
    "s_few": 16,        # <= ~50 points (PCA, UMAP)
    "s_sig": 10,        # highlighted subset of a dense cloud
    "s_ns": 4,          # dense background cloud
    "edge_lw": SCATTER_LW_PT,
    # Dense clouds overlap. Opacity is an explicit exception for scatter panels;
    # it prevents thousands of markers from merging into a solid block.
    "alpha_sig": 0.70,
    "alpha_ns": 0.45,
    "alpha_few": 0.85,
}

# Enrichment dot plots: each panel has only a few points, so dot area can be
# larger than in a dense scatter cloud.
DOTS = {
    "s_min": 12,
    "s_max": 50,
    "edge_lw": 0.5,
    "legend_steps": 3,
}

# --------------------------------------------------------------------------
# Fixed bar geometry in millimetres at final print size. A bar has the same
# width and spacing in every figure. The panel and canvas widths follow from
# this geometry; the geometry is never squeezed to fit a pre-set canvas.
# --------------------------------------------------------------------------
BAR = {
    "width_mm": 4.5,
    "slot_gap_mm": 1.5,
    "inner_gap_mm": 0.7,
    "h_thickness_mm": 4.5,
    "h_gap_mm": 1.5,          # row pitch = 6.0 mm
    "panel_height_mm": 36.0,
    "pad_mm": 1.5,            # first/last bar to the axis edge
}


def bar_slot_mm(n_series=1):
    """Return the fixed width of one category slot in millimetres."""
    return (n_series * BAR["width_mm"]
            + max(n_series - 1, 0) * BAR["inner_gap_mm"]
            + BAR["slot_gap_mm"])


# --------------------------------------------------------------------------
# Box-plot geometry uses exactly the bar constants. A box has the same width
# as a bar, and panel width follows from the number of categories.
# --------------------------------------------------------------------------
BOX = {
    "width_mm": BAR["width_mm"],
    "inner_gap_mm": BAR["inner_gap_mm"],
    "slot_gap_mm": BAR["slot_gap_mm"],
    "pad_mm": BAR["pad_mm"],
}


def box_slot_mm(n_series=2):
    """Return the fixed width of one box-plot category slot in millimetres."""
    return (n_series * BOX["width_mm"]
            + max(n_series - 1, 0) * BOX["inner_gap_mm"]
            + BOX["slot_gap_mm"])


# Default order for categorical colours. Every pair comes from SERIES or
# PASTELS; never introduce an ad-hoc hex value in a figure script.
CATEGORICAL_ORDER = ["blue", "magenta", "green", "yellow", "grey"]


# Significance annotation: a plain horizontal rule with an asterisk above it.
SIG = {
    "line_lw": 0.5,
    # Distance from the rule to the rendered asterisk ink. The star is anchored
    # on glyph ink rather than the font line box.
    "star_gap_mm": 0.6,
    "star_pad_mm": 0.6,
    # Clearance from the tallest drawn element crossed by the rule.
    "rule_gap_mm": 1.6,
}

# --------------------------------------------------------------------------
# Heatmap recipe for z-score matrices
# --------------------------------------------------------------------------
HEATMAP = {
    # The ramp uses the two scatter edge colours so heatmaps and scatter
    # markers occupy the same colour family.
    "stops": ["#5B9BD5", "#8FBBE4", "#C3DAEE", "#FFFFFF",
              "#F6EFC3", "#F3E383", "#EED243"],
    "vmin": -1.5,
    "vmax": 1.5,
    "clip": (-2.5, 2.5),
    "cell_border": None,      # no white separators between cells
    "colorbar": {
        "orientation": "horizontal",
        "position": "below the matrix, same width as the matrix",
        "height_mm": 3.0,
        "ticks": [-1.5, 0, 1.5],
        "label": "z-score",
    },
}

# --------------------------------------------------------------------------
# Text and rule colours
# --------------------------------------------------------------------------
TEXT = {
    "primary": "#000000",    # axis titles, tick labels, annotations
    "label": "#202020",      # compact tick / axis labels
    "secondary": "#404040",  # caption under the axis
    "value": "#555555",      # per-bar value labels
    "axis_line": "#555555",  # grey baseline of the ranked-bar panel
}

# --------------------------------------------------------------------------
# Pixel measurements from the enlarged reference figures, retained only for
# provenance. Do not use these values to size new output; the final-size
# constants are in SVG below.
# --------------------------------------------------------------------------
GEOMETRY = {
    "single_panel_in": (5.5, 5.65),
    "wide_panel_in": (7.77, 5.05),
    "square_panel_in": (7.28, 7.13),
    "panel_width_in": 7.2,
    "spine_lw": 2.25,
    "tick_len_simple": 6.75,
    "tick_len_box": 9.0,
    "tick_width": 2.0,
    "bar_edge_lw": 1.5,
    "error_lw": 2.2,
    "error_capsize": 3.8,
    "marker_size_scatter": 80,
    "marker_edge_lw": 1.2,
    "zero_line_lw": 2.0,
    "zero_line_dashes": (4.2, 3.0),
    "bar_width_single": 0.34,
    "ranked_bar_height": 0.70,
    "fontsize_single": 20.0,
    "fontsize_multi_panel": 7.0,
}

# --------------------------------------------------------------------------
# Final-size SVG constants. Lengths are points unless explicitly marked mm.
# --------------------------------------------------------------------------
SVG = {
    "stroke_pt": 0.5,
    "font_tick": 8,
    "font_axis": 10,
    "font_panel": 8,             # unused: panel letters are forbidden
    "script_ratio": 0.7,
    "tick_len_simple": 2.8,
    "tick_len_box": 4.2,
    "error_cap_width_pt": 3.0,
    "error_capsize": 1.5,
    "marker_diameter_pt": 3.2,
    "marker_s": 10,
    "highlight_marker_s": 26,
    "dash_pt": (2.1, 1.4),
    "bar_width": 0.34,           # legacy data-unit value; use BAR instead
    "ranked_bar_height": 0.70,   # legacy data-unit value; use BAR instead
    "canvas_mm": {
        "square": (65, 65),
        "wide": (130, 65),
        "tall": (65, 130),
        "panel_grid": (130, 130),
    },
    "axes_rect": {
        "square": (0.200, 0.215, 0.662, 0.646),
        "correlation_matrix": (0.308, 0.277, 0.600, 0.600),
    },
}

MM_PER_PT = 25.4 / 72.0


def mm(value):
    """Convert millimetres to inches for Matplotlib ``figsize``."""
    return value / 25.4


def pair(name):
    """Return ``(fill, edge)`` for a duo-tone series."""
    p = PAIRS[name]
    return p["fill"], p["edge"]


def apply_axes_style(ax, frame="L", grid=False, label_color="black"):
    """Apply one of the three supported axis skeletons.

    ``frame="L"`` uses left and bottom spines for bars, boxes, and lines.
    ``frame="box"`` uses all four spines for scatter and correlation plots.
    ``frame="none"`` hides the spines for the ranked-bar grey-baseline style.
    """
    for side in ("top", "right", "left", "bottom"):
        ax.spines[side].set_visible(frame != "none")
    if frame == "L":
        ax.spines["top"].set_visible(False)
        ax.spines["right"].set_visible(False)
    ax.tick_params(colors=label_color, direction="out")
    ax.grid(grid)
    if grid:
        ax.set_axisbelow(True)
    return ax


def bar_with_error(ax, x, height, err, name, width=0.34, lw=1.5, capsize=3.8,
                   elw=2.0, zorder=3):
    """Legacy reference-style bar helper.

    New final-size figures should use ``figure_gen_template.bar_geometry()``
    and the constants in ``SVG`` and ``BAR``.
    """
    fill, edge = pair(name)
    ax.bar(x, height, width=width, color=fill, edgecolor=edge, linewidth=lw,
           zorder=zorder)
    if err is not None:
        ax.errorbar(x, height, yerr=err, fmt="none", ecolor=edge,
                    elinewidth=elw, capsize=capsize, capthick=elw,
                    zorder=zorder + 1)


def panel_label(ax, letter, dx=-0.16, dy=1.04, fontsize=7, weight="bold"):
    """Panel-letter helper for an explicit user override.

    The house style forbids panel letters.
    """
    return ax.text(dx, dy, letter, transform=ax.transAxes, fontsize=fontsize,
                   fontweight=weight, va="bottom", ha="left")


def p_annotation(ax, x, y, text, fontsize=20, **kw):
    """Legacy helper for an annotation with an italic ``p``."""
    return ax.text(x, y, "$p$" + text, fontsize=fontsize, ha="center",
                   va="bottom", **kw)
