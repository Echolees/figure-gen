"""ex7 - forest plot: effect size with 95 % CI (100 x 65 mm).

Rules exercised: no top/right/left spines, dashed reference line at 0, pastel
point + 0.5 pt CI whiskers, numeric column at the right in #555555, category
labels in the left gutter.
"""

import os
import sys

import numpy as np

SKILL = r"C:\Users\MorzL\.codex\skills\figgen"
sys.path.insert(0, os.path.join(SKILL, "assets"))
import figgen_template as ft          # noqa: E402
import figgen_palette as fp           # noqa: E402

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "out")
LW = fp.SVG["stroke_pt"]

terms = ["Sterol uptake", "Esterification", "SREBP sensing", "Bile acid synthesis",
         "Oxysterol clearance", "Efflux / secretion", "FXR-FGF15 axis", "Hedgehog signalling"]
est = np.array([0.82, 0.44, -0.31, 0.65, -0.52, 0.28, -0.74, 0.12])
lo = est - np.array([0.34, 0.22, 0.18, 0.29, 0.26, 0.15, 0.31, 0.20])
hi = est + np.array([0.34, 0.22, 0.18, 0.29, 0.26, 0.15, 0.31, 0.20])
y = np.arange(len(terms))[::-1]

# whole-figure ratio ~1.06 (canvas includes axis title + the numeric column)
# horizontal overflow: keep the 65 mm edge, widen only for labels + plot + numbers
W, H = 100.0, 65.0
fig = ft.new_figure(W, H)
ax = ft.panel(fig, W, H, left=30, bottom=12, width=34, height=42)

pastel = fp.PASTELS["blue"]
ax.errorbar(est, y, xerr=[est - lo, hi - est], fmt="none", ecolor=pastel["edge"],
            elinewidth=LW, capsize=1.5, capthick=LW, zorder=2)
ax.scatter(est, y, s=16, facecolor=pastel["fill"], edgecolor=pastel["edge"],
           linewidths=LW, zorder=3)
ax.axvline(0, color="black", lw=LW, dashes=(2.1, 1.4), zorder=1)

X_LIM = 1.30
for yi, e, l, h in zip(y, est, lo, hi):
    ax.text(X_LIM + 0.02, yi, "%.2f [%.2f, %.2f]" % (e, l, h), fontsize=8, va="center",
            ha="left", color=fp.TEXT["value"])

ax.set_yticks(y)
ax.set_yticklabels(terms, fontsize=8)
ax.set_xlim(-X_LIM, X_LIM)
ax.set_xticks([-1.0, -0.5, 0, 0.5, 1.0])
ax.set_xlabel("log$_2$ fold change (1M / 10day)", fontsize=10)
ax.set_ylim(-0.6, len(terms) - 0.4)
for side in ("top", "right", "left"):
    ax.spines[side].set_visible(False)
ax.spines["bottom"].set_linewidth(LW)
ax.tick_params(axis="x", length=2.8, width=LW, labelsize=8, pad=2)
ax.tick_params(axis="y", length=0, pad=3)

# the two side labels are centred on their own half of a symmetric x axis, so
# they are mirror images about the dashed reference line at 0
trans_x = ax.get_xaxis_transform()
for x_centre, label in ((-X_LIM / 2, "10D"), (X_LIM / 2, "1M")):
    ax.text(x_centre, 1.02, label, transform=trans_x, fontsize=8, ha="center",
            va="bottom", color="#404040")
ft.save(fig, os.path.join(OUT, "ex7_forest_plot"))
