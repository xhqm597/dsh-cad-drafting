# -*- coding: utf-8 -*-
"""国标（GB）图框、标题栏、图层、文字/标注样式与常用标注。

1.0.1 变更：
- 新增 text_width / center_text / right_text（中文≈1.02h、西文≈0.6h）；
- frame_and_title 支持 title_fields 覆盖、分区编号(zones)、对中符号(centering_marks)、更改栏(revision_block)；
- 标注函数支持 text=TextOverride；
"""
import math
import time
from .acad import pt3


def _r(fn, *a, **k):
    last = None
    for _ in range(12):
        try:
            return fn(*a, **k)
        except Exception as e:
            last = e
            time.sleep(1.2)
    raise last

# 线宽（0.01mm）
LW_THICK = 50
LW_THIN = 25
LW_MID = 35

# 图幅（横放，单位 mm）：size -> (宽, 高)
SHEETS = {"A4": (297, 210), "A3": (420, 297), "A2": (594, 420), "A1": (841, 594), "A0": (1189, 841)}

LAYERS = [
    ("GB-粗实线", 7, "Continuous", LW_THICK),
    ("GB-细实线", 7, "Continuous", LW_THIN),
    ("GB-虚线", 2, "DASHED", LW_THIN),
    ("GB-点画线", 1, "CENTER", LW_THIN),
    ("GB-双点画线", 6, "DASHDOT", LW_THIN),
    ("GB-尺寸", 3, "Continuous", LW_THIN),
    ("GB-文字", 7, "Continuous", LW_THIN),
    ("GB-剖面线", 8, "Continuous", LW_THIN),
    ("GB-图框", 7, "Continuous", LW_THICK),
]


def text_width(s, h):
    """估算文字宽度：中文/全角 ≈ 1.02h，西文/半角 ≈ 0.6h。"""
    w = 0.0
    for ch in str(s):
        w += (1.02 if ord(ch) > 127 else 0.6) * float(h)
    return w


def center_text(doc, s, cx, y, h=3.5, layer="GB-文字"):
    """以 cx 为中心水平居中放单行文字，返回实体。"""
    x = float(cx) - text_width(s, h) / 2.0
    e = doc.ModelSpace.AddText(str(s), pt3((x, float(y))), float(h))
    e.Layer = layer
    return e


def right_text(doc, s, x_right, y, h=3.5, layer="GB-文字"):
    """右对齐到 x_right。"""
    x = float(x_right) - text_width(s, h)
    e = doc.ModelSpace.AddText(str(s), pt3((x, float(y))), float(h))
    e.Layer = layer
    return e


def measure_text_width(e):
    """回读实体包围盒宽度（兜底用）。"""
    try:
        mn, mx = e.GetBoundingBox()
        return float(mx[0]) - float(mn[0])
    except Exception:
        return None


def ensure_linetypes(doc):
    for name in ("DASHED", "CENTER", "DASHDOT"):
        try:
            doc.Linetypes.Load(name, "acadiso.lin")
        except Exception:
            pass


def setup_layers(doc):
    ensure_linetypes(doc)
    for name, color, lt, lw in LAYERS:
        try:
            lay = _r(lambda n=name: doc.Layers.Add(n))
        except Exception:
            lay = _r(lambda n=name: doc.Layers.Item(n))
        _r(lambda: setattr(lay, "color", color))
        try:
            _r(lambda: setattr(lay, "Linetype", lt))
        except Exception:
            pass
        try:
            _r(lambda: setattr(lay, "Lineweight", lw))
        except Exception:
            pass


def setup_textstyles(doc):
    try:
        ts = _r(lambda: doc.TextStyles.Add("GB_TEXT"))
    except Exception:
        ts = _r(lambda: doc.TextStyles.Item("GB_TEXT"))
    try:
        ts.fontFile = r"C:\Windows\Fonts\simfang.ttf"
    except Exception:
        pass
    try:
        ts.Width = 0.7
    except Exception:
        pass
    try:
        ts.Height = 0.0
    except Exception:
        pass
    try:
        doc.ActiveTextStyle = ts
    except Exception:
        pass
    return ts


