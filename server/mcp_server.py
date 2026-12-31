# -*- coding: utf-8 -*-
"""MCP 服务（stdio, newline-delimited JSON-RPC）：把 AutoCAD 国标出图能力工具化。

工具：cad_draw / cad_verify / cad_pdf / cad_dxf / cad_png / cad_selftest /
      cad_recover / cad_doctor / cad_parts
由 DSH 的 @deepseek-ai/dsh-mcp-client 以 stdio 启动。
"""
import hashlib, json, os, sys, time, traceback

HERE = os.path.dirname(os.path.abspath(__file__))
CAD = os.path.dirname(HERE)
sys.path.insert(0, CAD)
sys.path.insert(0, HERE)
import env  # noqa: E402

from autocad_gb import render, verify, gb, parts  # noqa: E402
from autocad_gb.acad import AcadSession  # noqa: E402

VERSION = "1.0.1"
SERVER_INFO = {"name": "autocad-gb", "version": VERSION}
PROTOCOL = "2024-11-05"

HINTS = [
    {"code": "0x80080005", "meaning": "服务器运行失败：AutoCAD 无法启动或被占用",
     "action": "确认 acad 状态；只走 MCP；必要时结束我方自动化实例后重开"},
    {"code": "0x800401E3", "meaning": "操作不可用：GetActiveObject 无已注册实例",
     "action": "同上；不要用 GetActiveObject 跨进程取对象"},
    {"code": "-2146959355", "meaning": "跨进程 Dispatch 被拒（MCP 已独占实例）",
     "action": "不要在 MCP 之外再 Dispatch AutoCAD"},
    {"code": "-2147221021", "meaning": "OLE 不可用（实例不可跨进程）", "action": "同 -2146959355"},
    {"code": "未找到主键", "meaning": "引用的标注/文字样式不存在", "action": "先 Add 样式再设置变量"},
    {"code": "输入无效(CanonicalMediaName)", "meaning": "纸张名与打印机不符",
     "action": "遍历 GetCanonicalMediaNames 匹配 A3/420"},
    {"code": "<unknown>.Add / .Count", "meaning": "AutoCAD 卡在命令行，COM 失效",
     "action": "cad_recover 发 ESC；仍失败则结束实例重开"},
]

TOOLS = [
    {"name": "cad_draw",
     "description": "在 AutoCAD 中绘制国标二维图并另存 DWG。spec 含 meta/part/entities/dims；也可用 spec_path 从 JSON 文件读。标注自动写入实际值（图面长度×比例）。",
     "inputSchema": {"type": "object", "properties": {
         "spec": {"type": "object", "description": "图纸 spec：meta(含 sheet/scale/frame/title_fields/zones/centering_marks/revision_block)、part、entities、dims"},
         "spec_path": {"type": "string", "description": "spec JSON 文件路径（与 spec 二选一）"},
         "out": {"type": "string", "description": "输出 DWG 绝对路径"}},
         "required": ["out"]}},
    {"name": "cad_verify",
     "description": "回读 DWG 校验：实体计数、图层/样式、标注显示值与测量值、文字重叠、出框、DXF 审计，返回 PASS/CHECK。",
     "inputSchema": {"type": "object", "properties": {
         "dwg": {"type": "string"},
         "expect": {"type": "array", "items": {"type": "number"}, "description": "期望标注显示值(mm)列表"},
         "frame": {"type": "array", "items": {"type": "number"}, "description": "内框 [x0,y0,x1,y1]，默认 A3 (25,5,415,292)"},
         "page": {"type": "array", "items": {"type": "number"}, "description": "页面 [x0,y0,x1,y1]，默认 A3 (0,0,420,297)"},
         "out": {"type": "string", "description": "可选：校验 JSON 输出路径"}},
         "required": ["dwg"]}},
    {"name": "cad_pdf",
     "description": "把 DWG 导出 PDF（DWG To PDF.pc3，自动匹配 A3 纸张）。",
     "inputSchema": {"type": "object", "properties": {
         "dwg": {"type": "string"}, "pdf": {"type": "string"}}, "required": ["dwg"]}},
    {"name": "cad_dxf",
     "description": "把 DWG 导出 DXF（ezdxf 可读），用于几何数值核对。",
     "inputSchema": {"type": "object", "properties": {
         "dwg": {"type": "string"}, "dxf": {"type": "string"}}, "required": ["dwg"]}},
    {"name": "cad_png",
     "description": "把 DWG 导出 PNG 预览（PublishToWeb PNG.pc3），用于目视核查。",
     "inputSchema": {"type": "object", "properties": {
         "dwg": {"type": "string"}, "png": {"type": "string"}}, "required": ["dwg"]}},
    {"name": "cad_selftest",
     "description": "端到端自检：画 A3 图框+标题栏+3 个 1:3 标注+剖面线，回读断言显示值/重叠/出框/DXF。",
     "inputSchema": {"type": "object", "properties": {
         "out": {"type": "string", "description": "可选：自检 DWG 输出路径"}}}},
    {"name": "cad_recover",
     "description": "AutoCAD 卡命令行时恢复：读 CMDACTIVE 并发 ESC，返回前后状态。",
     "inputSchema": {"type": "object", "properties": {}}},
    {"name": "cad_doctor", "description": "环境自检：服务路径/hash/版本、pylibs、依赖、AutoCAD 注册、MCP 配置、错误码 hints。",
     "inputSchema": {"type": "object", "properties": {}}},
    {"name": "cad_parts", "description": "列出内置零件、实体、标注类型与 meta 版式开关。",
     "inputSchema": {"type": "object", "properties": {}}},
]


