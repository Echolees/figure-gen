"""Batch QA for a whole figure set: style contract + layout sanity.

``svg_style.py check`` validates one file's line widths, fonts and canvas; this
script checks visible data marks, text integrity, label collisions and canvas
bounds. The export helper additionally checks legend coverage on the live figure.

Usage
-----
    python scripts/check_figures.py "outputs/*/figures/*.svg"
    python scripts/check_figures.py "figs/*.svg" --allow-opacity
    python scripts/check_figures.py "outputs/*/figures/*.svg" \
        --stroke 0.5 --stroke-exceptions volcano.svg:0.25,0.5

``--stroke`` is the house width (0.5 pt).  Files listed in an exception spec may
use the given set instead (e.g. scatter markers with 0.25 pt edges): they are
validated on the original file with the corresponding --stroke widths.

Exit code 1 if anything fails.
"""

from __future__ import annotations

import argparse
import glob
import fnmatch
import os
import re
import subprocess
import sys
import xml.etree.ElementTree as ET

HERE = os.path.dirname(os.path.abspath(__file__))
CHECKER = os.path.join(HERE, "svg_style.py")
ASSETS = os.path.normpath(os.path.join(HERE, "..", "assets"))
sys.path.insert(0, ASSETS)
from svg_text import inspect_svg_text  # noqa: E402
from svg_layout import inspect_layout  # noqa: E402
import figure_gen_palette as fp


PALETTE = {v.lower() for group in (fp.PAIRS, fp.PASTELS, fp.SERIES)
           for pair in group.values() for v in pair.values()}
PALETTE.update(c.lower() for c in [*fp.MARKERS.values(), *fp.TEXT.values(), *fp.HEATMAP["stops"]])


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
        if not path_or_glob or not widths:
            ap.error("Expected FILE:WIDTHS for --stroke-exceptions")
        exceptions[path_or_glob] = widths

    svgs = sorted(glob.glob(args.pattern, recursive=True))
    if not svgs:
        print(f"FAIL no SVG files matched {args.pattern!r}")
        return 1
    failures = []
    for svg in svgs:
        name = os.path.basename(svg)
        try:
            with open(svg, encoding="utf-8") as handle:
                text = handle.read()
            issues = inspect_svg_text(svg) + inspect_layout(svg)
            colors = set(re.findall(r"#[0-9a-f]{6}\b", text.lower()))
            if PALETTE.isdisjoint(colors):
                issues.append("no house palette colour")
            if issues:
                failures.append((name, " | ".join(issues[:5])))
            leak = format_leak(text)
            if leak:
                failures.append((name, f"unsubstituted format string in a label: {leak!r}"))
        except (OSError, ValueError, ET.ParseError) as err:
            failures.append((name, str(err)))
            continue
        stroke = args.stroke
        for pattern, widths in exceptions.items():
            if fnmatch.fnmatch(name, pattern) or fnmatch.fnmatch(svg, pattern):
                stroke = widths
        cmd = [sys.executable, CHECKER, "check", svg, "--stroke", stroke]
        if args.allow_opacity:
            cmd.append("--allow-opacity")
        report = subprocess.run(cmd, capture_output=True, text=True)
        if report.returncode:
            failures.append((name, report.stdout.strip() or report.stderr.strip()))

    print("figures checked:", len(svgs))
    if failures:
        for name, why in failures:
            print("  FAIL %s - %s" % (name, why))
        return 1
    print("all figures pass the style, text and layout checks")
    return 0


if __name__ == "__main__":
    sys.exit(main())
