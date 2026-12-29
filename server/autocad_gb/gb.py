# -*- coding: utf-8 -*-
"""国标（GB）图框、标题栏、图层、文字/标注样式与常用标注。"""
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
LW_THICK = 50   # 粗实线 0.5
LW_THIN = 25    # 细线 0.25
LW_MID = 35     # 0.35

# 图幅（横放，单位 mm）：size -> (宽, 高)
SHEETS = {"A4": (297, 210), "A3": (420, 297), "A2": (594, 420), "A1": (841, 594), "A0": (1189, 841)}

LAYERS = [
    # 名称, 颜色, 线型, 线宽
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
    # 长仿宋：仿宋体 + 宽度因子 0.7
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


def setup_dimstyles(doc):
    try:
        ds = _r(lambda: doc.DimStyles.Add("GB_DIM"))
    except Exception:
        ds = _r(lambda: doc.DimStyles.Item("GB_DIM"))
    try:
        doc.ActiveDimStyle = ds
    except Exception:
        pass
    vars = {
        "DIMTXT": 3.5, "DIMASZ": 3.0, "DIMEXE": 2.0, "DIMEXO": 0.0,
        "DIMGAP": 1.0, "DIMDLI": 8.0, "DIMTAD": 1, "DIMTIH": 0, "DIMTOH": 0,
        "DIMJUST": 0, "DIMDEC": 2, "DIMZIN": 8, "DIMLFAC": 1.0,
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


def frame_and_title(doc, sheet="A3", landscape=True, meta=None):
    """按 GB/T 14689 / 10609.1 画图框与标题栏（右下 180x56）。"""
    meta = meta or {}
    W, H = sheet_size(sheet, landscape)
    a, c = 25.0, 5.0  # 装订边 a=25，其余 c=5
    x0, y0, x1, y1 = a, c, W - c, H - c
    # 外框（细线）与内框（粗线）
    doc.ModelSpace.AddLine(pt3((0, 0)), pt3((W, 0))).Layer = "GB-细实线"
    doc.ModelSpace.AddLine(pt3((W, 0)), pt3((W, H))).Layer = "GB-细实线"
    doc.ModelSpace.AddLine(pt3((W, H)), pt3((0, H))).Layer = "GB-细实线"
    doc.ModelSpace.AddLine(pt3((0, H)), pt3((0, 0))).Layer = "GB-细实线"
    for p1, p2 in [((x0, y0), (x1, y0)), ((x1, y0), (x1, y1)), ((x1, y1), (x0, y1)), ((x0, y1), (x0, y0))]:
        doc.ModelSpace.AddLine(pt3(p1), pt3(p2)).Layer = "GB-图框"

    # 标题栏 180x56，位于右下角
    tw, th = 180.0, 56.0
    bx0, by0 = x1 - tw, y0
    bx1, by1 = x1, y0 + th
    for p1, p2 in [((bx0, by0), (bx1, by0)), ((bx1, by0), (bx1, by1)), ((bx1, by1), (bx0, by1)), ((bx0, by1), (bx0, by0))]:
        doc.ModelSpace.AddLine(pt3(p1), pt3(p2)).Layer = "GB-图框"
    # 行分割：底部 4 行（每行 8），上部名称区
    rows_y = [by0 + 8, by0 + 16, by0 + 24, by0 + 32]
    for y in rows_y:
        doc.ModelSpace.AddLine(pt3((bx0, y)), pt3((bx1, y))).Layer = "GB-细实线"
    # 竖向分割（左侧 65 宽）
    xsplit = bx0 + 65
    doc.ModelSpace.AddLine(pt3((xsplit, by0)), pt3((xsplit, by1))).Layer = "GB-细实线"
    # 第二列（材料/图号等）在 65 之后 55 处
    xsplit2 = bx0 + 120
    doc.ModelSpace.AddLine(pt3((xsplit2, by0)), pt3((xsplit2, by0 + 32))).Layer = "GB-细实线"

    def t(s, p, h=3.5):
        doc.ModelSpace.AddText(s, pt3(p), h).Layer = "GB-文字"

    # 字段
    t("设 计", (bx0 + 2, by0 + 25), 3.5)
    t(str(meta.get("designer", "")), (bx0 + 20, by0 + 25), 3.5)
    t("审 核", (bx0 + 2, by0 + 17), 3.5)
    t("日 期", (bx0 + 2, by0 + 9), 3.5)
    t(str(meta.get("date", "")), (bx0 + 20, by0 + 9), 3.5)
    t("比 例", (bx0 + 2, by0 + 1), 3.5)
    t(str(meta.get("scale", "1:1")), (bx0 + 20, by0 + 1), 3.5)
    t(str(meta.get("material", "")), (bx0 + 68, by0 + 9), 3.5)
    t("材料", (bx0 + 68, by0 + 17), 3.5)
    t(str(meta.get("company", "")), (bx0 + 68, by0 + 25), 3.5)
    # 图名与图号
    t(str(meta.get("title", "零件图")), (bx0 + 68, by0 + 40), 7.0)
    t("图号 " + str(meta.get("drawing_no", "")), (bx0 + 68, by0 + 33), 5.0)
    t("共 1 张 第 1 张", (bx0 + 122, by0 + 1), 3.5)
    return (x0, y0, x1, y1)


# ---------- 标注 ----------
def dim_aligned(doc, p1, p2, text_pos, layer="GB-尺寸"):
    d = doc.ModelSpace.AddDimAligned(pt3(p1), pt3(p2), pt3(text_pos))
    d.Layer = layer
    return d


def dim_rotated(doc, p1, p2, dim_line_pos, angle, layer="GB-尺寸"):
    d = doc.ModelSpace.AddDimRotated(pt3(p1), pt3(p2), pt3(dim_line_pos), float(angle))
    d.Layer = layer
    return d


def dim_vertical(doc, p1, p2, x, layer="GB-尺寸"):
    """竖直尺寸：p1/p2 为上下两点，x 为尺寸线位置。"""
    return dim_rotated(doc, p1, p2, ((p1[0] + p2[0]) / 2.0 if x is None else x, max(p1[1], p2[1])), 1.5707963267948966, layer)


def dim_diameter(doc, center, radius, angle_deg=45.0, layer="GB-尺寸"):
    a = math.radians(angle_deg)
    p1 = (center[0] + radius * math.cos(a), center[1] + radius * math.sin(a))
    p2 = (center[0] - radius * math.cos(a), center[1] - radius * math.sin(a))
    d = doc.ModelSpace.AddDimDiametric(pt3(p1), pt3(p2), 0.0)
    d.Layer = layer
    return d


def dim_radial(doc, center, radius, angle_deg=45.0, layer="GB-尺寸"):
    a = math.radians(angle_deg)
    p = (center[0] + radius * math.cos(a), center[1] + radius * math.sin(a))
    d = doc.ModelSpace.AddDimRadial(pt3(center), pt3(p), 0.0)
    d.Layer = layer
    return d
