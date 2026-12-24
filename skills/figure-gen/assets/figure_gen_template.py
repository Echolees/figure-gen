"""Shared helpers for figure-gen figure scripts.

Every figure script should start from these helpers so that sizing, axes
furniture, line widths and the export/verify step are identical across batches:

    import os, sys
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
    import figure_gen_template as ft
    import figure_gen_palette as fp

    fig = ft.new_figure(85, 72)                       # final printed size, mm
    ax = ft.panel(fig, 85, 72, left=14, bottom=14, width=56, height=42)
    ...
    ft.finish(ax, frame="L")                          # "L" | "box" | "none"
    ft.save(fig, "out/my_figure")                     # writes SVG + PNG and runs the checker

All lengths in this module are millimetres (canvas) or points (text/strokes).
"""

import math
import os
import re
import subprocess
import shutil
import tempfile
from pathlib import Path
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.transforms import Bbox

import figure_gen_palette as fp
from svg_text import normalize_svg_text
from svg_flatten import flatten_svg

HERE = os.path.dirname(os.path.abspath(__file__))
STYLE = os.path.join(HERE, "figure_gen_style.mplstyle")
CHECKER = os.path.normpath(os.path.join(HERE, "..", "scripts", "svg_style.py"))

plt.style.use(STYLE)          # importing the module already applies the house style

# convenience re-exports: the low-level palette helpers stay usable from either
# module, so a figure script only has to import figure_gen_template
apply_axes_style = fp.apply_axes_style
bar_with_error = fp.bar_with_error
p_annotation = fp.p_annotation
panel_label = fp.panel_label


def mm(value):
    """Millimetres -> inches (for figsize)."""
    return value / 25.4


def new_figure(width_mm, height_mm):
    """Blank canvas at the final printed size."""
    return plt.figure(figsize=(mm(width_mm), mm(height_mm)))


def panel(fig, canvas_w_mm, canvas_h_mm, left, bottom, width, height):
    """Axes placed by millimetres from the bottom-left of the canvas."""
    return fig.add_axes([left / canvas_w_mm, bottom / canvas_h_mm,
                         width / canvas_w_mm, height / canvas_h_mm])


def dot_limits(values):
    """Shared linear range for comparable dot panels, with marker clearance."""
    values = list(values)
    if not values or not all(map(math.isfinite, values)):
        raise ValueError("Dot coordinates must be finite")
    lo, hi = min(values), max(values)
    span = hi - lo
    if span == 0:
        span = max(abs(hi) * 0.2, 1.0)
        return lo - span / 2, hi + span / 2
    left = lo - 0.09 * span
    if lo > 0 and lo <= 0.25 * span:
        left = min(0.0, left)
    return left, hi + 0.12 * (hi - left)


def _dot_row_height(ax, side, renderer, to_mm):
    """Give extra height only to the wrapped categories. Keep data and ticks aligned."""
    import numpy as np
    ticks = np.asarray(ax.get_yticks(), dtype=float)
    labels = ax.get_yticklabels()
    if len(ticks) < 2 or len(labels) != len(ticks):
        return side
    for label in labels:
        label.set_verticalalignment("center")
    order = np.argsort(ticks)
    ordered = ticks[order]
    lo, hi = sorted(ax.get_ylim())
    if not (lo < ordered[0] and ordered[-1] < hi) or np.any(np.diff(ordered) <= 0):
        raise ValueError("Dot rows require distinct tick positions inside the y limits")
    heights = np.array([labels[i].get_window_extent(renderer).height * to_mm for i in order])
    pitch = max(side / (len(ticks) + 0.4), math.sqrt(fp.DOTS["s_max"]) * fp.MM_PER_PT + 0.5)
    rows = np.maximum(pitch, heights + 0.3)
    if np.allclose(rows, pitch) and np.allclose(np.diff(ordered), np.diff(ordered)[0]):
        return max(side, (len(ticks) + 0.4) * pitch)
    edge = 0.2 * pitch
    height = float(rows.sum() + 2 * edge)
    centres = edge + np.cumsum(rows) - rows / 2
    original = np.r_[lo, ordered, hi]
    physical = np.r_[0, centres, height]
    # Interpolate the categorical scale for all artists, including annotations
    # and multi-point scatter collections. Keep out-of-range values off the panel.
    def transform(x, xp, yp):
        return (np.interp(x, xp, yp) + np.minimum(0, x - xp[0])
                + np.maximum(0, x - xp[-1]))

    ax.set_yscale("function", functions=(lambda x: transform(x, original, physical),
                                         lambda y: transform(y, physical, original)))
    ax.set_yticks(ticks, [t.get_text() for t in labels], va="center")
    return height