def _app(visible=True):
    import win32com.client
    app = win32com.client.dynamic.Dispatch("AutoCAD.Application.25")
    try:
        app.Visible = visible
    except Exception:
        pass
    return app


def _new_doc(app):
    last = None
    for _ in range(6):
        try:
            return app.Documents.Add()
        except Exception as e:
            last = e
            time.sleep(2)
    raise RuntimeError("新建图形失败: %s" % last)


def _open_doc(app, path, readonly=False):
    last = None
    for _ in range(6):
        try:
            return app.Documents.Open(os.path.abspath(path), readonly)
        except Exception as e:
            last = e
            time.sleep(2)
    raise RuntimeError("打开 DWG 失败: %s" % last)


def _load_spec(args):
    spec = args.get("spec")
    if spec is None and args.get("spec_path"):
        with open(os.path.abspath(args["spec_path"]), encoding="utf-8") as f:
            spec = json.load(f)
    if isinstance(spec, str):
        spec = json.loads(spec)
    if not isinstance(spec, dict):
        raise ValueError("spec 缺失：请给 spec 对象或 spec_path")
    return spec


def tool_draw(args):
    spec = _load_spec(args)
    out = os.path.abspath(args["out"])
    app = _app(True)
    doc = _new_doc(app)
    try:
        stat = render.draw_spec(doc, spec)
        saved = render.save(doc, out)
        stat.update(saved)
        stat["server_version"] = VERSION
        return stat
    finally:
        try:
            doc.Close(False)
        except Exception:
            pass


def tool_verify(args):
    dwg = os.path.abspath(args["dwg"])
    expect = args.get("expect") or []
    frame = tuple(float(v) for v in (args.get("frame") or (25.0, 5.0, 415.0, 292.0)))
    page = tuple(float(v) for v in (args.get("page") or (0.0, 0.0, 420.0, 297.0)))
    app = _app(True)
    doc = _open_doc(app, dwg, True)
    try:
        time.sleep(2)
        rep = verify.verify_doc(doc, frame=frame, expect=expect, page=page)
        rep["dwg"] = dwg
    finally:
        try:
            doc.Close(False)
        except Exception:
            pass
    if args.get("out"):
        open(os.path.abspath(args["out"]), "w", encoding="utf-8").write(json.dumps(rep, ensure_ascii=False, indent=2))
    return rep