def setup_dimstyles(doc, name="GB_DIM"):
    try:
        ds = _r(lambda: doc.DimStyles.Add(name))
    except Exception:
        ds = _r(lambda: doc.DimStyles.Item(name))
    try:
        doc.ActiveDimStyle = ds
    except Exception:
        pass
    vars = {
        "DIMTXT": 3.5, "DIMASZ": 3.0, "DIMEXE": 2.0, "DIMEXO": 0.0,
        "DIMGAP": 1.0, "DIMDLI": 8.0, "DIMTAD": 1, "DIMTIH": 0, "DIMTOH": 0,
        "DIMJUST": 0, "DIMDEC": 3, "DIMZIN": 8, "DIMLFAC": 1.0,
        "DIMCLRD": 256, "DIMCLRE": 256, "DIMCLRT": 256,
        "DIMASSOC": 2, "DIMSCALE": 1.0,
    }
    for k, v in vars.items():
        try:
            _r(lambda kk=k, vv=v: doc.SetVariable(kk, vv))
        except Exception:
            pass
    try:
        doc.SetVariable("DIMTXSTY", "GB_TEXT")
    except Exception:
        pass
    return ds


def setup_drawing(doc, sheet="A3", landscape=True):
    for k, v in [("INSUNITS", 4), ("MEASUREMENT", 1), ("LUNITS", 2), ("LUPREC", 2),
                 ("OSMODE", 0), ("GRIDMODE", 0), ("MIRRTEXT", 0)]:
        _r(lambda kk=k, vv=v: doc.SetVariable(kk, vv))
    setup_layers(doc)
    setup_textstyles(doc)
    setup_dimstyles(doc)
    return sheet_size(sheet, landscape)


def sheet_size(sheet="A3", landscape=True):
    w, h = SHEETS[sheet]
    if not landscape:
        w, h = h, w
    return w, h


def _line(doc, p1, p2, layer):
    doc.ModelSpace.AddLine(pt3(p1), pt3(p2)).Layer = layer


def zone_frame(doc, sheet="A3", landscape=True, x0=25.0, y0=5.0, x1=415.0, y1=292.0):
    """图幅分区编号（横向 1-8、纵向 A-F），画在内框外页边距。默认不启用。"""
    W, H = sheet_size(sheet, landscape)
    nx, ny = 8, 6
    for i in range(nx):
        xa = x0 + (x1 - x0) * i / nx
        xb = x0 + (x1 - x0) * (i + 1) / nx
        cx = (xa + xb) / 2.0
        label = str(i + 1)
        doc.ModelSpace.AddText(label, pt3((cx - 1.0, y0 - 4.0)), 3.5).Layer = "GB-文字"
        doc.ModelSpace.AddText(label, pt3((cx - 1.0, y1 + 1.2)), 3.5).Layer = "GB-文字"
        _line(doc, (xa, y0), (xa, y0 - 5.0), "GB-细实线")
        _line(doc, (xa, y1), (xa, y1 + 5.0), "GB-细实线")
    for j in range(ny):
        ya = y0 + (y1 - y0) * j / ny
        yb = y0 + (y1 - y0) * (j + 1) / ny
        cy = (ya + yb) / 2.0
        label = chr(ord("A") + j)
        doc.ModelSpace.AddText(label, pt3((x0 - 5.0, cy - 1.2)), 3.5).Layer = "GB-文字"
        doc.ModelSpace.AddText(label, pt3((x1 + 1.2, cy - 1.2)), 3.5).Layer = "GB-文字"
        _line(doc, (x0, ya), (x0 - 5.0, ya), "GB-细实线")
        _line(doc, (x1, ya), (x1 + 5.0, ya), "GB-细实线")


