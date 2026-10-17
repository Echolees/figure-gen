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
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

import figure_gen_palette as fp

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
    bar of every group** - before 2026-10-13 it counted a single bar, so grouped
    panels came out ~16 mm too narrow and the outer bars were drawn off the axes.

    **`offset` is HALF the bar pitch.**  It is complete on its own only for two
    series; for three or more use `bar_positions()` instead of doing the
    arithmetic by hand - with three series `offset` is 2.6 mm while the pitch is
    5.2 mm, so drawing at `x + i * offset` overlaps 4.5 mm bars by 1.9 mm
    (ex19 shipped that bug for a few hours on 2026-10-13).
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

    Never scale a box to make a figure fit - compress the canvas instead
    (2026-10-13).  One category with two boxes is 12.7 mm wide.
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
    %-style template routed through ``str.format`` silently prints itself -
    six delivered figures showed a literal ``%+.1f`` because of exactly that
    mismatch, so every number label goes through this helper.
    """
    text = (fmt % value) if "%" in fmt else fmt.format(value)
    return text.replace("-", "\u2212")

def wrap_label(text, width=34, max_lines=3):
    """Wrap a category label on word boundaries so nothing is cut off.

    Row/category titles are never truncated to an ellipsis while lines are
    still available; when ``max_lines`` is reached the tail is shortened to the
    same width so that no line can outgrow the label gutter (2026-10-13).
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
    margin of a heat-map figure (2026-10-13).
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
# self-explaining figures (2026-10-13): a figure delivered on its own carries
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
    # matplotlib does not clip fig.text: an over-long caption silently runs off
    # the canvas and the exported file looks fine until someone opens it.  Measure
    # the rendered width and fail loudly instead (2026-10-13).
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
    tall at 8 pt.  matplotlib's "bottom" anchor sits on the descent line instead
    (~0.6 mm lower), so a line-box anchored star floats ~1.9 mm above its rule
    and then touches the rule stacked above it (measured 2026-10-13).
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
    defaults to `SIG["star_gap_mm"]` = 0.25 mm.  The mapping (e.g. * p<0.05,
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
    piling up in the middle.  Two traps, both hit on 2026-10-13:

    * scale the jitter with the **bar**, never with the category slot (a
      three-series group has a 16.4 mm slot around a 4.5 mm bar - slot-scaled
      jitter puts ~13 % of the markers outside the bars);
    * draw it **uniform**, not normal: with three replicates a small-sigma normal
      leaves two thirds of the points in the middle tenth of the bar ("all points
      huddled in the centre").

        offs = ft.jitter_offsets(vals.size, bar_w, rng)
        ax.scatter(xpos + offs, vals, s=16, ...)
    """
    import numpy as np
    return rng.uniform(-spread * bar_width, spread * bar_width, size)


def place_rules(comparisons, positions, tops, panel_height_mm, ylim_top,
                marker_mm=0.0, tick_step=None, fontsize=8, rule_gap_mm=None):
    """The one recipe for comparison rules: clearance, stacking, axis growth.

    `comparisons` = [(x1, x2, label), ...], `positions`/`tops` = the x centre and
    the data top (mean + SD, whisker or point maximum) of every drawn bar,
    `marker_mm` = the marker radius, so a rule also clears the drawn marker edge.
    `ylim_top` is the axis top you would use without annotations; the helper grows
    it (in `tick_step` units, default 0.5) until the stacked rules fit.

        ylim_top, ys = ft.place_rules(cmp, x, tops, fp.BAR["panel_height_mm"], 80.0,
                                      marker_mm=0.8, tick_step=20.0)
        ax.set_ylim(0, ylim_top)
        for (a, b, s), y in zip(cmp, ys):
            ft.sig_compare(ax, a, b, y, s)

    `ys` comes back in the input order.  Every distance comes from the palette
    (`SIG["rule_gap_mm"]`, `SIG["star_gap_mm"]`, `SIG["star_pad_mm"]`), so a bar
    figure with rules looks the same whatever script drew it (2026-10-13).
    """
    if not comparisons:
        return ylim_top, []
    ys = []
    for _ in range(6):
        unit = panel_height_mm / ylim_top
        drawn = [t + marker_mm / unit for t in tops]
        spans = [(c[0], c[1]) for c in comparisons]
        floors = [group_clearance(positions, drawn, x1, x2) for x1, x2 in spans]
        ys, head_mm = stack_rules(spans, floors, unit, fontsize=fontsize,
                                  rule_gap_mm=rule_gap_mm)
        needed = max(floors) + head_mm / unit
        if needed <= ylim_top:
            break
        step = 0.5 if tick_step is None else tick_step
        ylim_top = step * math.ceil(needed / step)
    return ylim_top, ys


def group_clearance(positions, tops, x1, x2, pad_mm=0.0, mm_per_unit=None):
    """Data height a comparison rule has to clear (2026-10-13).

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
    """Place comparison rules in levels above their data (2026-10-13).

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
    order = sorted(range(len(spans)),
                   key=lambda i: (abs(spans[i][1] - spans[i][0]),
                                  min(spans[i])))
    ys = [0.0] * len(spans)
    placed = []
    for i in order:
        lo, hi = sorted(spans[i])
        y = floors[i] + rule_gap / mm_per_unit
        for plo, phi, py in placed:
            if lo < phi + overlap_pad and plo < hi + overlap_pad:
                y = max(y, py + pitch / mm_per_unit)
        placed.append((lo, hi, y))
        ys[i] = y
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
    text = open(svg_path, encoding="utf-8").read()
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

def save(fig, stem, dpi=600, check=True, allow_opacity=False, quiet=False, stroke=None):
    """Write <stem>.svg (master) + <stem>.png (preview) and verify the SVG.

    The checker enforces the house strokes, 8/10 pt Arial text, an unambiguous
    canvas and no embedded raster.

    allow_opacity=True  dense scatter panels (documented transparency exception)
    stroke="0.25,0.5"   allowed stroke set; needed for figures whose scatter
                        markers carry 0.25 pt edges (2026-10-13).  Pass
                        check=False for such figures and validate them with
                        scripts/check_figures.py instead.
    """
    folder = os.path.dirname(os.path.abspath(stem))
    os.makedirs(folder, exist_ok=True)
    svg_path, png_path = stem + ".svg", stem + ".png"
    backups = []
    for path in (svg_path, png_path):
        # a file that is open in a viewer cannot be overwritten on Windows
        # (OSError: [Errno 22]) - move it aside first, restore nothing on failure
        if os.path.exists(path):
            try:
                os.replace(path, path + ".bak")
                backups.append(path + ".bak")
            except OSError:
                pass
    fig.savefig(svg_path)
    tidy_font_family(svg_path)
    fig.savefig(png_path, dpi=dpi)
    plt.close(fig)
    for bak in backups:
        try:
            os.remove(bak)
        except OSError:
            pass
    if not quiet:
        print("wrote", svg_path)
        print("wrote", png_path)
    if check:
        cmd = [sys.executable, CHECKER, "check", svg_path]
        if allow_opacity:
            cmd.append("--allow-opacity")
        if stroke is not None:
            cmd += ["--stroke", str(stroke)]
        result = subprocess.run(cmd, capture_output=True, text=True)
        summary = [ln for ln in result.stdout.splitlines()
                   if ln.startswith(("canvas", "strokes", "fonts", "result"))]
        if not quiet:
            print("\n".join(summary))
        if result.returncode != 0:
            raise SystemExit("figure-gen check failed for %s" % svg_path)
    return svg_path, png_path