def fit_dot_column(fig, axes, footer_mm=13.0, pad_mm=2.0, gap_mm=3.0):
    """Lay out equal-width panels with a shared gutter and local row heights."""
    axes = list(axes)
    fig.canvas.draw()
    renderer = fig.canvas.get_renderer()
    to_mm = 25.4 / fig.dpi
    side = max(ax.get_window_extent().width for ax in axes) * to_mm
    heights = [_dot_row_height(ax, side, renderer, to_mm) for ax in axes]
    for ax, h in zip(axes, heights):
        ax.set_position([0, 0, mm(side) / fig.get_figwidth(), mm(h) / fig.get_figheight()])
    fig.canvas.draw()
    margins = []
    for ax in axes:
        body, full = ax.get_window_extent(), ax.get_tightbbox(renderer)
        margins.append([(body.x0 - full.x0) * to_mm, (body.y0 - full.y0) * to_mm,
                        (full.x1 - body.x1) * to_mm, (full.y1 - body.y1) * to_mm])
    left, below, right, above = map(max, zip(*margins))
    height = footer_mm + 2 * pad_mm + sum(heights) + len(axes) * (below + above + gap_mm) - gap_mm
    height = math.ceil(height * 10) / 10
    width = math.ceil(max(left + side + right + 2 * pad_mm, height / 2) * 10) / 10
    height = max(height, width / 2)
    x = (width - left - side - right) / 2 + left
    fig.set_size_inches(mm(width), mm(height))
    y = footer_mm + pad_mm + below
    for ax, h in reversed(list(zip(axes, heights))):
        ax.set_position([x / width, y / height, side / width, h / height])
        y += h + above + gap_mm + below
    return width, height, x + side


def finish(ax, frame="L", tick_len=None, fontsize=8, label_color="black"):
    """Apply the reference axis furniture: L-frame / box / no frame."""
    tick_len = 4.2 if frame == "box" else 2.8 if tick_len is None else tick_len
    fp.apply_axes_style(ax, frame=frame, label_color=label_color)
    for side in ("left", "bottom", "top", "right"):
        if ax.spines[side].get_visible():
            ax.spines[side].set_linewidth(fp.SVG["stroke_pt"])
            ax.spines[side].set_color(label_color)
    ax.tick_params(direction="out", length=tick_len, width=0.5, labelsize=fontsize,
                   pad=2.0, color=label_color, labelcolor=label_color)
    ax.set_axisbelow(True)
    return ax


def letter(ax, char, dx=0.0, dy=1.03):
    """Panel letter helper. The house style forbids letters - explicit request only."""
    return ax.text(dx, dy, char, transform=ax.transAxes, fontsize=8,
                   fontweight="bold", va="bottom", ha="left")


def dot_sizes(counts, c_min, c_max):
    """Map Count -> dot area using the figure-gen DOT range."""
    import numpy as np
    counts = np.asarray(counts, dtype=float)
    span = max(c_max - c_min, 1)
    return fp.DOTS["s_min"] + (counts - c_min) / span * (fp.DOTS["s_max"] - fp.DOTS["s_min"])


def bar_geometry(n_categories, n_series=1):
    """Fixed bar geometry for a bar panel (see fp.BAR).

    Returns (panel_width_mm, bar_width, offset, xlim): place the axes with
    `panel_width_mm`, apply `xlim`, and draw each bar with `bar_width` at the
    category centre offset by half a bar pitch:

        step = 2 * offset                       # 0 for a single series
        position(i) = category + (i - (n_series - 1) / 2.0) * step

    (two series: `x -/+ offset`).  One data unit is one category slot, so the bar
    width in mm never changes.  The returned panel width covers the **outermost
    bar of every group**.

    **`offset` is HALF the bar pitch.**  It is complete on its own only for two
    series; for three or more use `bar_positions()` instead of doing the
    arithmetic by hand - with three series `offset` is 2.6 mm while the pitch is
    5.2 mm, so drawing at `x + i * offset` would overlap 4.5 mm bars.
    """
    slot = fp.bar_slot_mm(n_series)
    width = fp.BAR["width_mm"] / slot
    step = (fp.BAR["width_mm"] + fp.BAR["inner_gap_mm"]) / slot
    offset = step / 2.0 if n_series > 1 else 0.0
    pad = fp.BAR["pad_mm"] / slot
    half = (n_series - 1) / 2.0 * step + width / 2.0   # outermost bar edge
    x_lo = -half - pad                     # 1.5 mm from the y axis to the first bar
    x_hi = (n_categories - 1) + half + pad  # 1.5 mm from the last bar to the axis end
    return (x_hi - x_lo) * slot, width, offset, (x_lo, x_hi)