def _apply_config(doc, config):
    """设置打印设备后读取该设备的纸张名列表（顺序不能反）。"""
    lo = None
    for _ in range(10):
        try:
            lo = doc.ActiveLayout
            break
        except Exception:
            time.sleep(2)
    cerr = None
    if lo is not None:
        for _ in range(6):
            try:
                lo.ConfigName = config
                break
            except Exception as e:
                cerr = str(e)[:120]
                time.sleep(2)
    names = []
    if lo is not None:
        for src in (lo, doc.Plot):
            try:
                names = [str(x) for x in src.GetCanonicalMediaNames()]
                if names:
                    break
            except Exception:
                continue
    return lo, names, cerr


def _pick_media(names, prefer):
    for want in prefer:
        for n in names:
            if want.lower() in n.lower():
                return n
    return None


def tool_pdf(args):
    dwg = os.path.abspath(args["dwg"])
    pdf = os.path.abspath(args.get("pdf") or os.path.splitext(dwg)[0] + ".pdf")
    app = _app(True)
    doc = _open_doc(app, dwg, True)
    try:
        time.sleep(4)
        lo, names, cerr = _apply_config(doc, "DWG To PDF.pc3")
        if lo is None:
            raise RuntimeError("取 ActiveLayout 失败")
        media = _pick_media(names, ["ISO_A3_(420.00_x_297.00_MM)", "ISO_A3", "A3", "420"])
        seterr = None
        if media:
            for _ in range(4):
                try:
                    lo.CanonicalMediaName = media
                    break
                except Exception as e:
                    seterr = str(e)[:120]
                    time.sleep(1)
        after = None
        try:
            after = str(lo.CanonicalMediaName)
        except Exception:
            pass
        try:
            lo.PlotType = 1
            lo.CenterPlot = True
            lo.UseStandardScale = True
            lo.StandardScale = 0
        except Exception:
            pass
        try:
            doc.Plot.QuietErrorMode = True
        except Exception:
            pass
        if os.path.exists(pdf):
            os.remove(pdf)
        doc.Plot.PlotToFile(pdf, "DWG To PDF.pc3")
        for _ in range(60):
            time.sleep(2)
            if os.path.exists(pdf) and os.path.getsize(pdf) > 20000:
                break
        return {"pdf": pdf, "bytes": os.path.getsize(pdf) if os.path.exists(pdf) else 0,
                "media": media, "media_after": after, "media_candidates": names[:12],
                "config_error": cerr, "media_set_error": seterr}
    finally:
        try:
            doc.Close(False)
        except Exception:
            pass


def tool_dxf(args):
    dwg = os.path.abspath(args["dwg"])
    dxf = os.path.abspath(args.get("dxf") or os.path.splitext(dwg)[0] + ".dxf")
    app = _app(True)
    doc = _open_doc(app, dwg, False)
    try:
        time.sleep(2)
        if os.path.exists(dxf):
            os.remove(dxf)
        doc.SaveAs(dxf, 65)
        return {"dxf": dxf, "bytes": os.path.getsize(dxf) if os.path.exists(dxf) else 0}
    finally:
        try:
            doc.Close(False)
        except Exception:
            pass


def tool_png(args):
    dwg = os.path.abspath(args["dwg"])
    png = os.path.abspath(args.get("png") or os.path.splitext(dwg)[0] + ".png")
    app = _app(True)
    doc = _open_doc(app, dwg, True)
    try:
        time.sleep(4)
        lo = doc.ActiveLayout
        names = []
        try:
            names = [str(x) for x in lo.GetCanonicalMediaNames()]
        except Exception:
            names = []
        try:
            lo.PlotType = 1
            lo.CenterPlot = True
            lo.UseStandardScale = True
            lo.StandardScale = 0
        except Exception:
            pass
        if os.path.exists(png):
            os.remove(png)
        try:
            doc.Plot.PlotToFile(png, "PublishToWeb PNG.pc3")
        except Exception as e:
            raise RuntimeError("PNG PlotToFile 失败: %s" % e)
        for _ in range(60):
            time.sleep(2)
            if os.path.exists(png) and os.path.getsize(png) > 5000:
                break
        return {"png": png, "bytes": os.path.getsize(png) if os.path.exists(png) else 0,
                "media_candidates": names[:8],
                "note": "PNG 走 PublishToWeb PNG.pc3 默认纸张；尺寸由该打印机决定"}
    finally:
        try:
            doc.Close(False)
        except Exception:
            pass


