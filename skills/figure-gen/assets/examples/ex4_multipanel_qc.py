"""ex4 - mixed-type panel row: bars + boxplots + line profile (130 x 130 mm).

Shows that different chart types in one canvas share the same furniture:
L-frame axes, 0.5 pt strokes, 8/10 pt Arial, duo-tone fills, no grid, no title.
"""

import os
import sys

import numpy as np

sys.path.insert(0, os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")))
import figure_gen_template as ft          # noqa: E402
import figure_gen_palette as fp           # noqa: E402

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "out")
LIB = fp.PAIRS["blue"]
rng = np.random.default_rng(11)
short = ["A_%d" % (i + 1) for i in range(5)]

# whole-figure ratio 1.0: two panels on top, the profile panel centred below
W, H = 130.0, 130.0          # 2 x 2 units (U = 65 mm)
fig = ft.new_figure(W, H)

# a - library size bars
vals = np.array([18.1, 18.3, 18.4, 16.9, 17.8])
panel_w, bar_w, _, xlim = ft.bar_geometry(len(vals))   # 5 categories -> 30.5 mm panel
axa = ft.panel(fig, W, H, left=14, bottom=80, width=panel_w, height=36)
x = np.arange(len(vals))
axa.bar(x, vals, width=bar_w, color=LIB["fill"], edgecolor=LIB["edge"], linewidth=0.5)
for xi, v in zip(x, vals):
    axa.text(xi, v + 0.35, "%.1f" % v, ha="center", va="bottom", fontsize=8)
axa.set_xlim(*xlim)
axa.set_xticks(x)
axa.set_xticklabels(short, rotation=45, ha="right", rotation_mode="anchor")
axa.set_ylabel("Count (million)", fontsize=10)
axa.set_ylim(0, 21)
ft.finish(axa, frame="L")

# b - expression boxplots
axb = ft.panel(fig, W, H, left=74, bottom=80, width=44, height=36)
data = [rng.normal(8.5, 1.0, 4000) for _ in short]
axb.boxplot(data, widths=0.55, patch_artist=True, showfliers=True,
            medianprops=dict(color="black", lw=0.5),
            boxprops=dict(facecolor=LIB["fill"], edgecolor=LIB["edge"], lw=0.5),
            whiskerprops=dict(color=LIB["edge"], lw=0.5),
            capprops=dict(color=LIB["edge"], lw=0.5),
            flierprops=dict(marker="o", markersize=1.1,
                            markerfacecolor=fp.MARKERS["grey"], markeredgecolor="none"))
axb.set_xticks(np.arange(1, len(short) + 1))
axb.set_xticklabels(short, rotation=45, ha="right", rotation_mode="anchor")
axb.set_ylabel("log$_2$ (signal)", fontsize=10)
ft.finish(axb, frame="L")

# c - gene body coverage lines (five distinct marker shapes)
axc = ft.panel(fig, W, H, left=42.0, bottom=20, width=48, height=36)
markers = ("o", "s", "^", "D", "v")
pos = np.linspace(2.5, 97.5, 20)
for i, name in enumerate(short):
    profile = np.concatenate([np.full(11, 0.004), np.linspace(0.02, 0.16, 7), [0.06, 0.03]])
    axc.plot(pos, profile + rng.normal(0, 0.004, 20), color=fp.INK, lw=0.5,
             marker=markers[i], markersize=2.8, markerfacecolor=LIB["fill"],
             markeredgecolor=fp.INK, markeredgewidth=0.5, label=name)
axc.set_xlabel("Relative position (5$\\prime$ $\\rightarrow$ 3$\\prime$)",
               fontsize=10)
axc.set_ylabel("Fraction", fontsize=10)
axc.set_xlim(0, 100)
axc.legend(loc="upper left", frameon=False, fontsize=8, handlelength=1.4,
           labelspacing=0.28, borderpad=0.0, handletextpad=0.5)
ft.finish(axc, frame="L")

ft.save(fig, os.path.join(OUT, "ex4_multipanel_qc"))
