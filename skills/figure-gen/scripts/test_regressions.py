"""Exercise the figure-gen failure cases on scratch files, without replacing examples."""
import os
from pathlib import Path
import runpy
import sys
import tempfile
import unittest
from unittest.mock import patch
import xml.etree.ElementTree as ET

import numpy as np
from scipy import stats

ASSETS = Path(__file__).resolve().parents[1] / "assets"
sys.path.insert(0, str(ASSETS))
import figure_gen_template as ft
import figure_gen_palette as fp
from svg_layout import inspect_layout, inspect_legends
from svg_text import inspect_svg_text, normalize_svg_text
import check_figures


def example(number):
    path = next((ASSETS / "examples").glob(f"ex{number}_*.py"))
    with patch.object(ft, "save"):
        return runpy.run_path(str(path))


def plot():
    fig = ft.new_figure(65, 65)
    ax = ft.panel(fig, 65, 65, 13, 14, 42, 42)
    ax.bar([0], [3], facecolor=fp.PAIRS["blue"]["fill"], label="test")
    ft.finish(ax)
    return fig


class RegressionTests(unittest.TestCase):
    def setUp(self):
        scratch = tempfile.TemporaryDirectory(dir=Path.cwd())
        self.addCleanup(scratch.cleanup)
        self.addCleanup(ft.plt.close, "all")
        self.stem = Path(scratch.name) / "plot"

    def test_math_round_trip(self):
        fig = ft.new_figure(90, 100)
        labels = [(r"$R^2$", "R2"), (r"$10^{-3}$", "10−3"), (r"$\log_{10}$", "log10"),
                  (r"$x_1 + y_2$", "x1+y2"), ("WT ($n$ = 3)", "WT (n = 3)"),
                  ("$p$ < 0.05 & $x$ > 1", "p < 0.05 & x > 1"),
                  ("$R^2$\nlog$_{10}$", "R2log10")]
        for i, (label, _) in enumerate(labels):
            fig.text(.1, .91 - .14*i, label)
        svg = self.stem.with_suffix(".svg")
        fig.savefig(svg)
        normalize_svg_text(svg)
        normalize_svg_text(svg)
        nodes = ET.parse(svg).findall(".//{*}text")
        self.assertEqual(["".join(t.itertext()).replace("\xa0", " ") for t in nodes],
                         [expected for _, expected in labels])
        self.assertLess(float(nodes[0][1].get("y")), float(nodes[0][0].get("y")))
        self.assertGreater(float(nodes[2][1].get("y")), float(nodes[2][0].get("y")))
        self.assertFalse(inspect_svg_text(svg))
        svg.write_text(svg.read_text(encoding="utf-8").replace(">10</tspan>", ">1</tspan>"),
                       encoding="utf-8")
        self.assertTrue(inspect_svg_text(svg))

    def test_km_ties_and_logrank(self):
        d = example(8)
        for flags in ([1, 0, 1], [0, 1, 1]):
            _, survival, _, ev, at_times = d["km"]([1, 1, 2], flags)
            np.testing.assert_allclose(survival, [1, 2/3, 0])
            np.testing.assert_allclose(at_times[~ev], [2/3])
        np.testing.assert_allclose(d["km"]([1, 1], [0, 0])[1], [1, 1])
        self.assertAlmostEqual(d["pvalue"], 0.3792636055)
        self.assertIn("0.379", d["ax"].texts[0].get_text())

    def test_bars_use_plotted_samples(self):
        from matplotlib.collections import PathCollection
        for n in (11, 12, 19):
            d = example(n)
            ax = d["ax"]
            points = [np.asarray(c.get_offsets()[:, 1]) for c in ax.collections
                      if isinstance(c, PathCollection)]
            np.testing.assert_allclose([p.get_height() for p in ax.patches],
                                       [p.mean() for p in points])
            upper = [seg[1, 1] for c in ax.collections if hasattr(c, "get_segments")
                     for seg in c.get_segments()]
            np.testing.assert_allclose(upper, [p.mean() + p.std(ddof=1) for p in points])
            if n == 19:
                expected = []
                for group in range(3):
                    p = stats.tukey_hsd(*points[group*3:group*3+3]).pvalue
                    expected.extend(ft.significance(v) for v in p[np.triu_indices(3, 1)])
            else:
                p = stats.tukey_hsd(*points).pvalue
                expected = [ft.significance(p[i, j]) for i, j in d["pairs"]]
            self.assertEqual([label for _, _, label in d["comparisons"]], expected)
            occupied = max(y*36/d["ylim_top"] + ft.star_headroom_mm(glyph=label)
                           for y, (_, _, label) in zip(d["ys"], d["comparisons"]))
            self.assertAlmostEqual(36 - occupied, 2.5)

    def test_totals_stay_with_modules(self):
        d = example(15)
        totals = dict(zip(d["labels"], d["TOTALS"]))
        ns = dict(zip(d["labels"], d["n_ns"]))
        self.assertEqual((totals["Module 5"], ns["Module 5"]), (12, 5))
        self.assertEqual((totals["Module 6"], ns["Module 6"]), (14, 9))

    def test_stacks(self):
        for n in (3, 8, 11, 14, 18):
            spans = [(0, j, "*") for j in range(1, n+1)]
            args = (spans, list(range(n+1)), [10.]*(n+1))
            if n == 18:
                with self.assertRaisesRegex(ValueError, "height"):
                    ft.place_rules(*args, 36, marker_mm=0.8)
            height = 50 if n == 18 else 36
            top, ys = ft.place_rules(*args, height, 11, marker_mm=.8, tick_step=.5)
            unit = height/top
            self.assertAlmostEqual((ys[0]-10)*unit - .8, 1.6)
            np.testing.assert_allclose(np.diff(ys)*unit, ft.star_headroom_mm()+.6)
            self.assertGreaterEqual(height - max(ys)*unit - ft.star_headroom_mm(), 2.5-1e-8)

    def test_only_wrapped_rows_grow(self):
        wrap = ft.wrap_label
        def one_long_term(text, **kwargs):
            if text.endswith("process 17"):
                text += " regulation of intracellular cholesterol transport"
            return wrap(text, **kwargs)
        with patch.object(ft, "wrap_label", one_long_term):
            d = example(3)
        fig = d["fig"]
        fig.canvas.draw()
        heights = [ax.bbox.height*25.4/fig.dpi for ax in d["panels"]]
        np.testing.assert_allclose([heights[0], heights[2]], [40, 40])
        self.assertTrue(40 < heights[1] < 50)
        for ax in d["panels"]:
            self.assertAlmostEqual(ax.bbox.width*25.4/fig.dpi, 40)
            boxes = [t.get_window_extent() for t in ax.get_yticklabels()]
            for box, c in zip(boxes, ax.collections):
                y = c.get_offset_transform().transform(c.get_offsets()[0])[1]
                self.assertAlmostEqual((box.y0+box.y1)/2, y)
            self.assertTrue(all(a.y0 > b.y1 for a,b in zip(boxes,boxes[1:])))
        self.assertGreater(d["xlim"][0], 0)
        self.assertEqual(len({ax.get_xlim() for ax in d["panels"]}), 1)

    def test_bad_layout_rejected(self):
        with patch("builtins.print"):
            self.assertNotEqual(check_figures.main([str(self.stem)+"*.svg"]), 0)
        for kind in ("empty", "outside", "collision"):
            fig = plot()
            if kind == "empty":
                fig.axes[0].clear()
            elif kind == "outside":
                fig.text(.95, .6, "long text running past the right edge")
            else:
                fig.text(.5, .5, "first")
                fig.text(.5, .5, "second")
            svg = self.stem.with_suffix(".svg")
            fig.savefig(svg)
            self.assertTrue(inspect_layout(svg), kind)
        fig = plot()
        fig.axes[0].legend(loc="center")
        self.assertTrue(inspect_legends(fig))

    def test_failed_save_preserves_both_files(self):
        targets = [Path(f) for f in ft.save(plot(), self.stem, quiet=True, dpi=72)]
        before = [p.read_bytes() for p in targets]
        bad = plot()
        bad.text(.5, .94, "wrong size", fontsize=13)
        with self.assertRaises(SystemExit):
            ft.save(bad, self.stem, quiet=True)
        self.assertEqual([p.read_bytes() for p in targets], before)
        replace = os.replace
        def locked(src, dest):
            if dest == targets[1]:
                raise PermissionError("PNG locked")
            replace(src, dest)
        with patch.object(os, "replace", locked), self.assertRaises(PermissionError):
            ft.save(plot(), self.stem, quiet=True, dpi=72)
        self.assertEqual([p.read_bytes() for p in targets], before)
        self.assertEqual(set(self.stem.parent.iterdir()), set(targets))


if __name__ == "__main__":
    unittest.main()
