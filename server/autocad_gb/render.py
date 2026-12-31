# -*- coding: utf-8 -*-
"""通用图纸渲染：spec(entities/dims) -> AutoCAD 模型空间 -> 命名样式固化 -> 保存。

dims 的 angle 单位=度（0=水平，90=竖直）。
spec 坐标约定：单位为「图面 mm」；meta.scale 为放大倍数分母（1:3 -> 3）。

1.0.1 关键变更：
- 每条标注自动写 TextOverride=图面长度×scale（实际值），不再依赖 DIMLFAC 是否落地；
- 建 100 长试标注断言 DIMLFAC 是否生效，结果回传 dim_scale_effective；
- hatch 前置校验（闭合/面积/在图框内），不合格跳过并返回 warnings；
"""
import math, os, time
from .acad import pt3
from . import gb
from win32com.client import VARIANT
import pythoncom

DIM_STYLE = "GB_DIMSTD"


def _r(fn, tries=30, delay=0.8):
    last = None
    for _ in range(tries):
        try:
            return fn()
        except Exception as e:
            last = e
            time.sleep(delay)
    raise last


def _fmt(v):
    s = "%.3f" % float(v)
    s = s.rstrip("0").rstrip(".")
    return s if s not in ("", "-0") else "0"


def _ensure_dimstyle(doc, name=DIM_STYLE, scale=1.0):
    try:
        ds = _r(lambda: doc.DimStyles.Add(name))
    except Exception:
        ds = _r(lambda: doc.DimStyles.Item(name))
    try:
        doc.ActiveDimStyle = ds
    except Exception:
        pass
    want = {"DIMLFAC": float(scale), "DIMDEC": 3, "DIMADEC": 3, "DIMTXT": 3.5,
            "DIMASZ": 3.0, "DIMEXE": 2.0, "DIMEXO": 0.0, "DIMGAP": 1.0,
            "DIMTAD": 1, "DIMTIH": 0, "DIMTOH": 0, "DIMSCALE": 1.0,
            "DIMASSOC": 2, "DIMZIN": 8, "DIMLWD": 25, "DIMLWE": 25}
    for k, v in want.items():
        try:
            _r(lambda k=k, v=v: doc.SetVariable(k, v))
        except Exception:
            pass
    try:
        doc.SetVariable("DIMTXSTY", "GB_TEXT")
    except Exception:
        pass
    return ds


def probe_dim_scale(doc, scale, style=DIM_STYLE, tries=3):
    """建 100 长试标注，断言 Measurement == 100*scale；返回 (ok, measurement, error)。"""
    ms = doc.ModelSpace
    meas = None
    err = None
    for attempt in range(tries):
        d = None
        try:
            time.sleep(0.4)
            d = ms.AddDimRotated(pt3((0, 0)), pt3((100, 0)), pt3((0, -25)), 0.0)
            try:
                d.StyleName = style
            except Exception:
                pass
            time.sleep(0.3)
            meas = float(d.Measurement)
        except Exception as e:
            err = "%s: %s" % (type(e).__name__, e)
            meas = None
        finally:
            try:
                if d is not None:
                    d.Delete()
            except Exception:
                pass
        if meas is not None and abs(meas - 100.0 * float(scale)) <= 0.02:
            return True, meas, err
        _ensure_dimstyle(doc, style, scale)
        try:
            doc.SendCommand("_-DIMSTYLE\r_S\r%s\r_Y\r" % style)
            time.sleep(2)
        except Exception:
            pass
    return False, meas, err


def setup(doc, sheet="A3", scale=1.0, landscape=True):
    gb.setup_drawing(doc, sheet, landscape)
    _ensure_dimstyle(doc, DIM_STYLE, scale)
    ok, meas, perr = probe_dim_scale(doc, scale)
    try:
        for i in range(doc.Layers.Count):
            doc.Layers.Item(i).color = 7
    except Exception:
        pass
    return {"dim_scale_effective": bool(ok), "probe_measurement": meas, "probe_error": perr, "dim_style": DIM_STYLE}


def _pt(p):
    return pt3((float(p[0]), float(p[1])))


def _dist(p1, p2):
    return math.hypot(float(p2[0]) - float(p1[0]), float(p2[1]) - float(p1[1]))


def _poly_area(poly):
    s = 0.0
    n = len(poly)
    for i in range(n):
        x1, y1 = float(poly[i][0]), float(poly[i][1])
        x2, y2 = float(poly[(i + 1) % n][0]), float(poly[(i + 1) % n][1])
        s += x1 * y2 - x2 * y1
    return s / 2.0


