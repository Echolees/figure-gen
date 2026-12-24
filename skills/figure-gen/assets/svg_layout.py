"""Geometry checks for figure-gen's Matplotlib SVG output."""
from functools import lru_cache
import re
import xml.etree.ElementTree as ET

import numpy as np
from matplotlib.backends.backend_agg import RendererAgg
from matplotlib.font_manager import FontProperties
from matplotlib.path import Path
from matplotlib.textpath import TextToPath
from matplotlib.transforms import Affine2D, Bbox


_STYLE_SIZE = re.compile(r"([\d.]+)(?:px|pt)\b")
_TRANSFORM = re.compile(r"(\w+)\(([^)]*)\)")
_NUMBER = re.compile(r"[-+]?(?:\d*\.?\d+)(?:[eE][-+]?\d+)?")


def _transform(spec):
    transform = Affine2D()
    for op, raw in reversed(_TRANSFORM.findall(spec)):
        v = [float(t) for t in _NUMBER.findall(raw)]
        if op == "translate":
            transform.translate(v[0], v[1] if len(v) > 1 else 0)
        elif op == "rotate":
            x, y = v[1:] if len(v) > 1 else (0, 0)
            transform.rotate_deg_around(x, y, v[0])
        elif op == "scale":
            transform.scale(*v)
        elif op == "matrix":
            transform = transform + Affine2D.from_values(*v)
        else:
            raise ValueError(f"Unsupported SVG transform {op}")
    return transform


@lru_cache(maxsize=2048)
def _metrics(text, size, italic):
    prop = FontProperties(family="Arial", size=size, style="italic" if italic else "normal")
    return TextToPath().get_text_width_height_descent(text, prop, ismath=False)


def _label_boxes(element, transform):
    """Measure each run in its own coordinate system, including rotated labels."""
    x = float(element.get("x", 0))
    y = float(element.get("y", 0))
    for run in (list(element) or [element]):
        text = run.text or ""
        style = element.get("style", "") + ";" + run.get("style", "")
        sizes = _STYLE_SIZE.findall(style)
        size = float(sizes[-1] if sizes else run.get("font-size", "8").rstrip("ptx"))
        width, height, descent = _metrics(text, size, "italic" in style)
        x = float(run.get("x", x)) + float(run.get("dx", 0))
        y = float(run.get("y", y)) + float(run.get("dy", 0))
        anchor = re.search(r"text-anchor:\s*(\w+)", style)
        align = anchor[1] if anchor else run.get("text-anchor", element.get("text-anchor", "start"))
        x0 = x - {"middle": 0.5, "end": 1}.get(align, 0) * width
        if text.strip() and height > 0:
            box = Bbox.from_bounds(x0, y + descent - height, width, height)
            yield transform.transform_path(Path.unit_rectangle().transformed(
                Affine2D().scale(box.width, box.height).translate(box.x0, box.y0)))
        x += width


def plot_roles(el, furniture=False, data=False):
    """Classify Matplotlib artists before their grouping information is removed."""
    group = el.get("id", "")
    furniture = furniture or group.startswith(("matplotlib.axis_", "legend_", "figure_gen_key_"))
    data = data or group.startswith(("line2d_", "PathCollection_", "QuadMesh_", "PolyCollection_"))
    return furniture, data


