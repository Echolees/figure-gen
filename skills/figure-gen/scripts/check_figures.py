"""Batch QA for a whole figure set: style contract + layout sanity.

``svg_style.py check`` validates one file's line widths, fonts and canvas; this
script adds the two failure modes that only show up across a batch:

* **empty figure** - the SVG contains no drawing marks or no palette colour
  (a plot whose axes were pushed off the canvas renders as "labels only");
* **content outside the canvas** - every path / rect / text element must sit
  inside the viewport. This also catches a label gutter that is counted twice
  and pushes the axes off the page.

Usage
-----
    python scripts/check_figures.py "outputs/*/figures/*.svg"
    python scripts/check_figures.py "figs/*.svg" --allow-opacity
    python scripts/check_figures.py "outputs/*/figures/*.svg" \
        --stroke 0.5 --stroke-exceptions volcanoes.txt:0.25,0.5

``--stroke`` is the house width (0.5 pt).  Files listed in an exception spec may
use the given set instead (e.g. scatter markers with 0.25 pt edges): they are
validated by normalising the strokes to the house width in a temporary copy,
running the standard checker on that copy, and separately asserting that the
original only uses the allowed widths.

Exit code 1 if anything fails.
"""

from __future__ import annotations

import argparse
import glob
import os
import re
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
CHECKER = os.path.join(HERE, "svg_style.py")
ASSETS = os.path.normpath(os.path.join(HERE, "..", "assets"))
sys.path.insert(0, ASSETS)
from svg_text import inspect_svg_text  # noqa: E402

# every colour the house palette can put on a figure - collected from the
# palette module itself so a new pair never has to be registered twice
def _palette_hexes():
    sys.path.insert(0, os.path.normpath(os.path.join(HERE, "..", "assets")))
    try:
        import figure_gen_palette as fp
    except Exception:                       # palette not importable -> fall back
        return {"#afdaf5", "#5b9bd5"}
    hexes = set()
    for group in ("PAIRS", "PASTELS", "SERIES"):
        for pair in getattr(fp, group, {}).values():
            for key in ("fill", "edge"):
                if isinstance(pair.get(key), str) and pair[key].startswith("#"):
                    hexes.add(pair[key].lower())
    for value in getattr(fp, "MARKERS", {}).values():
        if isinstance(value, str) and value.startswith("#"):
            hexes.add(value.lower())
    for value in getattr(fp, "TEXT", {}).values():
        if isinstance(value, str) and value.startswith("#"):
            hexes.add(value.lower())
    return hexes


PALETTE_HEXES = _palette_hexes()

# a literal format string inside a <text> element means a label builder printed
# the template instead of the value (a real bug: "%+.1f" ended up in six figures
# of a delivered batch - caught by exactly this check)
TEXT_ELEMENT = re.compile(r"<text[^>]*>(.*?)</text>", re.S)
FORMAT_LIKE = re.compile(r"%[-+ #0-9.]*[dfg]|\{[^{}]*:[^{}]*\}")


def format_leak(text):
    for content in TEXT_ELEMENT.findall(text):
        match = FORMAT_LIKE.search(content)
        if match:
            return content[:50]
    return None


def canvas(text):
    w = float(re.search(r'width="([\d.]+)pt"', text).group(1))
    h = float(re.search(r'height="([\d.]+)pt"', text).group(1))
    return w, h


def stroke_widths_pt(text):
    """All stroke widths of an SVG, converted to pt (viewBox units -> pt)."""
    w, _ = canvas(text)
    vb = re.search(r'viewBox="0 0 ([\d.]+) [\d.]+"', text)
    ratio = (float(vb.group(1)) / w) if vb else 1.0
    return {round(float(m.group(1)) * ratio, 3)
            for m in re.finditer(r'stroke-width\s*[:=]\s*"?([\d.]+)', text)}


def missing_marks(text):
    marks = (text.count("<path") + text.count("<rect") + text.count("<use")
             + text.count("<circle"))
    hits = sum(text.lower().count(c) for c in PALETTE_HEXES)
    return marks < 5 or hits == 0