def centering_marks(doc, sheet="A3", landscape=True):
    """四边中点对中符号（粗线 10mm），默认不启用。"""
    W, H = sheet_size(sheet, landscape)
    for p1, p2 in [((W / 2.0 - 5, 0), (W / 2.0 + 5, 0)), ((W / 2.0 - 5, H), (W / 2.0 + 5, H)),
                   ((0, H / 2.0 - 5), (0, H / 2.0 + 5)), ((W, H / 2.0 - 5), (W, H / 2.0 + 5))]:
        _line(doc, p1, p2, "GB-粗实线")


def revision_block(doc, bx1, by1, width=180.0, rows=3, row_h=8.0):
    """标题栏上方更改栏（简化），默认不启用。"""
    x0 = bx1 - width
    y0 = by1
    y1 = by1 + rows * row_h
    for p1, p2 in [((x0, y0), (bx1, y0)), ((bx1, y0), (bx1, y1)), ((bx1, y1), (x0, y1)), ((x0, y1), (x0, y0))]:
        _line(doc, p1, p2, "GB-细实线")
    cols = [0.0, 20.0, 90.0, 130.0, 180.0]
    for c in cols[1:-1]:
        _line(doc, (x0 + c, y0), (x0 + c, y1), "GB-细实线")
    for r in range(1, rows):
        _line(doc, (x0, y0 + r * row_h), (bx1, y0 + r * row_h), "GB-细实线")
    heads = ["更改", "更改单号", "签名", "日期"]
    for i, h in enumerate(heads):
        doc.ModelSpace.AddText(h, pt3((x0 + cols[i] + 2, y1 - 6.0)), 3.5).Layer = "GB-文字"


def frame_and_title(doc, sheet="A3", landscape=True, meta=None):
    """按 GB/T 14689 / 10609.1 画图框与标题栏（右下 180x56）。

    meta 可选键：title/designer/date/scale/material/company/drawing_no；
title_fields 覆盖字段（dict）；zones/centering_marks/revision_block 开关（默认关）。
"""
    meta = meta or {}
    W, H = sheet_size(sheet, landscape)
    a, c = 25.0, 5.0
    x0, y0, x1, y1 = a, c, W - c, H - c
    for p1, p2 in [((0, 0), (W, 0)), ((W, 0), (W, H)), ((W, H), (0, H)), ((0, H), (0, 0))]:
        _line(doc, p1, p2, "GB-细实线")
    for p1, p2 in [((x0, y0), (x1, y0)), ((x1, y0), (x1, y1)), ((x1, y1), (x0, y1)), ((x0, y1), (x0, y0))]:
        _line(doc, p1, p2, "GB-图框")

    tw, th = 180.0, 56.0
    bx0, by0 = x1 - tw, y0
    bx1, by1 = x1, y0 + th
    for p1, p2 in [((bx0, by0), (bx1, by0)), ((bx1, by0), (bx1, by1)), ((bx1, by1), (bx0, by1)), ((bx0, by1), (bx0, by0))]:
        _line(doc, p1, p2, "GB-图框")
    rows_y = [by0 + 8, by0 + 16, by0 + 24, by0 + 32]
    for y in rows_y:
        _line(doc, (bx0, y), (bx1, y), "GB-细实线")
    xsplit = bx0 + 65
    _line(doc, (xsplit, by0), (xsplit, by1), "GB-细实线")
    xsplit2 = bx0 + 120
    _line(doc, (xsplit2, by0), (xsplit2, by0 + 32), "GB-细实线")

    f = dict(meta.get("title_fields") or {})
    if "designer" not in f:
        f["designer"] = meta.get("designer", "")
    if "date" not in f:
        f["date"] = meta.get("date", "")
    if "scale" not in f:
        f["scale"] = meta.get("scale", "1:1")
    if "material" not in f:
        f["material"] = meta.get("material", "")
    if "company" not in f:
        f["company"] = meta.get("company", "")
    if "title" not in f:
        f["title"] = meta.get("title", "零件图")
    if "drawing_no" not in f:
        f["drawing_no"] = meta.get("drawing_no", "")

    def t(s, p, h=3.5):
        doc.ModelSpace.AddText(str(s), pt3(p), h).Layer = "GB-文字"

    t("设 计", (bx0 + 2, by0 + 25), 3.5)
    t(f.get("designer", ""), (bx0 + 20, by0 + 25), 3.5)
    t("审 核", (bx0 + 2, by0 + 17), 3.5)
    t(f.get("reviewer", ""), (bx0 + 20, by0 + 17), 3.5)
    t("日 期", (bx0 + 2, by0 + 9), 3.5)
    t(f.get("date", ""), (bx0 + 20, by0 + 9), 3.5)
    t("比 例", (bx0 + 2, by0 + 1), 3.5)
    t(f.get("scale", ""), (bx0 + 20, by0 + 1), 3.5)
    t(f.get("material", ""), (bx0 + 68, by0 + 9), 3.5)
    t("材料", (bx0 + 68, by0 + 17), 3.5)
    t(f.get("company", ""), (bx0 + 68, by0 + 25), 3.5)
    center_text(doc, f.get("title", "零件图"), (bx0 + 68 + bx1) / 2.0, by0 + 40, 7.0)
    t("图号 " + str(f.get("drawing_no", "")), (bx0 + 68, by0 + 33), 5.0)
    t("共 1 张 第 1 张", (bx0 + 122, by0 + 1), 3.5)
    extra = [(k, v) for k, v in f.items() if k not in
             ("designer", "reviewer", "date", "scale", "material", "company", "title", "drawing_no")]
    for i, (k, v) in enumerate(extra[:3]):
        t("%s %s" % (k, v), (bx0 + 2, by0 + 41 + i * 0), 3.5)

    if meta.get("zones"):
        zone_frame(doc, sheet, landscape, x0, y0, x1, y1)
    if meta.get("centering_marks"):
        centering_marks(doc, sheet, landscape)
    if meta.get("revision_block"):
        revision_block(doc, bx1, by1)
    return (x0, y0, x1, y1)


