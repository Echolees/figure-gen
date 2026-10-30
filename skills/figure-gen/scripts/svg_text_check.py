#!/usr/bin/env python3
"""Check that SVG labels remain continuous, Illustrator-friendly text objects."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

HERE = Path(__file__).resolve()
sys.path.insert(0, str(HERE.parents[1] / "assets"))
from svg_text import inspect_svg_text  # noqa: E402


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("svg", nargs="+", type=Path)
    args = parser.parse_args()
    failures = 0
    for path in args.svg:
        issues = inspect_svg_text(path)
        if issues:
            failures += 1
            print(f"FAIL {path}")
            for issue in issues:
                print(f"  {issue}")
        else:
            print(f"OK   {path}")
    if failures:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
