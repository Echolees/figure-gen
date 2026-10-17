"""figure-gen palette - the single source of colour and geometry truth.

Every hex value was measured from the reference figures (see
references/style_reference.md), not guessed. Figures produced in different
batches only stay identical if they all import these constants instead of
hard-coding colours, line widths or marker sizes in the individual scripts.
"""

# --------------------------------------------------------------------------
# core duo-tone palette (light fill + saturated edge), as in ͼƬ1 / ͼƬ2
# --------------------------------------------------------------------------
PAIRS = {
    "blue":   {"fill": "#DCE9F7", "edge": "#2F70B7"},
    "orange": {"fill": "#FDEBD9", "edge": "#CD832E"},
    "green":  {"fill": "#DCF0DC", "edge": "#4F9B5F"},
    "purple": {"fill": "#EFE2FB", "edge": "#8B5FBF"},
    "grey":   {"fill": "#E8E8E8", "edge": "#7F7F7F"},
    "red":    {"fill": "#FBE0E2", "edge": "#C0323F"},
}

# measured originals, kept for traceability
MEASURED = {
    "pic1_blue_edge": "#3C78BA",
    "pic1_orange_edge": "#CD832E",
    "pic2_blue_edge": "#2467B1",
    "shared_blue_fill": "#DCE9F7",
    "shared_orange_fill": "#FDEBD9",
    "pic2_baseline": "#555555",
}

# --------------------------------------------------------------------------
# scatter / categorical marker palette, as in ScreenShot_*.png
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
# pastel scatter palette (light blue / yellow / green / purple + grey)
# Default for scatter-type panels (volcano, MA, PCA, UMAP): bigger points with
# pastel fill + a thin mid-tone edge, so they stay visible on white.
# --------------------------------------------------------------------------
PASTELS = {
    # low-saturation pastels: fills sit close to white, edges are mid-tone only
    "blue":   {"fill": "#AFDAF5", "edge": "#5B9BD5"},
    "yellow": {"fill": "#FCF0C4", "edge": "#EED243"},
    "green":  {"fill": "#CCF7CC", "edge": "#7FC986"},
    "purple": {"fill": "#EBD2FB", "edge": "#B98AE0"},
    "grey":   {"fill": "#D4D4D4", "edge": "#9A9A9A"},
    "red":    {"fill": "#FFB3B8", "edge": "#C0323F"},
}

# --------------------------------------------------------------------------
# SERIES: fixed fill + edge pairs (Chol/MF project standard, 2026-10-12)
# Every entry sits in the same lightness band (pastel fill + mid-tone edge) so
# any combination stays consistent.  Use SERIES[name]["fill"] / ["edge"] with
# linewidths 0.25 pt for points; black is the reserved edge colour for the
# labelled sub-groups (ERM / MitoM).
# --------------------------------------------------------------------------
SERIES = {
    "green":   PASTELS["green"],                            # ER
    "magenta": {"fill": "#EFA3D2", "edge": "#B23A8F"},      # Mito
    "blue":    PASTELS["blue"],                             # Sterol / third group
    "red":     PASTELS["red"],
    "yellow":  PASTELS["yellow"],
    "purple":  PASTELS["purple"],
    "orange":  {"fill": "#FCD9B8", "edge": "#D08A3A"},
    "teal":    {"fill": "#AEE7DF", "edge": "#3E9C8C"},
    "brown":   {"fill": "#E3D0BF", "edge": "#8A6A4B"},
    "grey":    PASTELS["grey"],
}

# scatter marker sizes (pt^2) for pastel points
SCATTER = {
    "s_few": 16,        # <= ~50 points (PCA, UMAP)
    "s_sig": 10,        # highlighted subset of a dense cloud
    "s_ns": 4,          # dense background cloud
    "edge_lw": 0.5,
    # dense clouds overlap; without transparency the mass looks like a solid blob,
    # so scatter markers are allowed to use fill/stroke opacity (documented exception)
    "alpha_sig": 0.70,
    "alpha_ns": 0.45,
    "alpha_few": 0.85,
}

# dot plots (GO / pathway enrichment): size encodes Count, few points per panel,
# so the dots can be much larger than in a dense scatter
DOTS = {
    "s_min": 12,        # smallest Count
    "s_max": 50,        # largest Count
    "edge_lw": 0.5,
    "legend_steps": 3,  # 3-step size legend under the panels
}

# --------------------------------------------------------------------------
# FIXED bar geometry (mm at final print size) - measured from the library-size
# panel of the reference QC figure. These are constants: a bar is always the
# same width and the spacers are always the same, independent of how many
# categories a figure has. The panel width follows from the category count.
# --------------------------------------------------------------------------
BAR = {
    "width_mm": 4.5,          # every vertical bar (fixed by the user 2026-09-29)
    "slot_gap_mm": 1.5,       # spacer between neighbouring bars / groups (fixed)
    "inner_gap_mm": 0.7,      # spacer between the bars inside one group (scaled from the
                              # previous 0.8 mm by the same 4.5/5.3 ratio)
    "h_thickness_mm": 4.5,    # horizontal bars use the SAME width as vertical bars
    "h_gap_mm": 1.5,          # spacer between horizontal bars -> row pitch 6.0 mm
    "panel_height_mm": 36.0,  # plot-area height of the reference bar panel (ex4 panel a)
    "pad_mm": 1.5,            # first/last bar to the axis edge = same as the bar-to-bar gap
}