def hbar_geometry(n_rows):
    """Fixed geometry for a ranked horizontal bar panel:
    (panel_height_mm, thickness, ylim) - 1 mm pad at both ends (see bar_geometry)."""
    pitch = fp.BAR["h_thickness_mm"] + fp.BAR["h_gap_mm"]
    thickness = fp.BAR["h_thickness_mm"] / pitch
    pad = fp.BAR["pad_mm"] / pitch
    y_lo = -thickness / 2.0 - pad
    y_hi = (n_rows - 1) + thickness / 2.0 + pad
    return (y_hi - y_lo) * pitch, thickness, (y_lo, y_hi)


def box_geometry(n_categories, n_series=2):
    """Fixed box geometry (see fp.BOX): (panel_width_mm, box_width, offset, xlim).

    The boxes are exactly as wide as the bars of a bar chart and use the same
    spacers, so a box-plot panel is sized from the number of categories:

        panel_w, bw, off, xlim = ft.box_geometry(n_categories)
        ax = ft.panel(fig, W, H, left=..., bottom=..., width=panel_w, height=...)
        ax.boxplot(vals, positions=[i - off, i + off], widths=bw)
        ax.set_xlim(*xlim)

    Never scale a box to make a figure fit - compress the canvas instead. One
    category with two boxes is 12.7 mm wide.
    """
    slot = fp.box_slot_mm(n_series)
    width = fp.BOX["width_mm"] / slot
    offset = (fp.BOX["width_mm"] + fp.BOX["inner_gap_mm"]) / 2.0 / slot \
        if n_series > 1 else 0.0
    pad = fp.BOX["pad_mm"] / slot
    half = offset + width / 2.0
    x_lo = -half - pad
    x_hi = (n_categories - 1) + half + pad
    return (x_hi - x_lo) * slot, width, offset, (x_lo, x_hi)


def fmt_num(value, fmt="{:+.2f}"):
    """Format a value label with the typographic minus used by the axis ticks.

    Accepts both styles: ``"{:+.1f}"`` (str.format) and ``"%+.1f"`` (%).  A
    A %-style template routed through ``str.format`` silently prints itself, so
    every number label goes through this helper.
    """
    text = (fmt % value) if "%" in fmt else fmt.format(value)
    return text.replace("-", "\u2212")

def wrap_label(text, width=34, max_lines=3):
    """Wrap a category label on word boundaries so nothing is cut off.

    Row/category titles are never truncated to an ellipsis while lines are
    still available; when ``max_lines`` is reached the tail is shortened to the
    same width so that no line can outgrow the label gutter.
    """
    text = str(text)
    if "\n" in text:                       # already wrapped - do not re-wrap
        return text
    words = text.split()
    if not words:
        return text
    lines, cur = [], ""
    for word in words:
        candidate = (cur + " " + word).strip()
        if len(candidate) <= width or not cur:
            cur = candidate
        else:
            lines.append(cur)
            cur = word
    if cur:
        lines.append(cur)
    if len(lines) > max_lines:
        head = lines[:max_lines - 1]
        tail = " ".join(lines[max_lines - 1:])
        head.append(shorten_label(tail, width))
        lines = head
    return "\n".join(lines)


def shorten_label(text, limit=30):
    """Trim a label to <=limit characters at a word boundary (adds an ellipsis)."""
    text = str(text)
    if len(text) <= limit:
        return text
    cut = text[:limit]
    for sep in (" ", ",", ";", "/", "(", "-"):
        if sep in cut:
            cut = cut.rsplit(sep, 1)[0]
    return cut.rstrip(" ,;/-(") + "\u2026"


def label_mm(label, fontsize=8):
    """Width of the widest line of a (possibly multi-line) label, in mm."""
    return max(_text_mm(line, fontsize) for line in str(label).split("\n"))