def tool_selftest(args):
    out = os.path.abspath(args.get("out") or os.path.join(CAD, "tmp", "cad_selftest.dwg"))
    spec = {
        "meta": {"title": "自检图", "drawing_no": "SELFTEST-1.0.1", "designer": "selftest",
                 "date": "2026-12-31", "scale": "1:3", "scale_denominator": 3,
                 "material": "Q235", "sheet": {"size": "A3"}, "frame": True},
        "entities": [
            {"type": "line", "p1": [100, 100], "p2": [200, 100], "layer": "GB-粗实线"},
            {"type": "circle", "c": [300, 150], "r": 10, "layer": "GB-粗实线"},
            {"type": "polyline", "points": [[250, 200], [300, 200], [300, 240], [250, 240], [250, 200]],
             "closed": True, "layer": "GB-细实线"},
            {"type": "hatch", "pattern": "ANSI31", "scale": 1.0,
             "loops": [[[250, 200], [300, 200], [300, 240], [250, 240], [250, 200]]],
             "layer": "GB-剖面线"},
            {"type": "text", "text": "自检中文 Ø60", "p": [150, 60], "h": 3.5, "layer": "GB-文字"},
        ],
        "dims": [
            {"type": "linear", "p1": [100, 100], "p2": [200, 100], "at": [150, 85], "angle": 0},
            {"type": "diameter", "c": [300, 150], "r": 10, "angle": 45},
            {"type": "linear", "p1": [350, 100], "p2": [350, 150], "at": [370, 125], "angle": 90},
        ],
    }
    res = tool_draw({"spec": spec, "out": out})
    rep = tool_verify({"dwg": out, "expect": [300.0, 60.0, 150.0]})
    checks = {
        "dims_display_ok": not rep.get("expected_unmatched"),
        "no_text_overlap": not rep.get("text_overlaps"),
        "inside_frame": not rep.get("outside_frame"),
        "dxf_audit_ok": rep.get("dxf_audit", {}).get("errors") == 0,
        "hatch_ok": not res.get("warnings"),
    }
    verdict = "PASS" if all(checks.values()) else "CHECK"
    return {"verdict": verdict, "checks": checks, "draw": {k: res.get(k) for k in
            ("entities", "drawn_entities", "drawn_dims", "dim_scale_effective", "probe_measurement", "warnings", "saved")},
            "dim_scale_effective": bool(res.get("dim_scale_effective")),
            "verify": {k: rep.get(k) for k in ("verdict", "entity_count", "text_overlaps", "outside_frame",
                                               "margin_annotations", "expected_unmatched", "dxf_audit", "dims")}}


def tool_recover(_args):
    app = _app(True)
    doc = None
    for _ in range(6):
        try:
            doc = app.ActiveDocument
            if doc is not None:
                break
        except Exception:
            pass
        time.sleep(1)
    before = None
    after = None
    try:
        before = int(doc.GetVariable("CMDACTIVE"))
    except Exception as e:
        before = "error: %s" % e
    if before not in (0,) and doc is not None:
        try:
            doc.SendCommand("\x1b\x1b")
            time.sleep(1.5)
        except Exception:
            pass
    try:
        after = int(doc.GetVariable("CMDACTIVE"))
    except Exception as e:
        after = "error: %s" % e
    return {"cmdactive_before": before, "cmdactive_after": after,
            "recovered": after == 0, "hint": "若 after 仍非 0，结束我方自动化 acad 实例后重开"}