# ---------- 标注 ----------
def dim_aligned(doc, p1, p2, text_pos, layer="GB-尺寸", text=None):
    d = doc.ModelSpace.AddDimAligned(pt3(p1), pt3(p2), pt3(text_pos))
    d.Layer = layer
    if text is not None:
        d.TextOverride = str(text)
    return d


def dim_rotated(doc, p1, p2, dim_line_pos, angle, layer="GB-尺寸", text=None):
    d = doc.ModelSpace.AddDimRotated(pt3(p1), pt3(p2), pt3(dim_line_pos), float(angle))
    d.Layer = layer
    if text is not None:
        d.TextOverride = str(text)
    return d


def dim_vertical(doc, p1, p2, x, layer="GB-尺寸", text=None):
    return dim_rotated(doc, p1, p2, ((p1[0] + p2[0]) / 2.0 if x is None else x, max(p1[1], p2[1])), 1.5707963267948966, layer, text)


def dim_diameter(doc, center, radius, angle_deg=45.0, layer="GB-尺寸", text=None):
    a = math.radians(angle_deg)
    p1 = (center[0] + radius * math.cos(a), center[1] + radius * math.sin(a))
    p2 = (center[0] - radius * math.cos(a), center[1] - radius * math.sin(a))
    d = doc.ModelSpace.AddDimDiametric(pt3(p1), pt3(p2), 0.0)
    d.Layer = layer
    if text is not None:
        d.TextOverride = str(text)
    return d


def dim_radial(doc, center, radius, angle_deg=45.0, layer="GB-尺寸", text=None):
    a = math.radians(angle_deg)
    p = (center[0] + radius * math.cos(a), center[1] + radius * math.sin(a))
    d = doc.ModelSpace.AddDimRadial(pt3(center), pt3(p), 0.0)
    d.Layer = layer
    if text is not None:
        d.TextOverride = str(text)
    return d