def col_label_extent_mm(col_labels, rotation=90, fontsize=8):
    """How far rotated column labels reach below the matrix (mm).

    A heat-map colour bar is placed below that, so this value drives the bottom
    margin of a heat-map figure.
    """
    if not col_labels:
        return 4.0
    longest = max(_text_mm(l, fontsize) for l in col_labels)
    if rotation >= 89:
        return longest
    if rotation >= 40:
        return 0.75 * longest
    return 3.5


def _text_mm(text, fontsize):
    """Rough Arial advance width in mm (good enough for legend spacing)."""
    return 0.60 * fontsize * 0.3528 * len(str(text))


def legend_strip(fig, canvas_w, canvas_h, right_mm, bottom_mm, direction_items,
                 size_counts=None, size_values=None, fontsize=8,
                 height_mm=13.0, marker_s=16.0):
    """Compact two-line legend, right-aligned to `right_mm`.

    Row 1: colour legend ("up" / "down").  Row 2: size legend ("Count" + reference
    dots).  Both rows are right-aligned so the block hugs the plot edge instead of
    floating in the middle of the bottom margin.
    """
    ax = panel(fig, canvas_w, canvas_h, left=0, bottom=bottom_mm,
               width=canvas_w, height=height_mm)
    ax.set_gid(f"figure_gen_key_{len(fig.axes)}")
    ax.set_xlim(0, canvas_w)
    ax.set_ylim(0, height_mm)
    ax.axis("off")
    y_top, y_bot = height_mm * 0.72, height_mm * 0.26

    x = right_mm
    for label, pastel in reversed(list(direction_items)):
        ax.text(x, y_top, label, fontsize=fontsize, va="center", ha="right")
        x -= _text_mm(label, fontsize) + 1.0
        ax.scatter([x], [y_top], s=marker_s, facecolor=pastel["fill"],
                   edgecolor=pastel["edge"], linewidths=0.5)
        x -= marker_s ** 0.5 * 0.35 + 1.6

    if size_counts:
        x = right_mm
        for count, size in reversed(list(zip(size_counts, size_values))):
            label = str(count)
            ax.text(x, y_bot, label, fontsize=fontsize, va="center", ha="right")
            x -= _text_mm(label, fontsize) + 1.0
            ax.scatter([x], [y_bot], s=size, facecolor=fp.PASTELS["blue"]["fill"],
                       edgecolor=fp.PASTELS["blue"]["edge"], linewidths=0.5)
            x -= size ** 0.5 * 0.35 + 1.8
        ax.text(x - 0.5, y_bot, "Count", fontsize=fontsize, va="center", ha="right")
    return ax


def legend_rows(fig, canvas_w, canvas_h, right_mm, bottom_mm, rows, fontsize=8,
                row_mm=3.6, pad_mm=0.8, marker_s=16.0):
    """Multi-row legend for narrow canvases: each row of (label, pastel) pairs is
    right-aligned to `right_mm`, so a 4-class legend fits a 35 mm-wide figure."""
    rows = [r for r in rows if r]
    height_mm = pad_mm + len(rows) * row_mm
    ax = panel(fig, canvas_w, canvas_h, left=0, bottom=bottom_mm,
               width=canvas_w, height=height_mm)
    ax.set_gid(f"figure_gen_key_{len(fig.axes)}")
    ax.set_xlim(0, canvas_w)
    ax.set_ylim(0, height_mm)
    ax.axis("off")
    for i, row in enumerate(rows):
        y = height_mm * (1 - (i + 0.5) / len(rows))
        x = right_mm
        for label, pastel in reversed(list(row)):
            ax.text(x, y, label, fontsize=fontsize, va="center", ha="right")
            x -= _text_mm(label, fontsize) + 1.0
            ax.scatter([x], [y], s=marker_s, facecolor=pastel["fill"],
                       edgecolor=pastel["edge"], linewidths=0.5)
            x -= marker_s ** 0.5 * 0.35 + 1.6
    return ax


# --------------------------------------------------------------------------
# Self-explaining figures: a figure delivered on its own carries
# the key / caption a reader needs.  A series of figures keeps ONE identical
# caption block - never a different caption per file or per panel.
# --------------------------------------------------------------------------
CAPTION = {"band_mm": 4.6, "line_mm": 3.2, "left_mm": 2.0, "bottom_mm": 1.4,
           "color": "#555555"}


def caption_band_mm(text=None):
    """Bottom band a caption needs (0.0 when there is none).

    Add it to the bottom margin of the canvas before anything is drawn, so the
    caption never collides with the axis title, tick labels or colour bar.
    """
    if not text:
        return 0.0
    return CAPTION["band_mm"] + CAPTION["line_mm"] * str(text).count("\n")