def inspect_layout(svg):
    """Inspect text ink, label collisions and visible plot geometry, excluding furniture."""
    root = ET.parse(svg).getroot()
    x0, y0, width, height = map(float, root.get("viewBox", "").replace(",", " ").split())
    canvas = Bbox.from_bounds(x0, y0, width, height)
    clips = {}
    for clip in root.findall(".//{*}clipPath"):
        rect = clip.find("{*}rect")
        if rect is not None:
            clips["url(#" + clip.get("id") + ")"] = Bbox.from_bounds(
                *[float(rect.get(k, 0)) for k in ("x", "y", "width", "height")])
    issues = []
    labels = []
    marks = 0
    is_mpl = any(e.get("id", "").startswith("axes_") for e in root.iter())
    identity = Affine2D()

    def check_bounds(box, what):
        if (box.x0 < canvas.x0 - 0.4 or box.x1 > canvas.x1 + 0.4
                or box.y0 < canvas.y0 - 0.4 or box.y1 > canvas.y1 + 0.4):
            issues.append(f"{what} outside canvas")

    def visit(el, transform, clip=None, furniture=False, data=False):
        nonlocal marks
        tag = el.tag.split("}")[-1]
        if tag in ("defs", "clipPath", "metadata", "style"):
            return
        style = el.get("style", "")
        if el.get("display") == "none" or re.search(r"display:\s*none|(?:^|;)\s*opacity:\s*0(?:\.0*)?(?:;|$)", style):
            return
        furniture, data = plot_roles(el, furniture, data)
        furniture = furniture or el.get("data-role") == "furniture"
        if el.get("transform"):
            transform = _transform(el.get("transform")) + transform
        clip = clips.get(el.get("clip-path"), clip)
        if tag == "text":
            label = "".join(el.itertext()).strip()
            for polygon in _label_boxes(el, transform):
                box = polygon.get_extents()
                check_bounds(box, repr(label))
                for other, bounds, shape, previous in labels:
                    if other is el or not bounds.overlaps(box):
                        continue
                    if polygon.intersects_path(shape, filled=True):
                        issues.append(f"overlapping labels {previous!r} / {label!r}")
                labels.append((el, box, polygon, label))
            return
        if not furniture and tag in ("path", "rect", "circle", "use", "line", "polygon", "polyline"):
            if tag == "use":
                x, y = float(el.get("x", 0)), float(el.get("y", 0))
                box = Bbox.from_bounds(x, y, 0, 0)
            elif tag == "rect":
                box = Bbox.from_bounds(*[float(el.get(k, 0)) for k in ("x", "y", "width", "height")])
            elif tag == "circle":
                r = float(el.get("r", 0))
                box = Bbox.from_bounds(float(el.get("cx", 0))-r, float(el.get("cy", 0))-r, 2*r, 2*r)
            elif tag == "line":
                box = Bbox.from_extents(*[float(el.get(k, 0)) for k in ("x1", "y1", "x2", "y2")])
            else:
                # Matplotlib exports absolute coordinate pairs for M/L/Q/C paths.
                values = _NUMBER.findall(el.get("d", el.get("points", "")))
                if len(values) < 4 or len(values) % 2:
                    return
                points = np.array(values, dtype=float).reshape(-1, 2)
                box = Bbox.from_extents(*points.min(axis=0), *points.max(axis=0))
            if transform is not identity:
                box = transform.transform_bbox(box)
            if clip is not None:
                box = Bbox.intersection(box, clip)
                if box is None:
                    return
            check_bounds(box, tag)
            if (el.get("data-role") != "decoration" and (clip is not None or data or not is_mpl)
                    and canvas.overlaps(box)):
                marks += 1
        for node in el:
            visit(node, transform, clip, furniture, data)

    visit(root, identity)
    if not marks:
        issues.append("no visible data marks (axes, ticks and legend excluded)")
    return issues


def inspect_legends(fig):
    """Render only plotted marks into an alpha mask and test legend footprints."""
    legends = [leg for ax in fig.axes if (leg := ax.get_legend()) is not None]
    legends.extend(fig.legends)
    if not legends:
        return []
    fig.canvas.draw()
    renderer = RendererAgg(int(fig.bbox.width), int(fig.bbox.height), fig.dpi)
    for ax in fig.axes:
        for artist in [*ax.lines, *ax.collections, *ax.patches]:
            if artist.get_visible():
                artist.draw(renderer)
    alpha = np.asarray(renderer.buffer_rgba())[::-1, :, 3]
    issues = []
    for legend in legends:
        if not legend.get_visible():
            continue
        box = legend.get_window_extent(fig.canvas.get_renderer())
        x0, y0 = max(0, int(np.ceil(box.x0))), max(0, int(np.ceil(box.y0)))
        if np.any(alpha[y0:int(box.y1), x0:int(box.x1)] > 32):
            issues.append("legend covers plotted marks")
        for ax in fig.axes:
            if any(t.get_visible() and t.get_text() and box.overlaps(t.get_window_extent())
                   for t in ax.texts):
                issues.append("legend overlaps an annotation")
    return issues