def bar_slot_mm(n_series=1):
    """Width of one category slot: bar(s) + fixed spacers (8.6 mm for one series)."""
    return (n_series * BAR["width_mm"]
            + max(n_series - 1, 0) * BAR["inner_gap_mm"]
            + BAR["slot_gap_mm"])


# --------------------------------------------------------------------------
# box-plot geometry (2026-10-13): a box uses exactly the BAR constants, so a
# box is as wide as a bar and the spacers are the same too.  The PANEL width
# follows from the category count - never shrink a box to fit a canvas.
# --------------------------------------------------------------------------
BOX = {
    "width_mm": BAR["width_mm"],            # 4.5 mm, same as a bar
    "inner_gap_mm": BAR["inner_gap_mm"],    # 0.7 mm between the boxes of one category
    "slot_gap_mm": BAR["slot_gap_mm"],      # 1.5 mm between categories
    "pad_mm": BAR["pad_mm"],                # 1.5 mm to each axis end
}


def box_slot_mm(n_series=2):
    """Width of one box-plot category slot: boxes + spacers (11.2 mm for 2 boxes)."""
    return (n_series * BOX["width_mm"]
            + max(n_series - 1, 0) * BOX["inner_gap_mm"]
            + BOX["slot_gap_mm"])


# scatter markers (volcano / MA / PCA / dispersion) carry a 0.25 pt edge - the
# one documented exception to the "everything is 0.5 pt" rule (2026-10-13)
SCATTER_LW_PT = 0.25

# default assignment order for categorical colours; every fill/edge pair comes
# from SERIES / PASTELS, never from an ad-hoc hex value (2026-10-13)
CATEGORICAL_ORDER = ["blue", "magenta", "green", "yellow", "grey"]


# significance markers: a plain horizontal rule with the label right above it
SIG = {
    "line_lw": 0.5,           # same 0.5 pt as every other stroke
    # rule -> star INK.  The label is anchored on the glyph ink, not on the font
    # line box (Arial's asterisk ink starts 1.20 mm above the baseline), so this is
    # the distance a reader actually sees.  0.25 mm read as "welded to the rule",
    # 0.6 mm keeps the star visually attached but separate (2026-10-13).
    "star_gap_mm": 0.6,
    "star_pad_mm": 0.6,       # equal air above/below the star when rules stack
    # drawn top of the bar (whisker cap / topmost jittered marker) -> rule.
    # 1.0 mm looked cramped next to a tall whisker, 1.6 mm reads as deliberate air.
    "rule_gap_mm": 1.6,
}

# --------------------------------------------------------------------------
# heatmap recipe (z-score matrices)
# --------------------------------------------------------------------------
HEATMAP = {
    # blue -> white -> yellow built from the two scatter EDGE colours, so the
    # matrix sits in the same colour family as the markers (mid saturation:
    # the earlier deep ramp read too strong, the pale pair read washed out)
    "stops": ["#5B9BD5", "#8FBBE4", "#C3DAEE", "#FFFFFF",
              "#F6EFC3", "#F3E383", "#EED243"],
    "vmin": -1.5, "vmax": 1.5,     # tighter than the data range -> enough colour
    "clip": (-2.5, 2.5),           # values outside are clipped (saturated colour)
    "cell_border": None,           # no white separators between cells
    "colorbar": {
        "orientation": "horizontal",
        "position": "below the matrix, same width as the matrix",
        "height_mm": 3.0,
        "ticks": [-1.5, 0, 1.5],
        "label": "z-score",
    },
}

# --------------------------------------------------------------------------
# text & rule colours
# --------------------------------------------------------------------------
TEXT = {
    "primary": "#000000",    # axis titles, tick labels, annotations (ͼƬ1, 散点图)
    "label": "#202020",      # tick / axis labels (ͼƬ2)
    "secondary": "#404040",  # figure caption under the axis (ͼƬ2)
    "value": "#555555",      # per-bar value labels (ͼƬ2)
    "axis_line": "#555555",  # grey baseline of the ranked-bar panel (ͼƬ2)
}