def caption(fig, canvas_w, canvas_h, text, left_mm=None, bottom_mm=None,
            fontsize=8, color=None):
    """One line (or one small block) of explanatory text at the canvas foot.

    Use it for figures whose encoding is not obvious from the axes alone; the
    colour semantics themselves belong in a colour key (``legend_rows`` /
    ``legend_strip``), which every figure with semantic colours must carry.
    """
    left_mm = CAPTION["left_mm"] if left_mm is None else left_mm
    bottom_mm = CAPTION["bottom_mm"] if bottom_mm is None else bottom_mm
    color = CAPTION["color"] if color is None else color
    artist = fig.text(left_mm / canvas_w, bottom_mm / canvas_h, text,
                      fontsize=fontsize, ha="left", va="bottom", color=color,
                      linespacing=1.3)
    # Matplotlib does not clip fig.text: an over-long caption silently runs off
    # the canvas and the exported file looks fine until someone opens it.
    # Measure the rendered width and fail loudly instead.
    try:
        fig.canvas.draw()
        width_mm = artist.get_window_extent(fig.canvas.get_renderer()).width \
            / fig.dpi * 25.4
    except Exception:                       # headless canvas without a renderer
        return artist
    room_mm = canvas_w - left_mm - 0.5
    if width_mm > room_mm:
        raise ValueError(
            "caption line is %.1f mm wide but only %.1f mm fit - wrap it with "
            "\\n or shorten it: %r" % (width_mm, room_mm, str(text)[:60]))
    return artist


def star_ink(fontsize=8, glyph="*"):
    """(ink bottom, ink height) of a glyph above the baseline, in mm.

    Arial's asterisk ink starts **1.20 mm above the baseline** and is 0.86 mm
    tall at 8 pt. Matplotlib's "bottom" anchor sits on the descent line instead,
    so a line-box anchored star floats visibly above its rule.
    """
    from matplotlib.textpath import TextPath
    ext = TextPath((0.0, 0.0), str(glyph)[:1], size=fontsize).get_extents()
    return ext.y0 * fp.MM_PER_PT, (ext.y1 - ext.y0) * fp.MM_PER_PT


def star_headroom_mm(fontsize=8, gap_mm=None, glyph="*"):
    """How far the label block reaches above its rule, in mm."""
    gap = fp.SIG["star_gap_mm"] if gap_mm is None else gap_mm
    return gap + star_ink(fontsize, glyph)[1]


def sig_star(ax, x, y, label, fontsize=8, gap_mm=None, **kw):
    """Significance label ('ns', '*', '**', '***') above a bar / error bar.

    The label is anchored on the glyph **ink** (`star_ink`), so `gap_mm` is the
    distance a reader actually sees between the anchor point and the star; it
    defaults to `SIG["star_gap_mm"]` = 0.6 mm.  The mapping (e.g. * p<0.05,
    ** p<0.01, *** p<0.001) belongs in the figure caption.
    """
    gap = fp.SIG["star_gap_mm"] if gap_mm is None else gap_mm
    ink_bottom, _ = star_ink(fontsize, str(label).strip()[:1] or "*")
    return ax.annotate(label, xy=(x, y),
                       xytext=(0.0, (gap - ink_bottom) / fp.MM_PER_PT),
                       textcoords="offset points", ha="center", va="baseline",
                       fontsize=fontsize, **kw)


def bar_positions(centre, n_series, offset):
    """Bar centres inside one category - use this instead of the arithmetic.

    `offset` is the third value returned by `bar_geometry()` / `box_geometry()`,
    i.e. **half** the pitch between neighbouring bars of a group:

        panel_w, bar_w, offset, xlim = ft.bar_geometry(3, 3)
        for series, x in enumerate(ft.bar_positions(group, 3, offset)):
            ax.bar(x, value[series], width=bar_w, ...)

    Two series give ``centre -/+ offset`` (the same convention as the box-plot
    examples); three or more step by ``2 * offset``.
    """
    step = 2.0 * offset
    return [centre + (i - (n_series - 1) / 2.0) * step
            for i in range(n_series)]


