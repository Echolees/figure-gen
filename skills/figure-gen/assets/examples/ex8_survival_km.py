"""ex8 - Kaplan-Meier survival with a three-line risk table (65 x 65 mm).

Rules exercised: L-frame, 0.5 pt step curves, censoring ticks, legend placed inside
the empty top-right corner, log-rank p under the legend, and a risk table drawn as
a three-line table whose columns line up exactly with the x-axis ticks.
"""

import os
import sys

import numpy as np
from scipy import stats
from matplotlib.lines import Line2D

sys.path.insert(0, os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")))
import figure_gen_template as ft          # noqa: E402
import figure_gen_palette as fp           # noqa: E402

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "out")
LW = fp.SVG["stroke_pt"]
FS = 8
rng = np.random.default_rng(21)
TIMES = [0, 30, 60, 90]


def simulate(n, event_scale, censor_scale):
    event = rng.exponential(event_scale, n)
    censor = rng.exponential(censor_scale, n)
    observed = np.minimum(event, censor)
    is_event = event <= censor
    return observed, is_event


def km(observed, is_event):
    """Evaluate the product limit once per time with all tied subjects at risk."""
    observed = np.asarray(observed, dtype=float)
    is_event = np.asarray(is_event)
    if (observed.ndim != 1 or not observed.size or observed.shape != is_event.shape
            or not np.all(np.isfinite(observed)) or np.any(observed < 0)
            or not np.all(np.isin(is_event, [0, 1]))):
        raise ValueError("Expected matching nonnegative times and binary event flags")
    order = np.argsort(observed, kind="stable")
    t, ev = observed[order], is_event[order].astype(bool)
    times, first, counts = np.unique(t, return_index=True, return_counts=True)
    deaths = np.add.reduceat(ev.astype(int), first)
    surv = np.cumprod(1.0 - deaths / (len(t) - first))
    return np.r_[0.0, times], np.r_[1.0, surv], t, ev, np.repeat(surv, counts)


fig = ft.new_figure(65, 65)
ax = ft.panel(fig, 65, 65, left=13, bottom=30, width=44, height=28)

risk = {}
samples = []
for name, pastel, ev_scale, cs in (("Ctrl", fp.PASTELS["blue"], 26.0, 40.0),
                                   ("Mut", fp.PASTELS["yellow"], 42.0, 40.0)):
    observed, is_event = simulate(22, ev_scale, cs)
    t, s, tt, ev, surv = km(observed, is_event)
    samples.append(stats.CensoredData.right_censored(tt, ~ev))
    ax.step(t, s, where="post", color=pastel["edge"], lw=LW, zorder=3)
    cens_t, cens_s = tt[~ev], surv[~ev]
    ax.plot(cens_t, cens_s, linestyle="none", marker="|", markersize=3.2,
            markeredgewidth=LW, color=pastel["edge"], zorder=4)
    risk[name] = [int((observed >= x).sum()) for x in TIMES]

ax.set_xlabel("Time (days)", fontsize=10)
ax.set_ylabel("Survival probability", fontsize=10)
ax.set_ylim(0, 1.02)
# head-room on both ends: the risk-table rules span the full plot width, so the
# numbers centred on the 0 and 90 ticks stay inside them
X_PAD = 7.0
ax.set_xlim(-X_PAD, TIMES[-1] + X_PAD)
ax.set_ylim(0, 1.02)
ax.set_xticks(TIMES)
ax.set_yticks([0, 0.5, 1.0])
ft.finish(ax, frame="L")

# legend inside the axes: the curves descend from the top-left, so the top-right
# corner is the only empty region - never park the legend on the x axis
handles = [Line2D([], [], color=p["edge"], lw=LW, label=n)
           for n, p in (("Ctrl", fp.PASTELS["blue"]), ("Mut", fp.PASTELS["yellow"]))]
ax.legend(handles=handles, loc="upper right", frameon=False, fontsize=FS,
          handlelength=1.4, handletextpad=0.5, labelspacing=0.35, borderpad=0.2,
          borderaxespad=0.3)
pvalue = stats.logrank(*samples).pvalue
p_label = f"$p$ = {pvalue:.3g}" if np.isfinite(pvalue) else "$p$ unavailable"
ax.text(0.975, 0.68, p_label, transform=ax.transAxes, fontsize=10,
        ha="right", va="top")

# three-line risk table: equal pitch between every rule and the text row next to
# it (rule -> text = pitch/2, rule -> rule = pitch), columns locked to the ticks
trans = ax.get_xaxis_transform()
pitch = 0.130                      # one text row (axes is only 28 mm tall)
y_top = -0.46                      # first rule
y_mid = y_top - pitch              # rule under the header row
y_bot = y_mid - 2 * pitch          # bottom rule
x_left, x_right = ax.get_xlim()
for y in (y_top, y_mid, y_bot):
    ax.plot([x_left, x_right], [y, y], transform=trans, color="black",
            lw=LW, clip_on=False, solid_capstyle="butt")

rows = [("No. at risk", [str(t) for t in TIMES])]
for name in ("Ctrl", "Mut"):
    rows.append((name, [str(c) for c in risk[name]]))
row_centres = [y_top - pitch / 2, y_mid - pitch / 2, y_mid - 3 * pitch / 2]
for (label, values), y_row in zip(rows, row_centres):
    colour = "#404040" if label == "No. at risk" else "black"
    ax.text(-5.0, y_row, label, transform=trans, fontsize=FS, ha="right",
            va="center", color=colour, clip_on=False)
    for t, value in zip(TIMES, values):
        # every column centred on its tick; the padded rules contain the edges
        ax.text(t, y_row, value, transform=trans, fontsize=FS, ha="center",
                va="center", color=colour, clip_on=False)

ft.save(fig, os.path.join(OUT, "ex8_survival_km"))
