"""Turn normalized Matplotlib output into one editable SVG group.

Only paint that actually crosses a clip boundary needs new geometry. Keep
ordinary strokes, marker references, text runs and their paint order intact.
"""
from functools import lru_cache
import re
import xml.etree.ElementTree as ET

from svg_text import SVG_NS, XLINK_NS, inspect_svg_text

SVG = "{%s}" % SVG_NS
HREF = "{%s}href" % XLINK_NS
_CLIP = re.compile(r"(?:^|[;{])\s*(?:clip-path|mask)\s*:", re.I)


def structure_issues(root):
    """Check the delivery contract independently of the exporter."""
    groups = list(root.iter(SVG + "g"))
    if len(groups) != 1 or groups[0] not in root:
        yield "expected exactly one top-level SVG group and no nested groups"
    if any(e.tag not in (SVG + "metadata", SVG + "defs", SVG + "style",
                         SVG + "title", SVG + "desc", SVG + "g", ET.Comment) for e in root):
        yield "artwork outside the figure group"
    ids = {e.get("id") for e in root.iter() if e.get("id")}
    for e in root.iter():
        if (e.tag in (SVG + "clipPath", SVG + "mask") or "clip-path" in e.attrib
                or "mask" in e.attrib or _CLIP.search(e.get("style", ""))
                or (e.tag == SVG + "style" and _CLIP.search(e.text or ""))):
            yield "SVG contains a clipping path or mask"
            break
        if e.tag == SVG + "use":
            href = e.get(HREF, e.get("href", ""))
            if not href.startswith("#") or href[1:] not in ids:
                yield f"unresolved SVG marker reference {href!r}"
                break


def _style(el):
    return {key.strip(): value.strip() for key, value in
            (item.split(":", 1) for item in el.get("style", "").split(";") if ":" in item)}


def _transform_path(path, transform):
    if not transform:
        return path
    from svg_layout import _transform
    return path.transform(*_transform(transform).to_values())


@lru_cache(maxsize=256)
def _path(d):
    import pathops
    from fontTools.svgLib.path import parse_path
    path = pathops.Path()
    parse_path(d, path.getPen())
    return path


@lru_cache(maxsize=256)
def _outline(d, width, cap, join, limit, dashes, offset):
    import pathops
    stroke = pathops.Path(_path(d))
    stroke.stroke(width, pathops.LineCap[cap.upper() + "_CAP"],
                  pathops.LineJoin[join.upper() + "_JOIN"], limit, dashes, offset)
    stroke.convertConicsToQuads(0.001)
    return stroke


def _paint(d, style):
    if style.get("fill") != "none":
        yield "fill", _path(d)
    if style.get("stroke", "none") != "none":
        dash = style.get("stroke-dasharray", "none")
        dashes = None if dash == "none" else tuple(map(float, re.split(r"[,\s]+", dash)))
        # Matplotlib's global SVG style sets butt caps and round joins.
        yield "stroke", _outline(
            d, float(style.get("stroke-width", 1)), style.get("stroke-linecap", "butt"),
            style.get("stroke-linejoin", "round"), float(style.get("stroke-miterlimit", 4)),
            dashes, float(style.get("stroke-dashoffset", 0)))


def _commands(path):
    # Absolute pairs also keep svg_layout's bounds checks valid.
    path.convertConicsToQuads(0.001)
    commands = {"MOVE": "M", "LINE": "L", "QUAD": "Q", "CUBIC": "C", "CLOSE": "Z"}
    parts = []
    for verb, points in path:
        coords = (f"{v:.6f}".rstrip("0").rstrip(".") for point in points for v in point)
        parts.append(commands[verb.name] + " ".join(coords))
    return " ".join(parts)


def _intersect(path, boundary):
    import pathops
    return pathops.op(path, boundary, pathops.PathOp.INTERSECTION)


def _boundary(clip, transform):
    if len(clip) != 1 or clip.get("clipPathUnits", "userSpaceOnUse") != "userSpaceOnUse":
        raise ValueError("Expected a single Matplotlib clip shape in user units")
    shape = clip[0]
    if shape.tag == SVG + "rect":
        x, y, w, h = (float(shape.get(k, 0)) for k in ("x", "y", "width", "height"))
        path = _path(f"M{x} {y} L{x+w} {y} L{x+w} {y+h} L{x} {y+h}Z")
        return _transform_path(path, transform), not transform
    if shape.tag == SVG + "path":
        return _transform_path(_path(shape.get("d")), transform), False
    raise ValueError("Unsupported Matplotlib clip shape")


def _inside(bounds, boundary):
    # Skia uses float32 and Matplotlib rounds coordinates to six decimals.
    x, y, right, bottom = bounds
    x0, y0, x1, y1 = boundary
    return x >= x0 - 1e-4 and y >= y0 - 1e-4 and right <= x1 + 1e-4 and bottom <= y1 + 1e-4