def jitter_offsets(size, bar_width, rng, spread=0.35):
    """Jittered x offsets for raw points on a bar, in DATA units, **uniform**.

    `bar_width` is the second value `bar_geometry()` returns; offsets are drawn
    uniformly from +/-`spread` (default 0.35) bar widths, so the point **centres**
    stay inside their bar and the points spread over that whole band instead of
    piling up in the middle.

    Scale the jitter with the **bar**, never with the category slot, and draw it
    **uniform**, not normal.

        offs = ft.jitter_offsets(vals.size, bar_w, rng)
        ax.scatter(xpos + offs, vals, s=16, ...)
    """
    import numpy as np
    return rng.uniform(-spread * bar_width, spread * bar_width, size)


def significance(p):
    """Map a finite, already adjusted p-value to its printed label."""
    if not math.isfinite(p) or not 0 <= p <= 1:
        raise ValueError("Expected a finite p-value in [0, 1]")
    for threshold, label in [(0.001, "***"), (0.01, "**"), (0.05, "*")]:
        if p < threshold:
            return label
    return "ns"


def place_rules(comparisons, positions, tops, panel_height_mm, ylim_top=None,
                marker_mm=0.0, tick_step=None, fontsize=8, rule_gap_mm=None,
                top_pad_mm=2.5):
    """Fit nonnegative bars on a zero baseline, including labels and marker radii.

    Omit ylim_top for automatic fitting. An explicit upper limit is a minimum
    for compatibility with pre-set scales. For a series, solve each panel,
    take the maximum and call again with that common minimum on every panel.
    """
    if not len(tops) and not len(comparisons) and ylim_top is not None:
        return ylim_top, []
    if not len(tops) or len(tops) != len(positions) or not all(map(math.isfinite, tops)):
        raise ValueError("Supply one finite bar top per position")
    if tick_step is not None and (tick_step <= 0 or not math.isfinite(tick_step)):
        raise ValueError("tick_step must be finite and positive")
    if ylim_top is not None and (ylim_top <= 0 or not math.isfinite(ylim_top)):
        raise ValueError("ylim_top must be finite and positive")
    if not all(map(math.isfinite, (marker_mm, top_pad_mm, panel_height_mm))):
        raise ValueError("Expected finite marker radius, top margin and panel height")
    if min(marker_mm, top_pad_mm) < 0 or panel_height_mm <= marker_mm + top_pad_mm:
        raise ValueError("Insufficient panel height for markers and top padding")
    spans = [(a, b) for a, b, _ in comparisons]
    heights = [star_headroom_mm(fontsize, glyph=label) for _, _, label in comparisons]
    gap = fp.SIG["rule_gap_mm"] if rule_gap_mm is None else rule_gap_mm
    pitch = [height + fp.SIG["star_pad_mm"] for height in heights]
    floors = [group_clearance(positions, tops, *span) for span in spans]
    # A rule's lower bound is its data floor plus physical clearance. Walk
    # back through the overlap graph to reserve all labels stacked above it.
    order, parents = _rule_order(spans)
    reserve = heights.copy()
    for i in reversed(order):
        for prev in parents[i]:
            reserve[prev] = max(reserve[prev], pitch[prev] + reserve[i])

    usable = panel_height_mm - top_pad_mm - marker_mm
    upper = max(0, max(tops)) * panel_height_mm / usable
    for floor, above in zip(floors, reserve):
        room = usable - gap - above
        if room <= 0:
            raise ValueError("Comparison labels exceed the panel height. Increase the plotting height "
                             "or split the comparisons across panels.")
        upper = max(upper, floor * panel_height_mm / room)
    if ylim_top is not None:
        upper = max(upper, ylim_top)
    if upper == 0:
        upper = tick_step or 1.0
    if tick_step is not None:
        if ylim_top is None or upper > ylim_top:
            upper = tick_step * max(1, math.ceil(upper / tick_step - 1e-12))
    unit = panel_height_mm / upper
    ys = [floor + (marker_mm + gap) / unit for floor in floors]
    _lift_rules(ys, order, parents, pitch, unit)
    return upper, ys


def _rule_order(spans, overlap_pad=0.06):
    bounds = [sorted(span) for span in spans]
    order = sorted(range(len(spans)), key=lambda i: (bounds[i][1] - bounds[i][0], bounds[i][0]))
    parents = [[] for _ in spans]
    for j, i in enumerate(order):
        lo, hi = bounds[i]
        parents[i] = [k for k in order[:j] if lo < bounds[k][1] + overlap_pad
                      and bounds[k][0] < hi + overlap_pad]
    return order, parents


def _lift_rules(ys, order, parents, pitch, unit):
    for i in order:
        for prev in parents[i]:
            ys[i] = max(ys[i], ys[prev] + pitch[prev] / unit)


