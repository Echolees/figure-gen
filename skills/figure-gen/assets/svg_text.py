"""Make Matplotlib SVG text stable and editable in Illustrator.

Matplotlib writes multi-line Text artists as several sibling <text> elements and
mathtext runs as one explicit x coordinate per glyph. Illustrator can interpret
those forms as separate line objects or individual character objects. This
module merges sibling lines within one matplotlib text group and removes
per-glyph position lists while keeping mixed-size/style tspans.
"""

from __future__ import annotations

import re
import xml.etree.ElementTree as ET
from copy import deepcopy
from functools import lru_cache
from pathlib import Path
from xml.sax.saxutils import unescape

SVG_NS = "http://www.w3.org/2000/svg"
XLINK_NS = "http://www.w3.org/1999/xlink"
XML_NS = "http://www.w3.org/XML/1998/namespace"
SVG_TEXT = f"{{{SVG_NS}}}text"
SVG_TSPAN = f"{{{SVG_NS}}}tspan"
SVG_G = f"{{{SVG_NS}}}g"
XML_SPACE = f"{{{XML_NS}}}space"

for prefix, uri in (
    ("", SVG_NS),
    ("xlink", XLINK_NS),
    ("dc", "http://purl.org/dc/elements/1.1/"),
    ("cc", "http://creativecommons.org/ns#"),
    ("rdf", "http://www.w3.org/1999/02/22-rdf-syntax-ns#"),
):
    ET.register_namespace(prefix, uri)

POSITION_ATTRIBUTES = ("x", "y", "dx", "dy", "rotate")
TRANSLATE_RE = re.compile(
    r"^\s*translate\(\s*([-+0-9.eE]+)(?:[\s,]+([-+0-9.eE]+))?\s*\)\s*$"
)


def _position_items(value: str) -> list[str]:
    return [item for item in re.split(r"[\s,]+", value.strip()) if item]


def _first_float(value: str | None, default: float = 0.0) -> float:
    if not value:
        return default
    try:
        return float(_position_items(value)[0])
    except (TypeError, ValueError, IndexError):
        return default


def _plain(text):
    return text.replace("\xa0", " ").replace("\u2212", "-").strip()


@lru_cache(maxsize=512)
def _math_label(source):
    """Recover reading order independently of the SVG backend's grouping by style."""
    import matplotlib
    from matplotlib.mathtext import MathTextParser
    with matplotlib.rc_context(fname=str(Path(__file__).with_name("figure_gen_style.mplstyle"))):
        glyphs = MathTextParser("path").parse(source, dpi=72).glyphs
    return "".join(chr(g[2]) for g in glyphs)


def _math_sources(root):
    for group in root.iter(SVG_G):
        source = None
        for child in group:
            if child.tag is ET.Comment:
                # Matplotlib XML-escapes its comments. ElementTree decodes
                # text nodes, but leaves entities inside comments untouched.
                source = unescape((child.text or "").strip())
            elif source:
                text = next(child.iter(SVG_TEXT), None)
                if text is not None and "$" in source:
                    yield text, source
                source = None


def _reflow_math_text(text, source=None):
    """Undo style grouping, then keep one editable span per contiguous run.

    A scalar origin per run retains MathText's exact sub/superscript baselines,
    including scripts at the end of a label or both scripts on the same base.
    """
    spans = list(text)
    if not spans or any(t.tag != SVG_TSPAN or len(t) for t in spans):
        return False
    if not all(t.get("x") and t.get("y") for t in spans):
        return False
    if text.get(XML_SPACE) == "preserve" and all(len(_position_items(t.get("x"))) == 1 for t in spans):
        return False
    glyphs = []
    for t in spans:
        chars = t.text or ""
        xs = _position_items(t.get("x"))
        ys = _position_items(t.get("y"))
        if len(ys) == 1:
            ys *= len(xs)
        if len(xs) == 1 and len(chars) > 1:
            # Some backends already emit continuous words with one origin.
            chars = [chars]
        if len(xs) != len(chars) or len(ys) != len(chars):
            raise ValueError("Ambiguous SVG glyph coordinates for %r" % source)
        for x, y, char in zip(xs, ys, chars):
            glyphs.append((float(x), float(y), char, t.get("style", "")))
    if not glyphs:
        return False
    glyphs.sort(key=lambda g: g[0])
    expected = _math_label(source) if source else "".join(g[2] for g in glyphs)
    if _plain("".join(g[2] for g in glyphs)) != _plain(expected):
        # Simultaneous superscripts and subscripts overlap horizontally.
        # Use the parser's reading order, retaining each glyph's own origin.
        pending = glyphs.copy()
        glyphs = []
        for char in expected.replace("\xa0", " "):
            i = next((i for i, g in enumerate(pending) if g[2].replace("\xa0", " ") == char), None)
            if i is None:
                raise ValueError("SVG glyphs disagree with the math label %r" % source)
            glyphs.append(pending.pop(i))
        if pending:
            raise ValueError("Extra SVG glyphs for %r" % source)

    text[:] = []
    text.text = None
    text.set(XML_SPACE, "preserve")
    last = None
    for x, y, char, style in glyphs:
        key = (round(y, 4), style)
        if last != key:
            run = ET.SubElement(text, SVG_TSPAN, {XML_SPACE: "preserve", "x": f"{x:.6f}", "y": f"{y:.6f}"})
            if style:
                run.set("style", style)
            run.text = ""
            last = key
        run.text += char
    if _plain("".join(text.itertext())) != _plain(expected):
        raise ValueError("Math label changed during SVG normalization: %r" % source)
    return True


