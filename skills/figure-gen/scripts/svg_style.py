#!/usr/bin/env python
"""Check and fix SVG figures against the house SVG spec.

Rules enforced
--------------
* canvas: <svg> carries width/height with units plus a viewBox, so the physical
  size is unambiguous (user units are converted to pt through the viewBox ratio)
* every stroke (axis, tick, bar edge, error bar, dashed rule, marker edge,
  legend frame) is pure black and 0.5 pt by default
* text is pure black at 8 pt (ticks, legend, notes, value labels) or 10 pt (axis titles,
  key annotations)
* font family is the Arial stack
* no embedded raster images, filters or opacity for final artwork

Usage
-----
    python svg_style.py check figure.svg [--json report.json]
    python svg_style.py fix   figure.svg [--out figure.fixed.svg]

Exit code: 0 = clean, 1 = issues found (check) / nothing to fix.
"""

from __future__ import print_function

import argparse
import json
import os
import re
import sys
import xml.etree.ElementTree as ET

SVG_NS = "http://www.w3.org/2000/svg"
XLINK_NS = "http://www.w3.org/1999/xlink"
ET.register_namespace("", SVG_NS)
ET.register_namespace("xlink", XLINK_NS)

INK = "#000000"
STROKE_PT = 0.5            # primary stroke width (also the `fix` target)
STROKES_PT = (0.5,)        # allowed stroke widths, e.g. (0.25, 0.5) for scatter figures
FONT_SIZES_PT = (8.0, 10.0)
ALLOW_OPACITY = False
FONT_STACK = "Arial"   # single family: Illustrator chokes on fallback chains
UNIT_TO_PT = {"pt": 1.0, "mm": 72.0 / 25.4, "cm": 72.0 / 2.54,
              "in": 72.0, "px": 0.75, "": 0.75, None: 0.75}
LENGTH_RE = re.compile(r"^\s*([-+]?[0-9]*\.?[0-9]+(?:[eE][-+]?[0-9]+)?)\s*([a-z%]*)\s*$")
RULE_RE = re.compile(r"([^{}]+)\{([^{}]*)\}")
DECL_RE = re.compile(r"\s*([-a-zA-Z]+)\s*:\s*([^;]+)")


def local(tag):
    return tag.split("}", 1)[1] if "}" in tag else tag


def style_dict(style_text):
    out = {}
    for name, value in DECL_RE.findall(style_text or ""):
        out[name.strip().lower()] = value.strip()
    return out


def is_black(colour):
    value = re.sub(r"\s+", "", colour.lower())
    return value in ("black", "#000", INK, "rgb(0,0,0)", "rgb(0%,0%,0%)")


def needs_black_stroke(el, stroke, state):
    # When a heatmap covers rendering seams with its cell fill, there is no
    # separately visible outline to recolour.
    fill = (state.get("fill") or "black").strip().lower()
    seam_cover = local(el.tag) == "path" and state.get("quadmesh") and stroke == fill
    return not is_black(stroke) and not seam_cover


def as_float(value):
    try:
        return float(str(value).strip().rstrip("%")) / (100.0 if str(value).strip().endswith("%") else 1.0)
    except (TypeError, ValueError):
        return None


def uses_partial_opacity(el):
    """True when the element paints with opacity < 1 (alpha on fill or stroke)."""
    style = style_dict(el.get("style"))
    for key in ("opacity", "fill-opacity", "stroke-opacity"):
        value = style.get(key, el.get(key))
        num = as_float(value) if value is not None else None
        if num is not None and 0.0001 < num < 0.9999:
            return True
    return False


def parse_length(value):
    """Return (number, unit) or (None, None)."""
    if value is None:
        return None, None
    m = LENGTH_RE.match(str(value))
    if not m:
        return None, None
    return float(m.group(1)), m.group(2).lower()


def length_to_pt(value, default_unit="pt"):
    num, unit = parse_length(value)
    if num is None:
        return None
    if unit == "" and default_unit == "user":
        return num  # caller handles user units itself
    return num * UNIT_TO_PT.get(unit if unit else default_unit, 1.0)


