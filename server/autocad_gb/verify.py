# -*- coding: utf-8 -*-
"""图纸回读校验库：计数 / 样式 / 尺寸测量 / 文字重叠 / 出框 / DXF 审计。

1.0.1：
- frame 可配置；超出内框的文本拆成 outside_frame（真错：越页/跨框）与 margin_annotations（页边距区，正常）；
- 标注同时记录 measurement 与 display（TextOverride/TextString 解析出的显示值），expect 优先比对显示值。
"""
import math, os, re, time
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


def _num(s):
    m = re.search(r"-?\d+(?:\.\d+)?", str(s or ""))
    return float(m.group(0)) if m else None


def verify_doc(doc, frame=(25.0, 5.0, 415.0, 292.0), expect=None, page=(0.0, 0.0, 420.0, 297.0)):
    fx0, fy0, fx1, fy1 = [float(v) for v in frame]
    px0, py0, px1, py1 = [float(v) for v in page]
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
                    rec["measurement"] = round(v, 4)
                try:
                    txt = str(e.TextOverride or "")
                    if not txt:
                        txt = str(e.TextString or "")
                    rec["text"] = txt
                    rec["display"] = _num(txt)
                except Exception:
                    pass
                dims.append(rec)
            except Exception:
                pass
    rep = {"entity_count": _r(lambda: ms.Count), "kinds": kinds,
           "layers": [_r(lambda i=i: doc.Layers.Item(i).Name) for i in range(_r(lambda: doc.Layers.Count))],
           "textstyles": [_r(lambda i=i: doc.TextStyles.Item(i).Name) for i in range(_r(lambda: doc.TextStyles.Count))],
           "dimstyles": [_r(lambda i=i: doc.DimStyles.Item(i).Name) for i in range(_r(lambda: doc.DimStyles.Count))],
           "dims": dims,
           "dimvars": {k: _r(lambda k=k: doc.GetVariable(k)) for k in
                       ["DIMTXT", "DIMASZ", "DIMEXE", "DIMGAP", "DIMLFAC", "DIMDEC", "DIMTAD", "DIMTXSTY", "DIMSTYLE"]},
           "frame_used": [round(v, 2) for v in frame], "page_used": [round(v, 2) for v in page]}
    pairs = []
    for i in range(len(texts)):
        for j in range(i + 1, len(texts)):
            if _ov(texts[i]["box"], texts[j]["box"]):
                pairs.append([texts[i]["t"][:30], texts[j]["t"][:30]])
    rep["text_overlaps"] = pairs
    outside, margin = [], []
    for t in texts:
        bx0, by0, bx1, by1 = t["box"]
        inside_frame = bx0 >= fx0 - 0.5 and by0 >= fy0 - 0.5 and bx1 <= fx1 + 0.5 and by1 <= fy1 + 0.5
        inside_page = bx0 >= px0 - 0.5 and by0 >= py0 - 0.5 and bx1 <= px1 + 0.5 and by1 <= py1 + 0.5
        if inside_frame:
            continue
        rec = {"t": t["t"][:40], "box": [round(v, 1) for v in t["box"]]}
        if inside_page:
            margin.append(rec)
        else:
            outside.append(rec)
    rep["outside_frame"] = [r["t"] for r in outside]
    rep["outside_frame_detail"] = outside
    rep["margin_annotations"] = [r["t"] for r in margin]
    if expect:
        unmatched = []
        for x in expect:
            xv = float(x)
            ok = any(abs(xv - float(d["display"])) <= 0.01 for d in dims if d.get("display") is not None)
            if not ok:
                ok = any(abs(xv - float(d["measurement"])) <= 0.01 for d in dims if d.get("measurement") is not None)
            if not ok:
                unmatched.append(x)
        rep["expected_unmatched"] = unmatched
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
    rep["verdict"] = ("PASS" if not pairs and not outside and not rep["expected_unmatched"]
                      and rep["dxf_audit"].get("errors") == 0 else "CHECK")
    return rep