def _cut(el, clip, markers):
    boundary, rectangular = clip
    transform = el.get("transform", "")
    if el.tag == SVG + "text":
        from svg_layout import _label_boxes, _transform
        if rectangular and all(_inside(p.get_extents().extents, boundary.bounds)
                               for p in _label_boxes(el, _transform(transform))):
            return [el]
        raise ValueError("A clip cuts editable text. Move the label inside or use clip_on=False.")

    style = _style(el)
    source = el
    if el.tag == SVG + "use":
        source = markers[el.get(HREF, el.get("href"))]
        style.update(_style(source))
        x, y = float(el.get("x", 0)), float(el.get("y", 0))
    else:
        x = y = 0
    if source.tag != SVG + "path":
        raise ValueError(f"Unsupported clipped artist {source.tag}")
    paints = list(_paint(source.get("d"), style))
    if transform:
        paints = [(key, _transform_path(path.transform(translateX=x, translateY=y), transform))
                  for key, path in paints]
        x = y = 0
    left, top, right, bottom = boundary.bounds
    local = left - x, top - y, right - x, bottom - y
    if rectangular and all(_inside(path.bounds, local) for _, path in paints):
        return [el]

    # Intersect the fill and stroke ink separately. Stroking a cropped
    # polygon would draw a new line across its cut edge.
    if len(paints) == 2 and float(style.get("opacity", 1)) != 1:
        # Element opacity is applied *after* painting the opaque stroke. Do
        # not apply it twice where the stroke overlaps the original fill.
        import pathops
        inner = pathops.op(paints[0][1], paints[1][1], pathops.PathOp.DIFFERENCE)
        paints[0] = ("fill", inner)
    result = []
    for key, path in paints:
        if x or y:
            path = path.transform(translateX=x, translateY=y)
        visible = _intersect(path, boundary)
        if not len(visible):
            continue
        attrs = {"d": _commands(visible), "fill": style.get(key, "#000000")}
        if key == "stroke":
            attrs["data-stroke-width"] = style.get("stroke-width", "1")
        for prop in (key + "-opacity", "opacity"):
            if prop in style:
                attrs[prop.replace("stroke-", "fill-")] = style[prop]
        result.append(ET.Element(SVG + "path", attrs))
    return result


def flatten_svg(path):
    """Flatten a staged figure after svg_text has merged multiline labels."""
    from svg_layout import plot_roles
    parser = ET.XMLParser(target=ET.TreeBuilder(insert_comments=True))
    tree = ET.parse(path, parser=parser)
    root = tree.getroot()
    clips = {"url(#%s)" % e.get("id"): e for e in root.iter(SVG + "clipPath")}
    if clips:
        try:
            import pathops  # noqa: F401
        except ImportError as exc:
            raise ImportError("SVG clipping needs skia-pathops. Run python -m pip install skia-pathops") from exc
    markers = {"#" + e.get("id"): e for e in root.iter(SVG + "path") if e.get("id")}
    defs = ET.Element(SVG + "defs")
    group = ET.Element(SVG + "g", id="figure_1")
    header = []

    def visit(el, transform="", clip=None, furniture=False, data=False):
        if el.tag in (SVG + "metadata", SVG + "title", SVG + "desc"):
            header.append(el)
            return
        if el.tag == SVG + "defs":
            defs.extend(child for child in el if child.tag != SVG + "clipPath")
            return
        if el.tag == ET.Comment:
            group.append(el)  # Source for math-label verification.
            return
        furniture, data = plot_roles(el, furniture, data)
        transform = (transform + " " + el.get("transform", "")).strip()
        ref = el.attrib.pop("clip-path", None)
        if ref:
            if ref not in clips:
                raise ValueError(f"Missing clip definition {ref!r}")
            shape, rect = _boundary(clips[ref], transform)
            clip = (shape, rect) if clip is None else (_intersect(clip[0], shape), False)
        if el.tag == SVG + "g":
            if set(el.attrib) - {"id", "transform"}:
                raise ValueError(f"Unsupported SVG group attributes: {el.attrib}")
            for child in el:
                visit(child, transform, clip, furniture, data)
            return
        if transform:
            el.set("transform", transform)
        for item in _cut(el, clip, markers) if clip is not None else [el]:
            if item.tag != SVG + "text" and (furniture or not (data or clip)):
                item.set("data-role", "furniture" if furniture else "decoration")
            group.append(item)

    for child in root:
        visit(child)
    # A marker may only have occurred outside the plot or at a cut edge.
    used = {e.get(HREF, e.get("href")) for e in group.iter(SVG + "use")}
    defs[:] = [e for e in defs if e.tag != SVG + "path" or "#" + e.get("id", "") in used]
    root[:] = [*header, defs, group]
    for container in (defs, group):
        container.text = "\n  "
        for child in container:
            child.tail = "\n  "
        if len(container):
            container[-1].tail = "\n "
        container.tail = "\n"
    issues = list(structure_issues(root))
    if issues:
        raise ValueError("; ".join(issues))
    tree.write(path, encoding="utf-8", xml_declaration=True)
    issues = inspect_svg_text(path)
    if issues:
        raise ValueError("; ".join(issues))