def group_clearance(positions, tops, x1, x2, pad_mm=0.0, mm_per_unit=None):
    """Data height a comparison rule has to clear.

    `positions`/`tops` are the x positions and the **drawn** top of every bar -
    mean + SD, the whisker cap, or the topmost jittered marker, because with a
    small n the highest point is often above mean + SD - and `x1`/`x2` are the
    rule ends.  The rule must clear every bar it passes over, not only the two it
    connects; `pad_mm` (with `mm_per_unit`) adds a little air on top.
    """
    lo, hi = min(x1, x2), max(x1, x2)
    inside = [t for p, t in zip(positions, tops) if lo - 0.1 <= p <= hi + 0.1]
    floor = max(inside) if inside else max(tops)
    return floor + (pad_mm / mm_per_unit if mm_per_unit else 0.0)


def stack_rules(spans, floors, mm_per_unit, gap_mm=None, rule_gap_mm=None,
                pitch_mm=None, fontsize=8, overlap_pad=0.06):
    """Place comparison rules in levels above their data.

    `spans` = [(x1, x2), ...] in data units, `floors` = the height each rule has
    to clear (`group_clearance`), `mm_per_unit` = panel height / ylim top.  Two
    independent distances are in play: `rule_gap_mm` (`SIG["rule_gap_mm"]`, 1.6 mm)
    between the drawn data top and the rule, and the star's own `gap_mm`
    (`SIG["star_gap_mm"]`, 0.6 mm) between the rule and its label ink.  Rules whose
    x ranges overlap are lifted one star block at a time, so a stacked rule never
    touches the label below it (the star ends up centred between its own rule and
    the next one up).  Returns `(ys, top_mm)`: the rule heights in the input order
    plus how far the annotation block reaches above the highest floor - grow the
    axis with

        ys, top_mm = ft.stack_rules(spans, floors, mm_per_unit)
        ax.set_ylim(0, max(floors) + top_mm / mm_per_unit)

    then draw each rule with `ft.sig_compare(ax, x1, x2, ys[i], label)`.
    """
    gap = fp.SIG["star_gap_mm"] if gap_mm is None else gap_mm
    rule_gap = fp.SIG["rule_gap_mm"] if rule_gap_mm is None else rule_gap_mm
    pitch = (star_headroom_mm(fontsize, gap) + fp.SIG["star_pad_mm"]
             if pitch_mm is None else pitch_mm)
    order, parents = _rule_order(spans, overlap_pad)
    ys = [floor + rule_gap / mm_per_unit for floor in floors]
    _lift_rules(ys, order, parents, [pitch] * len(spans), mm_per_unit)
    top_mm = (max(ys) - max(floors)) * mm_per_unit + star_headroom_mm(fontsize, gap) \
        if ys else 0.0
    return ys, top_mm


def sig_line(ax, x, y, label, width=None, gap_mm=None, fontsize=8, lw=None, **kw):
    """Significance marker used by the house style: a plain horizontal rule with the
    label centred right above it (no end stubs).

    `width` is the rule length in data units (use the fixed bar width so the rule
    matches the bar); `gap_mm` is the fixed star-to-rule distance.
    """
    lw = fp.SIG["line_lw"] if lw is None else lw
    half = (0.6 if width is None else width) / 2.0
    ax.plot([x - half, x + half], [y, y], color="black", lw=lw,
            solid_capstyle="butt", clip_on=False, zorder=5)
    return sig_star(ax, x, y, label, fontsize=fontsize, gap_mm=gap_mm, **kw)


def sig_compare(ax, x1, x2, y, label, gap_mm=None, fontsize=8, lw=None, **kw):
    """Comparison marker between two bars: a plain horizontal rule (no stubs) with
    the label centred above it."""
    lw = fp.SIG["line_lw"] if lw is None else lw
    ax.plot([x1, x2], [y, y], color="black", lw=lw, solid_capstyle="butt",
            clip_on=False, zorder=5)
    return sig_star(ax, (x1 + x2) / 2.0, y, label, fontsize=fontsize,
                    gap_mm=gap_mm, **kw)


