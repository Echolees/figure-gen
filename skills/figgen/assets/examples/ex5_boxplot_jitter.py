"""ex5 - box + jitter: two conditions across four markers (85 x 72 mm).

Rules exercised: L-frame, duo-tone boxes, 0.5 pt median/whiskers, translucent
jittered points (dense-scatter exception), direct p-value annotation, no title.
"""

import os
import sys

import numpy as np
from matplotlib.lines import Line2D    # noqa: E402

SKILL = r"C:\Users\MorzL\.codex\skills\figgen"
sys.path.insert(0, os.path.join(SKILL, "assets"))
import figgen_template as ft          # noqa: E402
import figgen_palette as fp           # noqa: E402

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "out")
rng = np.random.default_rng(4)
LW = fp.SVG["stroke_pt"]

markers = ["Npc1a", "Abca1", "Srebf2", "Hmgcr"]
conditions = [("10D", fp.PASTELS["blue"]), ("1M", fp.PASTELS["yellow"])]
effect = [0.15, 0.55, 0.95, 0.35]
pvals = ["p = 0.42", "p = 0.008", "p = 3e-4", "p = 0.11"]

fig = ft.new_figure(65, 65)
ax = ft.panel(fig, 65, 65, left=13, bottom=14, width=43, height=42)

for gi, (name, pastel) in enumerate(conditions):
    for mi in range(len(markers)):
        centre = mi + (gi - 0.5) * 0.40
        vals = rng.normal(8 + gi * effect[mi], 0.55, 8)
        ax.boxplot([vals], positions=[centre], widths=0.30, patch_artist=True,
                   showfliers=False,
                   medianprops=dict(color="black", lw=LW),
                   boxprops=dict(facecolor=pastel["fill"], edgecolor=pastel["edge"], lw=LW),
                   whiskerprops=dict(color=pastel["edge"], lw=LW),
                   capprops=dict(color=pastel["edge"], lw=LW))
        ax.scatter(rng.normal(centre, 0.035, vals.size), vals, s=4,
                   facecolor=pastel["edge"], edgecolor="none",
                   alpha=0.55, zorder=3)

for mi, txt in enumerate(pvals):
    # two annotation rows so neighbouring labels cannot collide
    ax.text(mi, 11.75 if mi % 2 == 0 else 11.15, txt, ha="center", va="bottom",
            fontsize=8, style="italic")

ax.set_xticks(np.arange(len(markers)))
ax.set_xticklabels(markers, fontsize=8)
ax.set_ylabel("log$_2$ (VST counts)", fontsize=10)
ax.set_ylim(5.5, 12.3)
ft.finish(ax, frame="L")

handles = [Line2D([], [], marker="s", linestyle="none", markersize=5,
                  markerfacecolor=p["fill"], markeredgecolor=p["edge"],
                  markeredgewidth=LW, label=name) for name, p in conditions]
ax.legend(handles=handles, loc="lower right", frameon=False, fontsize=8,
          handletextpad=0.4, labelspacing=0.3, borderpad=0.2)

ft.save(fig, os.path.join(OUT, "ex5_boxplot_jitter"), allow_opacity=True)