class Canvas(object):
    def __init__(self, root):
        self.w_attr = root.get("width")
        self.h_attr = root.get("height")
        self.viewbox = root.get("viewBox") or root.get("viewbox")
        self.w_pt = length_to_pt(self.w_attr, default_unit="px")
        self.h_pt = length_to_pt(self.h_attr, default_unit="px")
        self.vb_w = self.vb_h = None
        if self.viewbox:
            parts = re.split(r"[,\s]+", self.viewbox.strip())
            if len(parts) == 4:
                try:
                    self.vb_w = float(parts[2])
                    self.vb_h = float(parts[3])
                except ValueError:
                    pass
        self.notes = []
        if self.w_pt is None or self.h_pt is None:
            self.notes.append("width/height missing or unparsable -> physical size undefined")
        if self.vb_w is None:
            self.notes.append("viewBox missing -> user-unit scale undefined")
        if self.w_pt and self.vb_w:
            self.units_per_pt = self.vb_w / self.w_pt
        else:
            self.units_per_pt = 1.0
        if self.w_pt and self.vb_w and abs(self.units_per_pt - 1.0) > 1e-6:
            self.notes.append(
                "1 user unit = %.4f pt (viewBox %g / width %.3f pt)"
                % (1.0 / self.units_per_pt, self.vb_w, self.w_pt))

    @property
    def mm(self):
        if not self.w_pt:
            return None, None
        return self.w_pt / 72.0 * 25.4, self.h_pt / 72.0 * 25.4

    def user(self, pt):
        return pt * self.units_per_pt


def collect_css(root):
    rules = []
    for el in root.iter():
        if local(el.tag) == "style" and el.text:
            for selector, body in RULE_RE.findall(el.text):
                decls = style_dict(body)
                for sel in selector.split(","):
                    sel = sel.strip()
                    if sel:
                        rules.append((sel, decls))
    return rules


def rule_matches(sel, el):
    if sel == "*":
        return True
    classes = (el.get("class") or "").split()
    if sel.startswith("."):
        return sel[1:] in classes
    if sel.startswith("#"):
        return (el.get("id") or "") == sel[1:]
    return local(el.tag) == sel.lower()


def parse_font_shorthand(value):
    """matplotlib writes style='font: 10px 'Arial', 'Helvetica''"""
    out = {}
    tokens = [t for t in re.split(r"\s+", value.strip()) if t]
    size_idx = None
    for i, tok in enumerate(tokens):
        t = tok.strip(",")
        m = re.match(r"^([-+]?[0-9]*\.?[0-9]+)(px|pt|mm|cm|in)?$", t)
        if not m:
            continue
        num = float(m.group(1))
        unit = m.group(2) or ""
        if not unit and num in (100, 200, 300, 400, 500, 600, 700, 800, 900):
            continue                      # CSS font-weight, not a size
        size_idx = i
        out["font-size"] = m.group(0)
        break
    head = " ".join(tokens[size_idx + 1:]) if size_idx is not None else value
    head = head.split("/", 1)[-1] if "/" in head else head
    families = [f.strip(" '\"") for f in head.split(",")]
    families = [f for f in families if f and f.lower() not in ("normal", "italic", "bold")]
    if families:
        out["font-family"] = ", ".join(families)
    return out


INHERITED_KEYS = ("stroke", "stroke-width", "stroke-opacity", "font-size",
                  "font-family", "fill")
GRAPHIC_TAGS = ("path", "line", "rect", "circle", "ellipse", "polygon", "polyline",
                "use", "text")


def walk(root, css):
    """Yield (element, parent_state) in document order."""
    stack = [(root, {})]
    while stack:
        el, inherited = stack.pop()
        state = dict(inherited)
        if (el.get("id") or "").startswith("QuadMesh_"):
            state["quadmesh"] = True
        for sel, decls in css:
            if rule_matches(sel, el):
                state.update(decls)
        for name, value in el.attrib.items():
            if local(name) in INHERITED_KEYS:
                state[local(name)] = value
        inline = style_dict(el.get("style"))
        shorthand = parse_font_shorthand(inline["font"]) if "font" in inline else {}
        inline.update(shorthand)
        state.update(inline)
        yield el, state
        for child in list(el):
            stack.append((child, state))