def _check_hatch(loops, frame):
    if not loops:
        return False, "no_loops"
    for poly in loops:
        if len(poly) < 3:
            return False, "loop_lt_3_points"
        if _dist(poly[0], poly[-1]) > 0.01:
            return False, "loop_not_closed"
        if abs(_poly_area(poly)) < 1e-6:
            return False, "zero_area"
        if frame:
            fx0, fy0, fx1, fy1 = frame
            for p in poly:
                if not (fx0 - 0.5 <= float(p[0]) <= fx1 + 0.5 and fy0 - 0.5 <= float(p[1]) <= fy1 + 0.5):
                    return False, "outside_frame"
    return True, None


def draw_entities(ms, entities, frame=None, warnings=None, stats=None):
    n = 0
    warnings = warnings if warnings is not None else []
    for e in entities or []:
        t = (e.get("type") or "").lower()
        layer = e.get("layer")
        if t == "line":
            ob = ms.AddLine(_pt(e["p1"]), _pt(e["p2"]))
        elif t == "circle":
            ob = ms.AddCircle(_pt(e["c"]), float(e["r"]))
        elif t == "arc":
            ob = ms.AddArc(_pt(e["c"]), float(e["r"]), float(e.get("a1", 0)), float(e.get("a2", 360)))
        elif t == "polyline":
            flat = []
            for p in e["points"]:
                flat += [float(p[0]), float(p[1])]
            ob = ms.AddLightWeightPolyline(VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, tuple(flat)))
            ob.Closed = bool(e.get("closed", False))
        elif t == "solid":
            pts = e["points"]
            ob = ms.AddSolid(_pt(pts[0]), _pt(pts[1]), _pt(pts[2]), _pt(pts[3] if len(pts) > 3 else pts[2]))
        elif t == "text":
            ob = ms.AddText(str(e.get("text", "")), _pt(e["p"]), float(e.get("h", 3.5)))
            try:
                ob.StyleName = e.get("style", "GB_TEXT")
            except Exception:
                pass
        elif t == "mtext":
            ob = ms.AddMText(_pt(e["p"]), float(e.get("w", 100.0)), str(e.get("text", "")))
            try:
                ob.Height = float(e.get("h", 3.5))
            except Exception:
                pass
        elif t == "hatch":
            ok, why = _check_hatch(e.get("loops"), frame)
            if not ok:
                warnings.append({"type": "hatch_skipped", "reason": why, "pattern": e.get("pattern", "ANSI31")})
                continue
            ob = ms.AddHatch(0, e.get("pattern", "ANSI31"), True)
            try:
                ob.PatternScale = float(e.get("scale", 1.0))
            except Exception:
                pass
            bnd = []
            for poly in e.get("loops", []):
                flat = []
                for p in poly:
                    flat += [float(p[0]), float(p[1])]
                pl = ms.AddLightWeightPolyline(VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, tuple(flat)))
                pl.Closed = True
                bnd.append(pl)
            if bnd:
                _r(lambda: ob.AppendOuterLoop(VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_DISPATCH, tuple(bnd))))
                _r(lambda: ob.Evaluate())
                for b in bnd:
                    try:
                        b.Delete()
                    except Exception:
                        pass
        else:
            continue
        if layer:
            _r(lambda ob=ob, layer=layer: setattr(ob, "Layer", layer))
        n += 1
    if stats is not None:
        stats["drawn_entities"] = n
    return n


def _dim_value(d):
    t = (d.get("type") or "").lower()
    if t in ("linear", "aligned"):
        p1, p2 = d["p1"], d["p2"]
        if t == "linear":
            a = math.radians(float(d.get("angle", 0)))
            return abs((float(p2[0]) - float(p1[0])) * math.cos(a) + (float(p2[1]) - float(p1[1])) * math.sin(a))
        return _dist(p1, p2)
    if t == "diameter":
        return 2.0 * float(d["r"])
    if t == "radial":
        return float(d["r"])
    if t == "angular":
        return None
    return None


