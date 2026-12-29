# -*- coding: utf-8 -*-
"""常用零件构建器：法兰盘、阶梯轴（GB 简化画法）。"""
import math
from .acad import pt3


def draw_flange(doc, cx, cy, od=120.0, bore=80.0, pcd=100.0, hole=14.0, n=4, th=20.0, sx=320.0):
    ms = doc.ModelSpace
    doc.ActiveLayer = doc.Layers.Item("GB-粗实线")
    ms.AddCircle(pt3((cx, cy)), od / 2.0)
    ms.AddCircle(pt3((cx, cy)), bore / 2.0)
    for i in range(n):
        a = math.radians(360.0 / n * i + 90)
        ms.AddCircle(pt3((cx + pcd / 2.0 * math.cos(a), cy + pcd / 2.0 * math.sin(a))), hole / 2.0)
    doc.ActiveLayer = doc.Layers.Item("GB-点画线")
    ms.AddLine(pt3((cx - od / 2 - 10, cy)), pt3((cx + od / 2 + 10, cy)))
    ms.AddLine(pt3((cx, cy - od / 2 - 10)), pt3((cx, cy + od / 2 + 10)))
    # 侧视图轮廓
    doc.ActiveLayer = doc.Layers.Item("GB-粗实线")
    h = od / 2.0
    ms.AddLine(pt3((sx - th / 2, cy - h)), pt3((sx + th / 2, cy - h)))
    ms.AddLine(pt3((sx + th / 2, cy - h)), pt3((sx + th / 2, cy + h)))
    ms.AddLine(pt3((sx + th / 2, cy + h)), pt3((sx - th / 2, cy + h)))
    ms.AddLine(pt3((sx - th / 2, cy + h)), pt3((sx - th / 2, cy - h)))
    doc.ActiveLayer = doc.Layers.Item("GB-虚线")
    ms.AddLine(pt3((sx - th / 2, cy - bore / 2)), pt3((sx + th / 2, cy - bore / 2)))
    ms.AddLine(pt3((sx - th / 2, cy + bore / 2)), pt3((sx + th / 2, cy + bore / 2)))
    doc.ActiveLayer = doc.Layers.Item("GB-点画线")
    ms.AddLine(pt3((sx, cy - h - 12)), pt3((sx, cy + h + 12)))
    # 标注（GB）
    doc.ActiveLayer = doc.Layers.Item("GB-尺寸")
    gb = __import__("autocad_gb.gb", fromlist=["gb"])
    gb.dim_diameter(doc, (cx, cy), od / 2.0, 45)
    gb.dim_diameter(doc, (cx, cy), bore / 2.0, 135)
    gb.dim_diameter(doc, (cx, cy), pcd / 2.0, 30)
    gb.dim_vertical(doc, (sx - th / 2, cy - th / 2), (sx - th / 2, cy + th / 2), sx - 85)
    doc.ModelSpace.AddText("4×φ%d 均布" % int(hole), pt3((cx - 35, cy - h - 22)), 3.5).Layer = "GB-文字"
    return {"od": od, "bore": bore, "pcd": pcd, "hole": hole, "n": n, "th": th}


def draw_shaft(doc, x0, cy, segs=None):
    """segs: [(长度, 直径), ...]，按轴线水平绘制主视图（上半/下半对称简化）。"""
    segs = segs or [(30.0, 30.0), (60.0, 40.0), (30.0, 30.0)]
    ms = doc.ModelSpace
    doc.ActiveLayer = doc.Layers.Item("GB-粗实线")
    x = x0
    left = []
    right = []
    # 上轮廓（每段换径处台阶）
    pts_top = []
    pts_bot = []
    xs = [x0]
    for L, d in segs:
        xs.append(xs[-1] + L)
    for i, (L, d) in enumerate(segs):
        xa, xb = xs[i], xs[i + 1]
        pts_top.append(((xa, cy + d / 2), (xb, cy + d / 2)))
        pts_bot.append(((xa, cy - d / 2), (xb, cy - d / 2)))
    for (a, b) in pts_top:
        ms.AddLine(pt3(a), pt3(b))
    for (a, b) in pts_bot:
        ms.AddLine(pt3(a), pt3(b))
    # 左右端面
    ms.AddLine(pt3((xs[0], cy - segs[0][1] / 2)), pt3((xs[0], cy + segs[0][1] / 2)))
    ms.AddLine(pt3((xs[-1], cy - segs[-1][1] / 2)), pt3((xs[-1], cy + segs[-1][1] / 2)))
    # 台阶竖线
    for i in range(1, len(segs)):
        d1, d2 = segs[i - 1][1], segs[i][1]
        if d1 != d2:
            ms.AddLine(pt3((xs[i], cy + d1 / 2)), pt3((xs[i], cy + d2 / 2)))
            ms.AddLine(pt3((xs[i], cy - d1 / 2)), pt3((xs[i], cy - d2 / 2)))
    # 中心线
    doc.ActiveLayer = doc.Layers.Item("GB-点画线")
    ms.AddLine(pt3((xs[0] - 10, cy)), pt3((xs[-1] + 10, cy)))
    # 键槽（中间段上方）
    if len(segs) >= 2:
        mid_i = 1
        xa, xb = xs[mid_i], xs[mid_i + 1]
        mx = (xa + xb) / 2.0
        d = segs[mid_i][1]
        doc.ActiveLayer = doc.Layers.Item("GB-粗实线")
        kx0, kx1 = mx - 20, mx + 20
        ky = cy + d / 2 - 5
        ms.AddLine(pt3((kx0, ky)), pt3((kx1, ky)))
        ms.AddLine(pt3((kx1, ky)), pt3((kx1, ky + 5)))
        ms.AddLine(pt3((kx1, ky + 5)), pt3((kx0, ky + 5)))
        ms.AddLine(pt3((kx0, ky + 5)), pt3((kx0, ky)))
    # 标注（GB）：各段长度 + 各段直径文字
    doc.ActiveLayer = doc.Layers.Item("GB-尺寸")
    gb = __import__("autocad_gb.gb", fromlist=["gb"])
    for i, (L, d) in enumerate(segs):
        xa, xb = xs[i], xs[i + 1]
        gb.dim_rotated(doc, (xa, cy - d / 2), (xb, cy - d / 2), ((xa + xb) / 2.0, cy - max(40, d / 2 + 25)), 0.0)
        doc.ModelSpace.AddText("φ%d" % int(d), pt3(((xa + xb) / 2.0 - 5, cy + d / 2 + 8)), 3.5).Layer = "GB-文字"
    gb.dim_rotated(doc, (xs[0], cy - segs[0][1] / 2), (xs[-1], cy - segs[-1][1] / 2), ((xs[0] + xs[-1]) / 2.0, cy - 75), 0.0)
    return xs