def to_pt(value, canvas, prop):
    """Value of stroke-width / font-size expressed in pt."""
    num, unit = parse_length(value)
    if num is None:
        return None
    if unit in ("", "px"):
        return num / canvas.units_per_pt
    return num * UNIT_TO_PT.get(unit, 1.0)


def audit(path):
    tree = ET.parse(path)
    root = tree.getroot()
    canvas = Canvas(root)
    css = collect_css(root)

    stroke_hist, font_hist, families = {}, {}, {}
    script_hist = {}
    rasters, filters, opacities, n_text, n_stroked = 0, 0, 0, 0, 0
    stroked_without_width = 0
    non_black_strokes = non_black_text = 0
    text_without_size = 0
    for el, state in walk(root, css):
        tag = local(el.tag)
        if tag == "image":
            rasters += 1
        if "filter" in el.attrib:
            filters += 1
        if uses_partial_opacity(el):
            opacities += 1
        stroke = (state.get("stroke") or "").strip().lower()
        sw = state.get("stroke-width")
        opacity = state.get("stroke-opacity")
        try:
            stroke_hidden = opacity is not None and float(str(opacity).strip()) <= 0
        except ValueError:
            stroke_hidden = False
        if (tag in GRAPHIC_TAGS and stroke and stroke not in ("none", "transparent")
                and not stroke_hidden):
            non_black_strokes += needs_black_stroke(el, stroke, state)
            if sw is None:
                # SVG initial value of stroke-width is 1 user unit
                pt = 1.0 / canvas.units_per_pt
                stroked_without_width += 1
            else:
                pt = to_pt(sw, canvas, "stroke-width")
            if pt is not None:
                stroke_hist[round(pt, 4)] = stroke_hist.get(round(pt, 4), 0) + 1
                n_stroked += 1
        if tag in ("text", "tspan"):
            content = "".join(el.itertext()).strip()
            own = dict(style_dict(el.get("style")))
            if tag == "text":
                n_text += 1
            if not content:
                continue
            # The SVG default fill for a label is black.
            non_black_text += not is_black(state.get("fill") or "black")
            # matplotlib puts the size on <tspan> runs of a mathtext label
            declared = own.get("font-size") or el.get("font-size")
            if declared is None and own.get("font"):
                declared = parse_font_shorthand(own["font"]).get("font-size")
            if declared is None:
                declared = state.get("font-size")
            script_run = (tag == "tspan" and
                          (el.get("dy") is not None or el.get("y") is not None
                           or "baseline-shift" in own))
            if declared is not None:
                pt = to_pt(declared, canvas, "font-size")
                if pt is not None:
                    bucket = script_hist if script_run else font_hist
                    bucket[round(pt, 4)] = bucket.get(round(pt, 4), 0) + 1
            elif tag == "text" and not any(
                    (style_dict(c.get("style")).get("font-size")
                     or style_dict(c.get("style")).get("font")
                     or c.get("font-size"))
                    for c in el.iter() if local(c.tag) == "tspan"):
                text_without_size += 1
            fam = own.get("font-family")
            if not fam and own.get("font"):
                fam = parse_font_shorthand(own["font"]).get("font-family")
            if not fam:
                fam = state.get("font-family")
            if fam:
                families[fam] = families.get(fam, 0) + 1

    issues = []

    def issue(severity, code, message):
        issues.append({"severity": severity, "code": code, "message": message})

    for note in canvas.notes:
        issue("error" if "undefined" in note else "warn", "canvas", note)
    if not canvas.viewbox:
        issue("error", "canvas", "no viewBox: the user-unit scale cannot be derived")
    if raster := rasters:
        issue("error", "raster", "%d embedded <image> element(s); final artwork must stay vector" % raster)
    if filters:
        issue("error", "filter", "%d element(s) use SVG filters (flattening risk in journals)" % filters)
    if opacities:
        if ALLOW_OPACITY:
            issue("info", "opacity",
                  "%d element(s) use opacity (allowed: dense scatter / overplotting)" % opacities)
        else:
            issue("warn", "opacity",
                  "%d element(s) use opacity; prefer a pre-mixed opaque colour "
                  "(use --allow-opacity for dense scatter plots)" % opacities)
    if not n_text:
        issue("warn", "text", "no <text> elements: all lettering is outlined "
                              "(keep an editable copy for corrections)")
    if stroked_without_width:
        issue("error", "stroke-width",
              "%d stroked element(s) have no stroke-width -> SVG default 1 user unit" %
              stroked_without_width)
    if non_black_strokes:
        issue("error", "stroke-colour", f"{non_black_strokes} visible strokes are not {INK}")
    if non_black_text:
        issue("error", "text-colour", f"{non_black_text} text objects or runs are not {INK}")
    if text_without_size:
        issue("warn", "font-size",
              "%d <text> element(s) have no font-size (inherits an undefined default)" %
              text_without_size)
    bad_strokes = sorted(k for k in stroke_hist
                         if all(abs(k - v) > 1e-6 for v in STROKES_PT))
    if bad_strokes:
        issue("error", "stroke-width",
               "strokes outside %s pt: " % "/".join("%g" % v for v in STROKES_PT)
               + ", ".join("%.3f pt (x%d)" % (k, stroke_hist[k]) for k in bad_strokes))
    bad_fonts = sorted(k for k in font_hist if all(abs(k - f) > 1e-6 for f in FONT_SIZES_PT))
    if bad_fonts:
        issue("error", "font-size",
              "text sizes outside {8, 10} pt: " + ", ".join("%.3f pt (x%d)" % (k, font_hist[k]) for k in bad_fonts))
    for fam in families:
        if "arial" not in fam.lower():
            issue("error", "font-family", "font family is not the Arial stack: %s" % fam)

    report = {
        "file": os.path.abspath(path),
        "canvas": {
            "width": canvas.w_attr,
            "height": canvas.h_attr,
            "viewBox": canvas.viewbox,
            "width_mm": None if canvas.mm[0] is None else round(canvas.mm[0], 3),
            "height_mm": None if canvas.mm[1] is None else round(canvas.mm[1], 3),
            "user_unit_pt": round(1.0 / canvas.units_per_pt, 5),
        },
        "strokes_pt": {"%.4f" % k: v for k, v in sorted(stroke_hist.items())},
        "fonts_pt": {"%.4f" % k: v for k, v in sorted(font_hist.items())},
        "script_fonts_pt": {"%.4f" % k: v for k, v in sorted(script_hist.items())},
        "font_families": families,
        "counts": {"text_elements": n_text, "stroked_elements": n_stroked,
                   "raster_images": rasters, "filters": filters, "opacity": opacities},
        "issues": issues,
        "ok": not any(i["severity"] == "error" for i in issues),
    }
    return tree, root, canvas, report