def _translation(text: ET.Element) -> tuple[str, str] | None:
    x = text.attrib.get("x")
    y = text.attrib.get("y")
    if x is not None and y is not None:
        return x, y
    match = TRANSLATE_RE.match(text.attrib.get("transform", ""))
    if not match:
        return None
    return match.group(1), match.group(2) or "0"


def _line_container(child: ET.Element) -> tuple[ET.Element, ET.Element | None] | None:
    if child.tag == SVG_TEXT and _translation(child) is not None:
        return child, None
    if child.tag == SVG_G:
        if TRANSLATE_RE.match(child.attrib.get("transform", "")) is None:
            return None
        texts = [item for item in child if item.tag == SVG_TEXT]
        if len(texts) == 1 and len(child) == len(texts):
            return texts[0], child
    return None


def _line_origin(container: tuple[ET.Element, ET.Element | None]) -> tuple[float, float] | None:
    text, parent = container
    text_pos = _translation(text)
    if text_pos is None:
        if parent is None:
            return None
        text_pos = ("0", "0")
    if parent is None:
        return float(text_pos[0]), float(text_pos[1])
    match = TRANSLATE_RE.match(parent.attrib.get("transform", ""))
    if match is None:
        return None
    return (
        float(match.group(1)) + float(text_pos[0]),
        float(match.group(2) or "0") + float(text_pos[1]),
    )


def _line_tspans(container: tuple[ET.Element, ET.Element | None]) -> list[ET.Element]:
    text, parent = container
    parent_style = parent.attrib.get("style", "") if parent is not None else ""
    text_style = text.attrib.get("style", parent_style)
    tspans = [deepcopy(child) for child in text if child.tag == SVG_TSPAN]
    if tspans:
        for tspan in tspans:
            if text_style:
                tspan.set("style", text_style + "; " + tspan.get("style", ""))
            if text.attrib.get("text-anchor") and not tspan.attrib.get("text-anchor"):
                tspan.set("text-anchor", text.attrib["text-anchor"])
        return tspans
    tspan = ET.Element(SVG_TSPAN, {XML_SPACE: "preserve"})
    if text_style:
        tspan.set("style", text_style)
    if text.attrib.get("text-anchor"):
        tspan.set("text-anchor", text.attrib["text-anchor"])
    tspan.text = text.text or ""
    return [tspan]


def _merge_text_group(group: ET.Element) -> bool:
    children = [child for child in list(group) if isinstance(child.tag, str)]
    containers = [_line_container(child) for child in children]
    if len(containers) < 2 or any(container is None for container in containers):
        return False
    containers = [container for container in containers if container is not None]
    origins = [_line_origin(container) for container in containers]
    if any(origin is None for origin in origins):
        return False

    merged = ET.Element(SVG_TEXT, {XML_SPACE: "preserve"})
    for container, origin in zip(containers, origins):
        assert origin is not None
        tspans = _line_tspans(container)
        if not tspans:
            continue
        for j, tspan in enumerate(tspans):
            for k, attr in enumerate(("x", "y")):
                if j == 0 or attr in tspan.attrib:
                    tspan.set(attr, str(origin[k] + _first_float(tspan.get(attr))))
            tspan.tail = None
            merged.append(tspan)
    if len(merged) == 0:
        return False
    lines = ["".join(t.itertext()) for t, _ in containers]
    if _plain("".join(merged.itertext())) != _plain("".join(lines)):
        raise ValueError("Multiline SVG label changed during normalization")
    if any(child.tag is ET.Comment for child in group):
        merged.set("aria-label", "\n".join(lines))
    for child in list(group):
        group.remove(child)
    group.append(merged)
    return True


