"""ex1 - PCA / volcano / MA row (130 x 130 mm).

Demonstrates the dense-scatter rules: low-saturation pastel fills, mid-tone
0.25 pt edges, transparency (alpha) instead of opaque blobs, grey background
cloud, box frames and near-square plot areas.
"""

import os
import sys

import numpy as np

sys.path.insert(0, os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")))
import figure_gen_template as ft          # noqa: E402
import figure_gen_palette as fp           # noqa: E402

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "out")
SC = fp.SCATTER
rng = np.random.default_rng(7)

# --- synthetic stand-ins for the real tables ---------------------------------
# One row per sample. Compute both scores and explained variance from the same matrix.
data = rng.normal(0, 2.0, (8, 12))
data[4:] += 20.0
u, singular, _ = np.linalg.svd(data - data.mean(axis=0), full_matrices=False)
scores = u[:, :2] * singular[:2]
variance = singular ** 2 / (singular ** 2).sum()
pca = {"Group A": scores[:4].T, "Group B": scores[4:].T}
lfc = rng.normal(0, 3.0, 4000)      # keep the bundled example light; real data is usually denser
p = 10 ** (-np.abs(lfc) * rng.uniform(2, 30, lfc.size))
ns = np.abs(lfc) < 1

# whole-figure ratio 1.0: two panels on top, the third centred below
W, H = 130.0, 130.0          # 2 x 2 units (U = 65 mm)
fig = ft.new_figure(W, H)

# a - PCA
axa = ft.panel(fig, W, H, left=14, bottom=78, width=44, height=40)
for grp, (px, py) in pca.items():
    pastel = fp.PASTELS["blue"] if grp == "Group A" else fp.PASTELS["yellow"]
    axa.scatter(px, py, s=SC["s_few"], facecolor=pastel["fill"],
                edgecolor=pastel["edge"], linewidths=SC["edge_lw"],
                alpha=SC["alpha_few"], zorder=3)
axa.axhline(0, color="#BBBBBB", lw=0.5, dashes=(2.1, 1.4))
axa.axvline(0, color="#BBBBBB", lw=0.5, dashes=(2.1, 1.4))
axa.text(0.05, 0.90, f"A ($n$ = {len(pca['Group A'][0])})", transform=axa.transAxes, fontsize=8,
         ha="left", va="center")
axa.text(0.95, 0.10, f"B ($n$ = {len(pca['Group B'][0])})", transform=axa.transAxes, fontsize=8,
         ha="right", va="center")
axa.set_xlabel(f"PC1 ({variance[0]:.1%})", fontsize=10)
axa.set_ylabel(f"PC2 ({variance[1]:.1%})", fontsize=10)
ft.finish(axa, frame="box")

# b - volcano
axb = ft.panel(fig, W, H, left=74, bottom=78, width=44, height=40)
up = (~ns) & (lfc > 0)
down = (~ns) & (lfc < 0)
axb.scatter(lfc[ns], -np.log10(p[ns]), s=SC["s_ns"], c=fp.MARKERS["grey"],
            linewidths=0, alpha=SC["alpha_ns"], zorder=1)
for mask, pastel in ((down, fp.PASTELS["blue"]), (up, fp.PASTELS["yellow"])):
    axb.scatter(lfc[mask], -np.log10(p[mask]), s=SC["s_sig"],
                facecolor=pastel["fill"], edgecolor=pastel["edge"],
                linewidths=SC["edge_lw"], alpha=SC["alpha_sig"], zorder=2)
axb.axvline(-1, color="black", lw=0.5, dashes=(2.1, 1.4))
axb.axvline(1, color="black", lw=0.5, dashes=(2.1, 1.4))
axb.set_xlabel("log$_2$ FC (B / A)", fontsize=10)
axb.set_ylabel("$-\\log_{10}$ $p$", fontsize=10)
axb.text(0.97, 0.96, "up in B: %s\ndown in B: %s"
         % ("{:,}".format(int(up.sum())), "{:,}".format(int(down.sum()))),
         transform=axb.transAxes, fontsize=8, ha="right", va="top", linespacing=1.4)
ft.finish(axb, frame="box")

# c - MA
axc = ft.panel(fig, W, H, left=44, bottom=16, width=44, height=40)
base = 10 ** rng.uniform(0.5, 5.0, lfc.size)
axc.scatter(np.log10(base[ns]), lfc[ns], s=SC["s_ns"], c=fp.MARKERS["grey"],
            linewidths=0, alpha=SC["alpha_ns"], zorder=1)
for mask, pastel in ((down, fp.PASTELS["blue"]), (up, fp.PASTELS["yellow"])):
    axc.scatter(np.log10(base[mask]), lfc[mask], s=SC["s_sig"],
                facecolor=pastel["fill"], edgecolor=pastel["edge"],
                linewidths=SC["edge_lw"], alpha=SC["alpha_sig"], zorder=2)
for yv in (-1, 1):
    axc.axhline(yv, color="black", lw=0.5, dashes=(2.1, 1.4))
axc.set_xlabel("log$_{10}$ mean count", fontsize=10)
axc.set_ylabel("log$_2$ FC (shrunken)", fontsize=10)
ft.finish(axc, frame="box")

ft.save(fig, os.path.join(OUT, "ex1_scatter_panels"), allow_opacity=True, stroke="0.25,0.5")