def outside_canvas(text, tol=3.0):
    # <defs> / <clipPath> store reusable geometry in LOCAL coordinates (markers,
    # tick marks, legend size symbols, clip shapes).  They are not placed on the
    # page, so drop them before measuring positions - otherwise a legend marker
    # drawn at the origin reports as "outside the canvas".
    text = re.sub(r"<defs\b.*?</defs>", "", text, flags=re.S)
    text = re.sub(r"<clipPath\b.*?</clipPath>", "", text, flags=re.S)
    w, h = canvas(text)
    pts = [(float(x), float(y))
           for x, y in re.findall(r'd="M\s*(-?[\d.]+)[ ,](-?[\d.]+)', text)]
    pts += [(float(x), float(y)) for x, y in
            re.findall(r'<rect[^>]*x="(-?[\d.]+)"[^>]*y="(-?[\d.]+)"', text)]
    pts += [(float(x), float(y)) for x, y in
            re.findall(r'<text[^>]*x="(-?[\d.]+)"[^>]*y="(-?[\d.]+)"', text)]
    return [p for p in pts if not (-tol <= p[0] <= w + tol and -tol <= p[1] <= h + tol)]


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("pattern", help='glob, e.g. "outputs/*/figures/*.svg"')
    ap.add_argument("--stroke", default="0.5", help="house stroke width in pt")
    ap.add_argument("--allow-opacity", action="store_true",
                    help="accept transparency (dense scatter panels)")
    ap.add_argument("--stroke-exceptions", action="append", default=[],
                    metavar="FILE:WIDTHS",
                    help="file (or glob) plus allowed widths, e.g. "
                         "'volcano.svg:0.25,0.5' - repeatable")
    args = ap.parse_args(argv)

    exceptions = {}
    for spec in args.stroke_exceptions:
        path_or_glob, _, widths = spec.rpartition(":")
        for path in glob.glob(path_or_glob) or [path_or_glob]:
            exceptions[os.path.basename(path)] = tuple(
                float(v) for v in widths.split(",") if v.strip())

    svgs = sorted(glob.glob(args.pattern, recursive=True))
    failures = []
    for svg in svgs:
        text = open(svg, encoding="utf-8").read()
        name = os.path.basename(svg)

        text_issues = inspect_svg_text(svg)
        if text_issues:
            failures.append((name, "text structure: " + "; ".join(text_issues[:3])))

        if name in exceptions:
            allowed = exceptions[name]
            got = stroke_widths_pt(text)
            if not got <= set(allowed):
                failures.append((name, "stroke widths %s outside %s"
                                 % (sorted(got), list(allowed))))
            with tempfile.TemporaryDirectory() as tmp:
                normalised = re.sub(r'(stroke-width\s*[:=]\s*"?)[\d.]+',
                                    r"\g<1>%s" % args.stroke, text)
                tmp_svg = os.path.join(tmp, name)
                open(tmp_svg, "w", encoding="utf-8").write(normalised)
                cmd = [sys.executable, CHECKER, "check", tmp_svg]
                if args.allow_opacity:
                    cmd.append("--allow-opacity")
                if subprocess.run(cmd, capture_output=True).returncode != 0:
                    failures.append((name, "style check != OK after normalising strokes"))
        else:
            cmd = [sys.executable, CHECKER, "check", svg, "--stroke", args.stroke]
            if args.allow_opacity:
                cmd.append("--allow-opacity")
            if subprocess.run(cmd, capture_output=True).returncode != 0:
                failures.append((name, "style check != OK"))

        leak = format_leak(text)
        if leak:
            failures.append((name, "unsubstituted format string in a label: %r" % leak))
        if missing_marks(text):
            failures.append((name, "no drawing marks / no palette colour"))
        out = outside_canvas(text)
        if out:
            failures.append((name, "%d element(s) outside the canvas, e.g. %s"
                             % (len(out), out[0])))

    print("figures checked:", len(svgs))
    if failures:
        for name, why in failures:
            print("  FAIL %s - %s" % (name, why))
        return 1
    print("all figures pass: style contract, non-empty, fully inside the canvas")
    return 0


if __name__ == "__main__":
    sys.exit(main())