def set_prop(el, prop, value):
    """Set a property either as attribute or inside the inline style string."""
    style = style_dict(el.get("style"))
    if prop in style or "font" in style or el.get("style"):
        style[prop] = value
        if prop in ("font-size", "font-family") and "font" in style:
            del style["font"]
        el.set("style", "; ".join("%s: %s" % (k, v) for k, v in style.items()))
    else:
        el.set(prop, value)


def nearest_font(pt):
    return min(FONT_SIZES_PT, key=lambda f: abs(f - pt))


def fix(path, out_path):
    tree, root, canvas, report = audit(path)
    if canvas.w_pt is None or canvas.vb_w is None:
        raise SystemExit("cannot fix: canvas width/height/viewBox missing")
    css = collect_css(root)
    changes = {"stroke-width": 0, "font-size": 0, "font-family": 0, "linecap-join": 0,
               "stroke-colour": 0, "text-colour": 0}

    # --- pass 1: rewrite off-spec values that live in CSS <style> rules ---------
    for el in root.iter():
        if local(el.tag) != "style" or not el.text:
            continue
        def _css_fix(match):
            prop = match.group(1)
            value = match.group(2).strip()
            canvas_unit = style_dict("x:" + value).get("x", value)
            if prop == "stroke-width":
                pt = to_pt(canvas_unit, canvas, prop)
                if pt is not None and abs(pt - STROKE_PT) > 1e-6:
                    changes["stroke-width"] += 1
                    return "%s:%s" % (prop, "%.4g" % canvas.user(STROKE_PT))
            elif prop == "font-size":
                pt = to_pt(canvas_unit, canvas, prop)
                if pt is not None and all(abs(pt - f) > 1e-6 for f in FONT_SIZES_PT):
                    changes["font-size"] += 1
                    return "%s:%s" % (prop, "%.4g" % canvas.user(nearest_font(pt)))
            elif prop == "font-family":
                if "arial" not in value.lower():
                    changes["font-family"] += 1
                    return "%s:%s" % (prop, FONT_STACK)
            return match.group(0)

        el.text = re.sub(r"(stroke-width|font-size|font-family)\s*:\s*([^;}]+)", _css_fix, el.text)

    css = collect_css(root)   # refresh after the rewrite pass
    for el, state in walk(root, css):
        tag = local(el.tag)
        if tag in ("style", "metadata"):
            continue
        inline = style_dict(el.get("style"))

        # --- text: size/family may live in the `font` shorthand, an attribute or CSS ---
        if tag in ("text", "tspan"):
            shorthand = inline.get("font")
            if shorthand:
                sh = parse_font_shorthand(shorthand)
                size_value = sh.get("font-size")
                fam = sh.get("font-family") or ""
            else:
                size_value = inline.get("font-size") or el.get("font-size") or state.get("font-size")
                fam = (inline.get("font-family") or el.get("font-family")
                       or state.get("font-family") or "")
            fs = to_pt(size_value, canvas, "font-size") if size_value else None
            script_run = (tag == "tspan" and
                          (el.get("dy") is not None or el.get("y") is not None
                           or "baseline-shift" in inline))
            if script_run and fs:
                base = nearest_font(fs / 0.7)
                target = base * 0.7
                on_spec_size = abs(fs - target) < 1e-6
            else:
                on_spec_size = fs is not None and any(abs(fs - f) < 1e-6 for f in FONT_SIZES_PT)
                target = fs if on_spec_size else (nearest_font(fs) if fs else None)
            bad_family = "arial" not in fam.lower()
            if target is not None and not on_spec_size:
                if shorthand:
                    inline["font"] = "%gpx %s" % (canvas.user(target), FONT_STACK)
                else:
                    inline["font-size"] = "%gpx" % canvas.user(target)
                el.set("style", "; ".join("%s: %s" % (k, v) for k, v in inline.items()))
                changes["font-size"] += 1
            if not is_black(state.get("fill") or "black"):
                inline["fill"] = INK
                el.set("style", "; ".join("%s: %s" % (k, v) for k, v in inline.items()))
                changes["text-colour"] += 1
            if bad_family:
                inline["font-family"] = FONT_STACK
                el.set("style", "; ".join("%s: %s" % (k, v) for k, v in inline.items()))
                changes["font-family"] += 1
            continue

        props = dict(inline)
        for name, value in el.attrib.items():
            if local(name) in ("stroke-width", "font-size", "font-family"):
                props.setdefault(local(name), value)
        if "font" in inline:
            props.pop("font", None)

        stroke = (state.get("stroke") or "").strip().lower()
        opacity = state.get("stroke-opacity")
        try:
            stroke_hidden = opacity is not None and float(str(opacity).strip()) <= 0
        except ValueError:
            stroke_hidden = False
        if (tag in GRAPHIC_TAGS and stroke and stroke not in ("none", "transparent")
                and not stroke_hidden):
            if needs_black_stroke(el, stroke, state):
                inline["stroke"] = INK
                el.set("style", "; ".join("%s: %s" % (k, v) for k, v in inline.items()))
                changes["stroke-colour"] += 1
            current = props.get("stroke-width")
            pt = 1.0 / canvas.units_per_pt if current is None else to_pt(current, canvas, "stroke-width")
            if pt is not None and abs(pt - STROKE_PT) > 1e-6:
                set_prop(el, "stroke-width", "%.4g" % canvas.user(STROKE_PT))
                changes["stroke-width"] += 1
        if props.get("font-size") is not None:
            pt = to_pt(props["font-size"], canvas, "font-size")
            if pt is not None and all(abs(pt - f) > 1e-6 for f in FONT_SIZES_PT):
                set_prop(el, "font-size", "%.4g" % canvas.user(nearest_font(pt)))
                changes["font-size"] += 1
        fam = props.get("font-family")
        if fam and "arial" not in fam.lower():
            set_prop(el, "font-family", FONT_STACK)
            changes["font-family"] += 1

    # global stroke-linecap / linejoin inside the existing <style> block
    for el in root.iter():
        if local(el.tag) == "style" and el.text:
            new = el.text
            if "stroke-linejoin" in new:
                new = re.sub(r"stroke-linejoin\s*:\s*[a-z]+", "stroke-linejoin: miter", new)
                changes["linecap-join"] += 1
            if "stroke-linecap" in new:
                new = re.sub(r"stroke-linecap\s*:\s*[a-z]+", "stroke-linecap: butt", new)
            el.text = new

    if canvas.w_pt is None:
        pass
    elif not canvas.viewbox:
        root.set("viewBox", "0 0 %g %g" % (canvas.w_pt, canvas.h_pt))

    tree.write(out_path, encoding="utf-8", xml_declaration=True)
    return report, changes, out_path


