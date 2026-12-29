# -*- coding: utf-8 -*-
"""通用图纸渲染：spec(entities/dims) -> AutoCAD 模型空间 -> 命名样式固化 -> 保存。

dims 的 angle 单位=度（0=水平，90=竖直）。

spec 坐标约定：单位为「图面 mm」；meta.scale 为放大倍数分母（1:4 -> 4），
标注 DIMLFAC = scale，因此图上量得的图面值 × scale = 实际值。
"""
import math, os, time
from .acad import pt3
from . import gb
from win32com.client import VARIANT
import pythoncom


def _r(fn, tries=30, delay=0.8):
    last = None
    for _ in range(tries):
        try:
            return fn()
        except Exception as e:
            last = e
            time.sleep(delay)
    raise last


def setup(doc, sheet="A3", scale=1.0, landscape=True):
    gb.setup_drawing(doc, sheet, landscape)
    want = {"DIMLFAC": float(scale), "DIMDEC": 3, "DIMADEC": 3, "DIMTXT": 3.5,
            "DIMASZ": 3.0, "DIMEXE": 2.0, "DIMEXO": 0.0, "DIMGAP": 1.0,
            "DIMTAD": 1, "DIMTIH": 0, "DIMTOH": 0, "DIMSCALE": 1.0,
            "DIMASSOC": 2, "DIMZIN": 8, "DIMLWD": 25, "DIMLWE": 25}
    for k, v in want.items():
        _r(lambda k=k, v=v: doc.SetVariable(k, v))
    # 固化命名标注样式（COM SetVariable 不写回 DimStyle）
    try:
        _r(lambda: doc.SendCommand("_-DIMSTYLE\r_S\rGB_DIMSTD\r_Y\r"))
        time.sleep(6)
    except Exception:
        pass
    try:
        for i in range(doc.Layers.Count):
            doc.Layers.Item(i).color = 7
    except Exception:
        pass


def _pt(p):
    return pt3((float(p[0]), float(p[1])))


def draw_entities(ms, entities):
    n = 0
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
    return n


def draw_dims(ms, dims):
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
            c = d["c"]; r = float(d["r"]); a = math.radians(float(d.get("angle", 45)))
            p1 = (c[0] + r * math.cos(a), c[1] + r * math.sin(a))
            p2 = (c[0] - r * math.cos(a), c[1] - r * math.sin(a))
            ob = ms.AddDimDiametric(_pt(p1), _pt(p2), float(d.get("leader", 0)))
        elif t == "radial":
            c = d["c"]; r = float(d["r"]); a = math.radians(float(d.get("angle", 45)))
            ob = ms.AddDimRadial(_pt(c), _pt((c[0] + r * math.cos(a), c[1] + r * math.sin(a))), float(d.get("leader", 0)))
        elif t == "angular":
            ob = ms.AddDimAngular(_pt(d["vertex"]), _pt(d["p1"]), _pt(d["p2"]), _pt(d["arc"]))
        else:
            continue
        _r(lambda ob=ob, layer=layer: setattr(ob, "Layer", layer))
        if txt:
            _r(lambda ob=ob, txt=txt: setattr(ob, "TextOverride", str(txt)))
        out.append(ob)
    return out


def draw_spec(doc, spec, visible_layers=None):
    """按 spec 绘制（不含新建/保存）。返回统计。"""
    meta = spec.get("meta", {})
    sheet = (meta.get("sheet") or {}).get("size", "A3")
    scale = float(meta.get("scale_denominator") or _scale_num(meta.get("scale", "1:1")))
    setup(doc, sheet, scale, True)
    ms = doc.ModelSpace
    if meta.get("frame", True):
        gb.frame_and_title(doc, sheet, True, meta)
    part = spec.get("part", {})
    t = part.get("type")
    if t == "flange":
        from . import parts
        parts.draw_flange(doc, float(part.get("x", 130)), float(part.get("y", 155)), **part.get("params", {}))
    elif t == "shaft":
        from . import parts
        parts.draw_shaft(doc, float(part.get("x", 80)), float(part.get("y", 155)), part.get("segs"))
    n_ent = draw_entities(ms, spec.get("entities"))
    n_dim = len(draw_dims(ms, spec.get("dims")))
    _r(lambda: doc.Regen(1))
    kinds = {}
    for i in range(_r(lambda: ms.Count)):
        e = _r(lambda i=i: ms.Item(i))
        n = _r(lambda e=e: e.ObjectName)
        kinds[n] = kinds.get(n, 0) + 1
    return {"entities": sum(kinds.values()), "kinds": kinds, "drawn_entities": n_ent, "drawn_dims": n_dim, "scale": scale}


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