def tidy_font_family(svg_path):
    """Collapse the font fallback chain in an exported SVG to a single family.

    matplotlib writes the whole rcParams stack into every <text> element
    (``font: 8px 'Arial', 'Helvetica', 'Liberation Sans', 'DejaVu Sans',
    sans-serif``).  Illustrator resolves each name in turn and pops an
    "unknown problem" dialog for the ones it cannot find, so the delivered SVG
    declares Arial only - the fallback chain stays in the mplstyle, where it is
    used for rendering (Liberation Sans is metric-compatible with Arial).
    """
    text = Path(svg_path).read_text(encoding="utf-8")
    fixed = re.sub(r"""(['"])Arial\1(\s*,\s*(['"])(?:Helvetica|Liberation Sans|DejaVu Sans|sans-serif)\3)+""",
                   "Arial", text)
    fixed = re.sub(r"Arial\s*,\s*(?:Helvetica|Liberation Sans|DejaVu Sans)(?:\s*,\s*sans-serif)?",
                   "Arial", fixed)
    fixed = re.sub(r"Arial\s*,\s*sans-serif", "Arial", fixed)
    if fixed != text:
        with open(svg_path, "w", encoding="utf-8") as handle:
            handle.write(fixed)
        return True
    return False

def _publish_pair(staged, targets):
    """Commit after validation. A locked second file must not leave a mixed pair."""
    lock = targets[0].with_suffix(".figure-gen.lock")
    flags = os.O_CREAT | os.O_EXCL | os.O_WRONLY | getattr(os, "O_TEMPORARY", 0)
    fd = os.open(lock, flags)
    try:
        # The first file alone needs rollback: the second replace either succeeds
        # atomically or leaves the previous file at its original name.
        original = targets[0]
        backup = staged[0].parent / "previous.backup"
        try:
            if original.exists():
                shutil.copy2(original, backup)
            os.replace(staged[0], original)
        except BaseException:
            backup.unlink(missing_ok=True)
            raise
        try:
            os.replace(staged[1], targets[1])
        except BaseException:
            if backup.exists():
                os.replace(backup, original)
            else:
                original.unlink()
            raise
        backup.unlink(missing_ok=True)
    finally:
        os.close(fd)
        if not hasattr(os, "O_TEMPORARY"):
            lock.unlink(missing_ok=True)


def save(fig, stem, dpi=600, check=True, allow_opacity=False, quiet=False, stroke=None,
         fit_bar_height=False):
    """Stage SVG and PNG beside the destination. Publish only a verified pair.

    fit_bar_height fits the rendered vertical extent with 2 mm at each end.
    Use stroke="0.25,0.5" for mixed-width scatter panels. An explicit check=False
    skips optional style/layout checks. Editable text and a single mask-free
    group are always required.
    """
    paths = (str(stem) + ".svg", str(stem) + ".png")
    targets = [Path(p).absolute() for p in paths]
    folder = targets[0].parent
    folder.mkdir(parents=True, exist_ok=True)
    temp = Path(tempfile.mkdtemp(prefix=".figure-gen-", dir=folder))
    staged = [temp / p.name for p in targets]
    try:
        options = {}
        if fit_bar_height:
            fig.canvas.draw()
            extent = fig.get_tightbbox(fig.canvas.get_renderer())
            options["bbox_inches"] = Bbox.from_extents(
                0, extent.y0 - mm(2), fig.get_figwidth(), extent.y1 + mm(2))
        fig.savefig(staged[0], **options)
        tidy_font_family(staged[0])
        normalize_svg_text(staged[0])
        flatten_svg(staged[0])
        if check:
            from svg_layout import inspect_layout, inspect_legends
            issues = inspect_layout(staged[0]) + inspect_legends(fig)
            if issues:
                raise ValueError(f"{stem}: " + " | ".join(issues[:6]))
            cmd = [sys.executable, CHECKER, "check", str(staged[0])]
            if allow_opacity:
                cmd.append("--allow-opacity")
            if stroke is not None:
                cmd += ["--stroke", str(stroke)]
            result = subprocess.run(cmd, capture_output=True, text=True)
            if result.returncode:
                raise SystemExit(f"figure-gen check failed for {stem}\n{result.stdout}{result.stderr}")
            if not quiet:
                print("\n".join(line for line in result.stdout.splitlines()
                                if line.startswith(("canvas", "strokes", "fonts", "result"))))
        fig.savefig(staged[1], dpi=dpi, **options)
        _publish_pair(staged, targets)
    finally:
        plt.close(fig)
        # Preserve the recovery copy if even a rollback failed.
        if not (temp / "previous.backup").exists():
            shutil.rmtree(temp, ignore_errors=True)
    if not quiet:
        print("wrote", *paths)
    return paths