def _reflow_text_elements(root: ET.Element) -> int:
    changed = 0
    sources = dict(_math_sources(root))
    for text in root.iter(SVG_TEXT):
        if _reflow_math_text(text, sources.get(text)):
            changed += 1
    return changed


def _mark_inline_scripts(root: ET.Element) -> int:
    changed = 0
    for tspan in root.iter(SVG_TSPAN):
        if "baseline-shift" in tspan.attrib and "dy" not in tspan.attrib:
            tspan.set("dy", "0")
            changed += 1
    return changed


def _merge_multiline_labels(root: ET.Element) -> int:
    changed = 0
    for group in root.iter(SVG_G):
        if not group.attrib.get("id", "").startswith("text_"):
            continue
        if _merge_text_group(group):
            changed += 1
    return changed


def inspect_svg_text(path: str | Path) -> list[str]:
    tree = ET.parse(path, parser=ET.XMLParser(target=ET.TreeBuilder(insert_comments=True)))
    root = tree.getroot()
    issues: list[str] = []
    for text, source in _math_sources(root):
        actual = _plain("".join(text.itertext()))
        expected = _plain(_math_label(source))
        # Older normalized multiline groups retain just the first math comment.
        if actual != expected and actual.startswith(expected):
            lines = [t for t in text if t.get("x") is not None and t.get("y") is not None]
            if len(lines) > 1 and abs(_first_float(lines[-1].get("y")) - _first_float(lines[0].get("y"))) > 7:
                continue
        if actual != expected:
            issues.append(f"math label {source!r} was exported as {actual!r}")
    for text in root.iter(SVG_TEXT):
        if text.get("aria-label") and text.get(XML_SPACE) == "preserve":
            label = text.get("aria-label").replace("\n", "")
            if _plain("".join(text.itertext())) != _plain(label):
                issues.append(f"multiline label differs from {label!r}")
    for element in root.iter():
        if element.tag not in (SVG_TEXT, SVG_TSPAN):
            continue
        for attribute in POSITION_ATTRIBUTES:
            value = element.attrib.get(attribute)
            if value and len(_position_items(value)) > 1:
                issues.append(f"per-glyph {attribute} list on <{element.tag.split('}')[-1]}>")
    for group in root.iter(SVG_G):
        if not group.attrib.get("id", "").startswith("text_"):
            continue
        containers = [child for child in group if _line_container(child) is not None]
        if len(containers) > 1:
            issues.append(
                f"{group.attrib.get('id')} contains {len(containers)} separate line containers"
            )
    for text in root.iter(SVG_TEXT):
        tspans = [child for child in text if child.tag == SVG_TSPAN]
        for previous, current in zip(tspans, tspans[1:]):
            same_style = previous.attrib.get("style", "") == current.attrib.get("style", "")
            same_y = _first_float(previous.attrib.get("y"), 0.0) == _first_float(current.attrib.get("y"), 0.0)
            previous_text = previous.text or ""
            current_text = current.text or ""
            if same_style and same_y and current.get("x") is None and previous_text and current_text and len(previous_text) == 1 and len(current_text) == 1:
                issues.append("adjacent per-character tspans were not reflowed")
                break
    return issues


def normalize_svg_text(path: str | Path) -> tuple[int, int]:
    path = Path(path)
    parser = ET.XMLParser(target=ET.TreeBuilder(insert_comments=True))
    tree = ET.parse(path, parser=parser)
    root = tree.getroot()
    reflowed = _reflow_text_elements(root)
    merged = _merge_multiline_labels(root)
    marked = _mark_inline_scripts(root)
    if reflowed or merged or marked:
        tree.write(path, encoding="utf-8", xml_declaration=True, short_empty_elements=True)
    issues = inspect_svg_text(path)
    if issues:
        raise ValueError("Illustrator-unfriendly SVG text: " + "; ".join(issues))
    return reflowed, merged
