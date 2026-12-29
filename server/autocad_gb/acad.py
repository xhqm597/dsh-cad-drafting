# -*- coding: utf-8 -*-
"""AutoCAD COM 会话与绘图基础封装（pywin32 + VARIANT 点数组）。"""
import os
import time
import win32com.client
import pythoncom
from win32com.client import VARIANT

PROGID = "AutoCAD.Application.25"


def pt(x, y, z=0.0):
    return VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, (float(x), float(y), float(z)))


def pt3(v):
    v = list(v) + [0.0] * (3 - len(v))
    return pt(v[0], v[1], v[2])


class AcadSession:
    def __init__(self, visible=True):
        self.app = None
        last = None
        for _ in range(6):
            try:
                self.app = win32com.client.dynamic.Dispatch(PROGID)
                try:
                    self.app.Visible = visible
                except Exception:
                    pass
                break
            except Exception as e:
                last = e
                time.sleep(3)
        if self.app is None:
            raise RuntimeError("AutoCAD COM 连接失败: %s" % last)
        self.doc = None

    def new(self):
        last = None
        for _ in range(6):
            try:
                self.doc = self.app.Documents.Add()
                return self.doc
            except Exception as e:
                last = e
                time.sleep(2)
                try:
                    self.app = win32com.client.dynamic.Dispatch(PROGID)
                except Exception:
                    pass
        raise RuntimeError("新建图形失败: %s" % last)

    def close(self, save=False):
        try:
            if self.doc is not None:
                self.doc.Close(save)
        except Exception:
            pass

    def quit(self):
        try:
            self.app.Quit()
        except Exception:
            pass

    # ---- 基础图元 ----
    def line(self, p1, p2, layer=None):
        e = self.doc.ModelSpace.AddLine(pt3(p1), pt3(p2))
        if layer:
            e.Layer = layer
        return e

    def circle(self, c, r, layer=None):
        e = self.doc.ModelSpace.AddCircle(pt3(c), float(r))
        if layer:
            e.Layer = layer
        return e

    def arc(self, c, r, a1, a2, layer=None):
        e = self.doc.ModelSpace.AddArc(pt3(c), float(r), float(a1), float(a2))
        if layer:
            e.Layer = layer
        return e

    def text(self, s, p, h, layer=None, align=0):
        e = self.doc.ModelSpace.AddText(s, pt3(p), float(h))
        if layer:
            e.Layer = layer
        return e

    def mtext(self, s, p, h, width=100.0, layer=None):
        e = self.doc.ModelSpace.AddMText(pt3(p), float(width), s)
        e.Height = float(h)
        if layer:
            e.Layer = layer
        return e

    def hatch_circle(self, c, r, pattern="ANSI31", scale=1.0, layer=None):
        """在圆内做剖面线：用 AddHatch 并附加边界。"""
        ms = self.doc.ModelSpace
        h = ms.AddHatch(0, pattern, True)
        outer = []
        outer.append(ms.AddCircle(pt3(c), float(r)))
        # 用临时边界对象生成 hatch，然后删除临时圆
        h.AppendOuterLoop(outer)
        h.Evaluate()
        for o in outer:
            o.Delete()
        if layer:
            h.Layer = layer
        return h