def tool_doctor(_args):
    import winreg, importlib.util
    rep = {"server_version": VERSION, "server_path": os.path.abspath(__file__),
           "server_sha256": hashlib.sha256(open(__file__, "rb").read()).hexdigest()[:16],
           "python": sys.version.split()[0],
           "deps": {m: bool(importlib.util.find_spec(m)) for m in ["ezdxf", "win32com", "pythoncom", "pypdf", "PIL"]},
           "env": env.report()}
    try:
        with winreg.OpenKey(winreg.HKEY_CLASSES_ROOT, r"AutoCAD.Application\CurVer") as k:
            rep["autocad_curver"] = winreg.QueryValueEx(k, "")[0]
    except Exception as e:
        rep["autocad_curver_error"] = str(e)[:100]
    cfg = os.path.join(os.path.expanduser("~"), ".dsh", "profiles", "desktop", "cordis.patch.yml")
    rep["mcp_configured"] = os.path.exists(cfg) and "mcp-autocad-gb" in open(cfg, encoding="utf-8", errors="ignore").read()
    rep["hints"] = HINTS
    rep["verdict"] = "OK" if rep.get("autocad_curver") and all(rep["deps"].values()) else "ATTENTION"
    return rep


def tool_parts(_args):
    return {"parts": ["flange", "shaft"],
            "entities": ["line", "circle", "arc", "polyline", "solid", "text", "mtext", "hatch"],
            "dims": ["linear", "aligned", "diameter", "radial", "angular"],
            "meta_options": ["title_fields", "zones", "centering_marks", "revision_block", "frame", "scale", "scale_denominator"],
            "notes": ["标注自动写 TextOverride=图面长度×比例（1:3 时图面 100 显示 300）",
                      "hatch 需闭合且在图框内，否则跳过并返回 warnings"]}


def call_tool(name, args):
    if name == "cad_parts":
        r = tool_parts(args)
    elif name == "cad_draw":
        r = tool_draw(args)
    elif name == "cad_verify":
        r = tool_verify(args)
    elif name == "cad_pdf":
        r = tool_pdf(args)
    elif name == "cad_dxf":
        r = tool_dxf(args)
    elif name == "cad_png":
        r = tool_png(args)
    elif name == "cad_selftest":
        r = tool_selftest(args)
    elif name == "cad_recover":
        r = tool_recover(args)
    elif name == "cad_doctor":
        r = tool_doctor(args)
    else:
        raise ValueError("unknown tool " + str(name))
    return {"content": [{"type": "text", "text": json.dumps(r, ensure_ascii=False)}]}


def handle(msg):
    method = msg.get("method"); mid = msg.get("id")
    if method == "initialize":
        return {"jsonrpc": "2.0", "id": mid, "result": {"protocolVersion": PROTOCOL, "capabilities": {"tools": {}}, "serverInfo": SERVER_INFO}}
    if method in ("notifications/initialized", "initialized"):
        return None
    if method == "ping":
        return {"jsonrpc": "2.0", "id": mid, "result": {}}
    if method == "tools/list":
        return {"jsonrpc": "2.0", "id": mid, "result": {"tools": TOOLS}}
    if method == "tools/call":
        p = msg.get("params") or {}
        try:
            return {"jsonrpc": "2.0", "id": mid, "result": call_tool(p.get("name"), p.get("arguments") or {})}
        except Exception as e:
            return {"jsonrpc": "2.0", "id": mid, "result": {"content": [{"type": "text", "text": "ERROR: %s" % e}], "isError": True}}
    if mid is None:
        return None
    return {"jsonrpc": "2.0", "id": mid, "error": {"code": -32601, "message": "method not found"}}


def main():
    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue
        try:
            msg = json.loads(line)
        except Exception:
            continue
        try:
            resp = handle(msg)
        except Exception:
            resp = {"jsonrpc": "2.0", "id": msg.get("id"), "error": {"code": -32603, "message": traceback.format_exc()}}
        if resp is not None:
            sys.stdout.write(json.dumps(resp, ensure_ascii=False) + "\n"); sys.stdout.flush()


if __name__ == "__main__":
    main()
