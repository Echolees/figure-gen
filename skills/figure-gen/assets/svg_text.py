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
from bisect import bisect_left
from copy import deepcopy
from pathlib import Path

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


def _tspan_run(tspan: ET.Element) -> dict[str, object] | None:
    if len(tspan):
        return None
    text_value = tspan.text or ""
    if not text_value:
        return None
    return {
        "element": tspan,
        "text": text_value,
        "x": [_first_float(item) for item in _position_items(tspan.attrib.get("x", "0"))],
        "y": _first_float(tspan.attrib.get("y"), 0.0),
        "style": tspan.attrib.get("style", ""),
        "anchor": tspan.attrib.get("text-anchor"),
    }


def _append_run(target: list[dict[str, object]], run: dict[str, object]) -> None:
    if target and target[-1]["style"] == run["style"] and abs(float(target[-1]["y"]) - float(run["y"])) < 1e-4:
        target[-1]["text"] = str(target[-1]["text"]) + str(run["text"])
        target[-1]["x"] = list(target[-1]["x"]) + list(run["x"])
    else:
        target.append(run)


def _reflow_math_text(text: ET.Element) -> bool:
    """Turn per-glyph mathtext runs into flowing text with inline sub/superscripts."""
    runs = [_tspan_run(child) for child in list(text) if child.tag == SVG_TSPAN]
    if not runs or any(run is None for run in runs):
        return False
    runs = [run for run in runs if run is not None]
    y_weights: dict[float, int] = {}
    for run in runs:
        key = round(float(run["y"]), 4)
        y_weights[key] = y_weights.get(key, 0) + len(str(run["text"]))
    primary_y = max(y_weights, key=y_weights.get)

    primary: list[dict[str, object]] = []
    secondary: list[dict[str, object]] = []
    for run in sorted(runs, key=lambda item: float(item["x"][0]) if item["x"] else 0.0):
        if abs(float(run["y"]) - primary_y) < 1e-3:
            _append_run(primary, run)
        else:
            secondary.append(run)
    if not primary:
        return False

    events: list[tuple[int, int, dict[str, object]]] = []
    for run_index, run in enumerate(primary):
        for sub in secondary:
            sub_x = float(sub["x"][0]) if sub["x"] else 0.0
            if float(run["x"][0]) <= sub_x <= float(run["x"][-1]) + 1e-3:
                text_len = len(str(run["text"]))
                x_values = list(run["x"])
                insert_at = bisect_left(x_values, sub_x) if len(x_values) == text_len else text_len
                events.append((run_index, insert_at, sub))
                break

    by_run: dict[int, list[tuple[int, dict[str, object]]]] = {}
    for run_index, insert_at, sub in events:
        by_run.setdefault(run_index, []).append((insert_at, sub))

    rebuilt: list[ET.Element] = []
    for run_index, run in enumerate(primary):
        content = str(run["text"])
        cursor = 0
        for insert_at, sub in sorted(by_run.get(run_index, []), key=lambda item: item[0]):
            insert_at = min(max(insert_at, cursor), len(content))
            if insert_at > cursor:
                segment = ET.Element(SVG_TSPAN, {XML_SPACE: "preserve"})
                if run["style"]:
                    segment.set("style", str(run["style"]))
                segment.text = content[cursor:insert_at]
                rebuilt.append(segment)
            shifted = ET.Element(SVG_TSPAN, {XML_SPACE: "preserve"})
            if sub["style"]:
                shifted.set("style", str(sub["style"]))
            shifted.set("baseline-shift", "sub" if float(sub["y"]) > primary_y else "super")
            shifted.set("dy", "0")
            shifted.text = str(sub["text"])
            rebuilt.append(shifted)
            cursor = insert_at
        if cursor < len(content):
            segment = ET.Element(SVG_TSPAN, {XML_SPACE: "preserve"})
            if run["style"]:
                segment.set("style", str(run["style"]))
            segment.text = content[cursor:]
            rebuilt.append(segment)

    if not rebuilt:
        return False
    if text.attrib.get("x") is None and text.attrib.get("y") is None and primary[0]["x"]:
        rebuilt[0].set("x", str(primary[0]["x"][0]))
        rebuilt[0].set("y", str(primary_y))
    for child in list(text):
        if child.tag == SVG_TSPAN:
            text.remove(child)
    text.set(XML_SPACE, "preserve")
    for child in rebuilt:
        text.append(child)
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
            if not tspan.attrib.get("style") and text_style:
                tspan.set("style", text_style)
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
        first = tspans[0]
        first_x = _first_float(first.attrib.get("x"), 0.0)
        first_y = _first_float(first.attrib.get("y"), 0.0)
        first.set("x", str(origin[0] + first_x))
        first.set("y", str(origin[1] + first_y))
        for tspan in tspans[1:]:
            for attribute in POSITION_ATTRIBUTES:
                tspan.attrib.pop(attribute, None)
        for tspan in tspans:
            merged.append(tspan)
    if len(merged) == 0:
        return False
    for child in children:
        group.remove(child)
    group.append(merged)
    return True


def _reflow_text_elements(root: ET.Element) -> int:
    changed = 0
    for text in root.iter(SVG_TEXT):
        if _reflow_math_text(text):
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
    tree = ET.parse(path)
    root = tree.getroot()
    issues: list[str] = []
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
            if same_style and same_y and previous_text and current_text and len(previous_text) == 1 and len(current_text) == 1:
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