def draw_dims(ms, dims, scale=1.0, auto_text=True):
    out = []
    for d in dims or []:
        t = (d.get("type") or "").lower()
        layer = d.get("layer", "GB-尺寸")
        txt = d.get("text")
        if t == "linear":
            ob = ms.AddDimRotated(_pt(d["p1"]), _pt(d["p2"]), _pt(d["at"]), math.radians(float(d.get("angle", 0))))
        elif t == "aligned":
            ob = ms.AddDimAligned(_pt(d["p1"]), _pt(d["p2"]), _pt(d["at"]))
        elif t == "diameter":
            c = d["c"]
            r = float(d["r"])
            a = math.radians(float(d.get("angle", 45)))
            p1 = (c[0] + r * math.cos(a), c[1] + r * math.sin(a))
            p2 = (c[0] - r * math.cos(a), c[1] - r * math.sin(a))
            ob = ms.AddDimDiametric(_pt(p1), _pt(p2), float(d.get("leader", 0)))
        elif t == "radial":
            c = d["c"]
            r = float(d["r"])
            a = math.radians(float(d.get("angle", 45)))
            ob = ms.AddDimRadial(_pt(c), _pt((c[0] + r * math.cos(a), c[1] + r * math.sin(a))), float(d.get("leader", 0)))
        elif t == "angular":
            ob = ms.AddDimAngular(_pt(d["vertex"]), _pt(d["p1"]), _pt(d["p2"]), _pt(d["arc"]))
        else:
            continue
        _r(lambda ob=ob, layer=layer: setattr(ob, "Layer", layer))
        val = _dim_value(d)
        actual = None
        if val is not None:
            actual = val * float(scale)
        if txt is not None:
            label = str(txt)
        elif auto_text and actual is not None and t != "angular":
            if t == "diameter":
                label = "φ" + _fmt(actual)
            elif t == "radial":
                label = "R" + _fmt(actual)
            else:
                label = _fmt(actual)
        else:
            label = None
        if label is not None:
            _r(lambda ob=ob, label=label: setattr(ob, "TextOverride", label))
        measured = None
        if t != "angular":
            try:
                time.sleep(0.2)
                measured = round(float(ob.Measurement), 3)
            except Exception:
                measured = None
        out.append({"type": t, "actual": round(actual, 3) if actual is not None else None,
                    "text": label, "measurement": measured})
    return out


def draw_spec(doc, spec, visible_layers=None):
    meta = spec.get("meta", {})
    sheet = (meta.get("sheet") or {}).get("size", "A3")
    scale = float(meta.get("scale_denominator") or _scale_num(meta.get("scale", "1:1")))
    stats = setup(doc, sheet, scale, True)
    ms = doc.ModelSpace
    frame = None
    if meta.get("frame", True):
        frame = gb.frame_and_title(doc, sheet, True, meta)
    part = spec.get("part", {})
    t = part.get("type")
    if t == "flange":
        from . import parts
        parts.draw_flange(doc, float(part.get("x", 130)), float(part.get("y", 155)), **part.get("params", {}))
    elif t == "shaft":
        from . import parts
        parts.draw_shaft(doc, float(part.get("x", 80)), float(part.get("y", 155)), part.get("segs"))
    warnings = []
    n_ent = draw_entities(ms, spec.get("entities"), frame=frame, warnings=warnings)
    dims_meta = draw_dims(ms, spec.get("dims"), scale=scale, auto_text=True)
    _r(lambda: doc.Regen(1))
    kinds = {}
    for i in range(_r(lambda: ms.Count)):
        e = _r(lambda i=i: ms.Item(i))
        n = _r(lambda e=e: e.ObjectName)
        kinds[n] = kinds.get(n, 0) + 1
    eff = bool(stats.get("dim_scale_effective"))
    if not eff:
        pairs = [(d.get("actual"), d.get("measurement")) for d in dims_meta
                 if d.get("actual") is not None and d.get("measurement") is not None]
        if pairs:
            eff = all(abs(a - b) <= 0.02 for a, b in pairs)
    stats["dim_scale_effective"] = eff
    stats.update({"entities": sum(kinds.values()), "kinds": kinds, "drawn_entities": n_ent,
                  "drawn_dims": len(dims_meta), "scale": scale, "dims": dims_meta,
                  "warnings": warnings})
    return stats


def _scale_num(s):
    try:
        if ":" in str(s):
            a, b = str(s).split(":")
            return float(b) / float(a) if float(a) else 1.0
    except Exception:
        pass
    return 1.0


def save(doc, path):
    path = os.path.abspath(path)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    if os.path.exists(path):
        os.remove(path)
    _r(lambda: doc.SaveAs(path))
    return {"saved": path, "bytes": os.path.getsize(path)}