def print_report(report):
    c = report["canvas"]
    print("file           : %s" % report["file"])
    print("canvas         : %s x %s  viewBox=%s  (%.3f x %.3f mm, 1 unit = %s pt)"
          % (c["width"], c["height"], c["viewBox"], c["width_mm"] or -1, c["height_mm"] or -1,
             c["user_unit_pt"]))
    print("strokes (pt)   : %s" % (report["strokes_pt"] or "none"))
    print("fonts (pt)     : %s" % (report["fonts_pt"] or "none"))
    print("script fonts   : %s" % (report.get("script_fonts_pt") or "none"))
    print("font families  : %s" % (report["font_families"] or "none"))
    print("counts         : %s" % report["counts"])
    if report["issues"]:
        print("issues         :")
        for i in report["issues"]:
            print("  [%-5s] %-13s %s" % (i["severity"], i["code"], i["message"]))
    else:
        print("issues         : none")
    print("result         : %s" % ("OK" if report["ok"] else "NEEDS FIX"))


def main(argv=None):
    global STROKE_PT, STROKES_PT, FONT_SIZES_PT, ALLOW_OPACITY
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    p_check = sub.add_parser("check", help="audit an SVG")
    p_check.add_argument("svg")
    p_check.add_argument("--json", dest="json_path")
    p_fix = sub.add_parser("fix", help="rewrite strokes/fonts to the house spec")
    p_fix.add_argument("svg")
    p_fix.add_argument("--out", dest="out_path")
    for parser in (p_check, p_fix):
        parser.add_argument("--stroke", default="0.5",
                            help="allowed stroke width(s) in pt, comma separated "
                                 "(default 0.5; use 0.25,0.5 for figures whose scatter "
                                 "markers carry 0.25 pt edges)")
        parser.add_argument("--font-sizes", dest="font_sizes", default="8,10",
                            help="allowed text sizes in pt, comma separated (default 8,10)")
        parser.add_argument("--allow-opacity", dest="allow_opacity", action="store_true",
                            help="treat opacity as an accepted choice (dense scatter markers)")
    args = ap.parse_args(argv)
    STROKES_PT = tuple(float(v) for v in str(args.stroke).split(",") if v.strip()) or (0.5,)
    STROKE_PT = STROKES_PT[0]
    FONT_SIZES_PT = tuple(float(v) for v in str(args.font_sizes).split(",") if v.strip())
    ALLOW_OPACITY = bool(args.allow_opacity)

    if args.cmd == "check":
        _, _, _, report = audit(args.svg)
        print_report(report)
        if args.json_path:
            with open(args.json_path, "w", encoding="utf-8") as fh:
                json.dump(report, fh, indent=2)
            print("json           : %s" % args.json_path)
        return 0 if report["ok"] else 1

    out_path = args.out_path or os.path.splitext(args.svg)[0] + ".fixed.svg"
    before, changes, written = fix(args.svg, out_path)
    _, _, _, after = audit(out_path)
    print("fixed %d stroke-width, %d font-size, %d font-family, %d linecap/join"
          % (changes["stroke-width"], changes["font-size"], changes["font-family"],
             changes["linecap-join"]))
    print("fixed %d stroke-colour, %d text-colour"
          % (changes["stroke-colour"], changes["text-colour"]))
    print("written        : %s" % written)
    print_report(after)
    return 0 if after["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
