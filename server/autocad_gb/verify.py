# -*- coding: utf-8 -*-
"""图纸回读校验库：计数 / 样式 / 尺寸测量 / 文字重叠 / 出框 / DXF 审计。"""
import math, os, time, tempfile
from . import gb

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def _r(fn, tries=30, delay=0.8):
    last = None
    for _ in range(tries):
        try:
            return fn()
        except Exception as e:
            last = e
            time.sleep(delay)
    raise last


def _ov(a, b, pad=0.2):
    return (min(a[2], b[2]) - max(a[0], b[0]) > pad) and (min(a[3], b[3]) - max(a[1], b[1]) > pad)


def verify_doc(doc, frame=(25.0, 5.0, 415.0, 292.0), expect=None):
    fx0, fy0, fx1, fy1 = frame
    ms = _r(lambda: doc.ModelSpace)
    kinds, texts, dims = {}, [], []
    for i in range(_r(lambda: ms.Count)):
        e = _r(lambda i=i: ms.Item(i))
        n = _r(lambda e=e: e.ObjectName)
        kinds[n] = kinds.get(n, 0) + 1
        if n in ("AcDbText", "AcDbMText"):
            try:
                mn, mx = e.GetBoundingBox()
                texts.append({"t": e.TextString, "box": [round(mn[0], 2), round(mn[1], 2), round(mx[0], 2), round(mx[1], 2)]})
            except Exception:
                pass
        if "Dimension" in n:
            try:
                v = float(e.Measurement)
                rec = {"type": n, "style": e.StyleName}
                if n == "AcDb2LineAngularDimension":
                    rec["deg"] = round(math.degrees(v), 4)
                else:
                    rec["value"] = round(v, 4)
                dims.append(rec)
            except Exception:
                pass
    rep = {"entity_count": _r(lambda: ms.Count), "kinds": kinds,
           "layers": [_r(lambda i=i: doc.Layers.Item(i).Name) for i in range(_r(lambda: doc.Layers.Count))],
           "textstyles": [_r(lambda i=i: doc.TextStyles.Item(i).Name) for i in range(_r(lambda: doc.TextStyles.Count))],
           "dimstyles": [_r(lambda i=i: doc.DimStyles.Item(i).Name) for i in range(_r(lambda: doc.DimStyles.Count))],
           "dims": dims,
           "dimvars": {k: _r(lambda k=k: doc.GetVariable(k)) for k in
                       ["DIMTXT", "DIMASZ", "DIMEXE", "DIMGAP", "DIMLFAC", "DIMDEC", "DIMTAD", "DIMTXSTY", "DIMSTYLE"]}}
    pairs = []
    for i in range(len(texts)):
        for j in range(i + 1, len(texts)):
            if _ov(texts[i]["box"], texts[j]["box"]):
                pairs.append([texts[i]["t"][:30], texts[j]["t"][:30]])
    rep["text_overlaps"] = pairs
    rep["outside_frame"] = [t["t"][:40] for t in texts
                            if t["box"][2] > fx1 or t["box"][0] < fx0 or t["box"][1] < fy0 or t["box"][3] > fy1]
    vals = [d.get("value") for d in dims if "value" in d]
    if expect:
        rep["expected_unmatched"] = [x for x in expect if not any(abs(float(x) - v) <= 0.01 for v in vals)]
    else:
        rep["expected_unmatched"] = []
    tmp = os.path.join(ROOT, "tmp", "mcp_verify_%d.dxf" % int(time.time() * 1000))
    os.makedirs(os.path.dirname(tmp), exist_ok=True)
    _r(lambda: doc.SaveAs(tmp, 65))
    try:
        import ezdxf
        d2 = ezdxf.readfile(tmp)
        au = d2.audit()
        rep["dxf_audit"] = {"errors": len(au.errors), "fixes": len(au.fixes)}
    except Exception as e:
        rep["dxf_audit"] = {"errors": -1, "error": str(e)[:120]}
    finally:
        try:
            os.remove(tmp)
        except Exception:
            pass
    rep["verdict"] = ("PASS" if not pairs and not rep["outside_frame"] and not rep["expected_unmatched"]
                      and rep["dxf_audit"].get("errors") == 0 else "CHECK")
    return rep