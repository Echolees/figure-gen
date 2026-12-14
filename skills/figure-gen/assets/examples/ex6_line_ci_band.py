"""ex6 - time course with 95 % CI bands (65 x 65 mm).

Rules exercised: L-frame, pre-mixed light fill for the band (no alpha needed),
0.5 pt line, few-point marker size 16 pt^2, direct end-of-curve labels.
"""

import os
import sys

import numpy as np
from scipy.stats import sem, t

sys.path.insert(0, os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")))
import figure_gen_template as ft          # noqa: E402
import figure_gen_palette as fp           # noqa: E402

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "out")
rng = np.random.default_rng(12)
LW = fp.SVG["stroke_pt"]

time = np.array([0, 2, 6, 12, 24, 48])
series = {
    "WT": (fp.PASTELS["blue"], np.array([1.00, 0.96, 0.88, 0.71, 0.52, 0.38])),
    "Mut": (fp.PASTELS["yellow"], np.array([1.00, 1.02, 1.00, 0.94, 0.86, 0.79])),
}

fig = ft.new_figure(65, 65)
ax = ft.panel(fig, 65, 65, left=13, bottom=14, width=47, height=45)

for name, (pastel, mean) in series.items():
    samples = rng.normal(mean, 0.06, size=(10, len(time)))
    mean = samples.mean(axis=0)
    err = t.ppf(0.975, df=len(samples) - 1) * sem(samples, axis=0)
    ax.fill_between(time, mean - err, mean + err, facecolor=pastel["fill"],
                    linewidth=0, zorder=1)
    ax.plot(time, mean, color=pastel["edge"], lw=LW, zorder=3,
            marker="o", markersize=3.2, markerfacecolor=pastel["fill"],
            markeredgecolor=pastel["edge"], markeredgewidth=LW)
    ax.annotate(name, (time[-1], mean[-1]), xytext=(4, 0), textcoords="offset points",
                fontsize=8, va="center", ha="left", color="black")

ax.set_xlabel("Time (h)", fontsize=10)
ax.set_ylabel("Signal (a.u.)", fontsize=10)
ax.set_xlim(-2, 56)
ax.margins(y=0.08)
ax.set_xticks(time)
ft.finish(ax, frame="L")
ft.save(fig, os.path.join(OUT, "ex6_line_ci_band"))