# --------------------------------------------------------------------------
# layout constants (px @96 dpi -> pt)
# --------------------------------------------------------------------------
GEOMETRY = {
    "single_panel_in": (5.5, 5.65),   # ͼƬ1 canvas, 528 x 542 px @96 dpi
    "wide_panel_in": (7.77, 5.05),    # ͼƬ2 canvas, 746 x 485 px @96 dpi
    "square_panel_in": (7.28, 7.13),  # screenshot canvas, 699 x 684 px @96 dpi
    "panel_width_in": 7.2,            # 183 mm full-width multi-panel page
    "spine_lw": 2.25,                 # 3 px
    "tick_len_simple": 6.75,          # 9 px
    "tick_len_box": 9.0,              # 12 px
    "tick_width": 2.0,                # 2-3 px
    "bar_edge_lw": 1.5,               # 2 px
    "error_lw": 2.2,                  # 3 px
    "error_capsize": 3.8,             # 10 px full width @96 dpi
    "marker_size_scatter": 80,        # s in pt^2, ~12-13 px diameter @96 dpi
    "marker_edge_lw": 1.2,
    "zero_line_lw": 2.0,
    "zero_line_dashes": (4.2, 3.0),   # 8.5 px on / 5.5 px off @96 dpi
    "bar_width_single": 0.34,         # grouped bars: 46 px of a 135 px group pitch
    "ranked_bar_height": 0.70,        # 20 px bar of a 28.5 px pitch
    "fontsize_single": 20.0,          # canvas ~5.5-7.8 in
    "fontsize_multi_panel": 7.0,      # canvas 7.2 in (183 mm) multi-panel
}

# --------------------------------------------------------------------------
# SVG / print-ready constants -- absolute pt, no scaling allowed
# （除非特别说明，所有长度单位都是 pt；画布尺寸是 mm）
# --------------------------------------------------------------------------
SVG = {
    "stroke_pt": 0.5,                 # 轴线、刻度、柱边、误差棒、虚线、图例框 —— 全部 0.5
    "font_tick": 8,                   # 刻度、图例、注释、数值标签
    "font_axis": 10,                  # 轴标题、关键标注
    "font_panel": 8,                  # 未使用：本技能不加面板字母（硬规则）
    "script_ratio": 0.7,              # 上下标 = 0.7 x 基准 -> 10pt 基准给 7pt
    "tick_len_simple": 2.8,           # 柱状/箱线/折线（左+下轴线）
    "tick_len_box": 4.2,              # 散点/相关（方框轴线）
    "error_cap_width_pt": 3.0,        # 误差棒帽总宽
    "error_capsize": 1.5,             # matplotlib capsize（帽宽 = 2 x capsize）
    "marker_diameter_pt": 3.2,        # 散点直径；matplotlib s ≈ 10
    "marker_s": 10,
    "highlight_marker_s": 26,         # 高亮单点（红色菱形）
    "dash_pt": (2.1, 1.4),            # 零线/参考线 dasharray
    "bar_width": 0.34,                # 数据单位，与画布缩放无关
    "ranked_bar_height": 0.70,
    "canvas_mm": {                    # 成品尺寸：65 × 65 优先
        "square": (65, 65),           # 单面板首选
        "wide": (130, 65),            # 横向放不下时（保住高 65）
        "tall": (65, 130),            # 纵向放不下时（保住宽 65）
        "panel_grid": (130, 130),     # 2–4 面板
    },
    "axes_rect": {                    # left, bottom, width, height（按 8/10 pt 复核过）
        "square": (0.200, 0.215, 0.662, 0.646),              # 单面板 65 × 65（同 ex5）
        "correlation_matrix": (0.308, 0.277, 0.600, 0.600),  # 方形绘图区（同 ex9）
    },
}

MM_PER_PT = 25.4 / 72.0               # 0.35278 mm


def mm(value):
    """mm -> inch, for figsize=(mm(65), mm(65))."""
    return value / 25.4


def pair(name):
    """('fill', 'edge') tuple for a duo-tone series."""
    p = PAIRS[name]
    return p["fill"], p["edge"]


def apply_axes_style(ax, frame="L", grid=False, label_color="black"):
    """Apply the reference axis furniture to `ax`.

    frame="L"   left + bottom spines, both solid black   (bar charts, ͼƬ1)
    frame="box" all four spines, black                   (scatter, screenshot)
    frame="none" no spines, grey baseline at the bottom  (ranked bars, ͼƬ2)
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
    """Bar with the reference duo-tone look: light fill + saturated edge + matching error bar."""
    fill, edge = pair(name)
    ax.bar(x, height, width=width, color=fill, edgecolor=edge, linewidth=lw,
           zorder=zorder)
    if err is not None:
        ax.errorbar(x, height, yerr=err, fmt="none", ecolor=edge,
                    elinewidth=elw, capsize=capsize, capthick=elw, zorder=zorder + 1)


def panel_label(ax, letter, dx=-0.16, dy=1.04, fontsize=7, weight="bold"):
    """Panel letter helper. The house style forbids letters - explicit request only."""
    return ax.text(dx, dy, letter, transform=ax.transAxes, fontsize=fontsize,
                   fontweight=weight, va="bottom", ha="left")


def p_annotation(ax, x, y, text, fontsize=20, **kw):
    """Annotation with an italic p, e.g. text=' < 1e-10' -> 'p < 1e-10'."""
    return ax.text(x, y, "$p$" + text, fontsize=fontsize, ha="center", va="bottom", **kw)
