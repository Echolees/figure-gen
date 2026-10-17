"""Collapse the font fallback chain in exported SVGs to a single family.

matplotlib writes the whole rcParams stack into every ``<text>`` element, e.g.

    font: 8px 'Arial', 'Helvetica', 'Liberation Sans', 'DejaVu Sans', sans-serif

Illustrator resolves each name in turn and pops an "unknown problem" dialog for
the ones that are not installed.  Delivered figures therefore declare **Arial**
only; the fallback chain stays in ``figure_gen_style.mplstyle`` where it belongs
(rendering), and Liberation Sans is metric-compatible with Arial anyway.

Usage::

    python scripts/fix_svg_fonts.py "outputs/*/figures/*.svg"
    python scripts/fix_svg_fonts.py "figs/*.svg" --dry-run

Exit code 0 always; the summary lists how many files were rewritten.
"""

from __future__ import annotations

import argparse
import glob
import re
import sys

CHAIN = re.compile(r"(['\"])Arial\1(\s*,\s*(['\"])(?:Helvetica|Liberation Sans|DejaVu Sans)\3)+")
LOOSE = re.compile(r"Arial\s*,\s*(?:Helvetica|Liberation Sans|DejaVu Sans)(?:\s*,\s*sans-serif)?")
FULL = re.compile(r"(['\"])(Helvetica|Liberation Sans|DejaVu Sans)\1\s*,?\s*")


def tidy(text):
    """Return (text, changed) with every font stack collapsed to Arial."""
    fixed = CHAIN.sub("Arial", text)
    fixed = LOOSE.sub("Arial", fixed)
    fixed = FULL.sub("", fixed)
    fixed = re.sub(r"Arial\s*,\s*sans-serif", "Arial", fixed)
    return fixed, fixed != text


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("pattern", help='glob, e.g. "outputs/*/figures/*.svg"')
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args(argv)

    files = sorted(glob.glob(args.pattern, recursive=True))
    changed = 0
    for path in files:
        text = open(path, encoding="utf-8").read()
        fixed, touched = tidy(text)
        if touched:
            changed += 1
            if not args.dry_run:
                with open(path, "w", encoding="utf-8") as handle:
                    handle.write(fixed)
    print("svg files:", len(files), "| rewritten:", changed,
          "(dry run)" if args.dry_run else "")
    return 0


if __name__ == "__main__":
    sys.exit(main())