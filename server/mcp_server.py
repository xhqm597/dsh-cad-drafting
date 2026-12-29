# -*- coding: utf-8 -*-
"""MCP 服务（stdio, newline-delimited JSON-RPC）：把 AutoCAD 国标出图能力工具化。

工具：cad_draw / cad_verify / cad_pdf / cad_doctor / cad_parts
由 DSH 的 @deepseek-ai/dsh-mcp-client 以 stdio 启动。
"""
import json, os, sys, time, traceback

HERE = os.path.dirname(os.path.abspath(__file__))
CAD = os.path.dirname(HERE)
sys.path.insert(0, CAD)
sys.path.insert(0, HERE)
import env  # noqa: E402

from autocad_gb import render, verify, gb, parts  # noqa: E402
from autocad_gb.acad import AcadSession  # noqa: E402

SERVER_INFO = {"name": "autocad-gb", "version": "0.2.0"}
PROTOCOL = "2024-11-05"

TOOLS = [
    {"name": "cad_draw",
     "description": "在 AutoCAD 中绘制国标二维图并另存 DWG。spec 含 meta/part/entities/dims；支持 flange、shaft 或通用 entities。",
     "inputSchema": {"type": "object", "properties": {
         "spec": {"type": "object", "description": "图纸 spec：meta(含 sheet/scale/frame)、part、entities、dims"},
         "out": {"type": "string", "description": "输出 DWG 绝对路径"}},
         "required": ["spec", "out"]}},
    {"name": "cad_verify",
     "description": "回读 DWG 校验：实体计数、图层/样式、标注测量值、文字重叠、出框、DXF 审计，返回 PASS/CHECK。",
     "inputSchema": {"type": "object", "properties": {
         "dwg": {"type": "string"},
         "expect": {"type": "array", "items": {"type": "number"}, "description": "期望标注值(mm)列表"},
         "out": {"type": "string", "description": "可选：校验 JSON 输出路径"}},
         "required": ["dwg"]}},
    {"name": "cad_pdf",
     "description": "把 DWG 按 A3 导出 PDF（DWG To PDF.pc3）。",
     "inputSchema": {"type": "object", "properties": {
         "dwg": {"type": "string"}, "pdf": {"type": "string"}}, "required": ["dwg"]}},
    {"name": "cad_doctor", "description": "环境自检：依赖、AutoCAD 注册、字体、目录、MCP 配置。",
     "inputSchema": {"type": "object", "properties": {}}},
    {"name": "cad_parts", "description": "列出内置参数化零件类型与通用实体类型。",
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


def tool_draw(args):
    spec = args.get("spec") or {}
    if isinstance(spec, str):
        spec = json.loads(spec)
    out = os.path.abspath(args["out"])
    app = _app(True)
    doc = None
    for _ in range(6):
        try:
            doc = app.Documents.Add(); break
        except Exception:
            time.sleep(2)
    if doc is None:
        raise RuntimeError("新建图形失败")
    try:
        stat = render.draw_spec(doc, spec)
        saved = render.save(doc, out)
        stat.update(saved)
        return stat
    finally:
        try:
            doc.Close(False)
        except Exception:
            pass


def tool_verify(args):
    dwg = os.path.abspath(args["dwg"])
    expect = args.get("expect") or []
    app = _app(True)
    doc = None
    for _ in range(6):
        try:
            doc = app.Documents.Open(dwg, True); break
        except Exception:
            time.sleep(2)
    if doc is None:
        raise RuntimeError("打开 DWG 失败")
    try:
        time.sleep(2)
        rep = verify.verify_doc(doc, expect=expect)
        rep["dwg"] = dwg
    finally:
        try:
            doc.Close(False)
        except Exception:
            pass
    if args.get("out"):
        open(os.path.abspath(args["out"]), "w", encoding="utf-8").write(json.dumps(rep, ensure_ascii=False, indent=2))
    return rep


def tool_pdf(args):
    dwg = os.path.abspath(args["dwg"])
    pdf = os.path.abspath(args.get("pdf") or os.path.splitext(dwg)[0] + ".pdf")
    app = _app(True)
    doc = None
    for _ in range(6):
        try:
            doc = app.Documents.Open(dwg, True); break
        except Exception:
            time.sleep(2)
    if doc is None:
        raise RuntimeError("打开 DWG 失败")
    try:
        time.sleep(4)
        lo = None
        for _ in range(10):
            try:
                lo = doc.ActiveLayout; break
            except Exception:
                time.sleep(2)
        for _ in range(6):
            try:
                lo.ConfigName = "DWG To PDF.pc3"; break
            except Exception:
                time.sleep(2)
        try:
            lo.CanonicalMediaName = "ISO_A3_(420.00_x_297.00_MM)"
        except Exception:
            pass
        try:
            lo.PlotType = 1; lo.CenterPlot = True; lo.UseStandardScale = True; lo.StandardScale = 0
        except Exception:
            pass
        try:
            doc.Plot.QuietErrorMode = True
        except Exception:
            pass
        if os.path.exists(pdf):
            os.remove(pdf)
        doc.Plot.PlotToFile(pdf, "DWG To PDF.pc3")
        for _ in range(40):
            time.sleep(2)
            if os.path.exists(pdf) and os.path.getsize(pdf) > 20000:
                break
        return {"pdf": pdf, "bytes": os.path.getsize(pdf) if os.path.exists(pdf) else 0}
    finally:
        try:
            doc.Close(False)
        except Exception:
            pass


def tool_doctor(_args):
    import winreg, importlib.util
    rep = {"python": sys.version.split()[0], "deps": {m: bool(importlib.util.find_spec(m))
                                                    for m in ["ezdxf", "win32com", "pythoncom", "pypdf", "PIL"]}}
    try:
        with winreg.OpenKey(winreg.HKEY_CLASSES_ROOT, r"AutoCAD.Application\CurVer") as k:
            rep["autocad_curver"] = winreg.QueryValueEx(k, "")[0]
    except Exception as e:
        rep["autocad_curver_error"] = str(e)[:100]
    rep["server_dir"] = HERE
    rep["server_ok"] = os.path.isfile(os.path.join(HERE, "mcp_server.py"))
    cfg = os.path.join(os.path.expanduser("~"), ".dsh", "profiles", "desktop", "cordis.patch.yml")
    rep["mcp_configured"] = os.path.exists(cfg) and "mcp-autocad-gb" in open(cfg, encoding="utf-8", errors="ignore").read()
    rep["verdict"] = "OK" if rep.get("autocad_curver") and all(rep["deps"].values()) else "ATTENTION"
    return rep


def call_tool(name, args):
    if name == "cad_parts":
        return {"content": [{"type": "text", "text": json.dumps({"parts": ["flange", "shaft"], "entities": ["line", "circle", "arc", "polyline", "solid", "text", "mtext", "hatch"], "dims": ["linear", "aligned", "diameter", "radial", "angular"]}, ensure_ascii=False)}]}
    if name == "cad_draw":
        r = tool_draw(args)
    elif name == "cad_verify":
        r = tool_verify(args)
    elif name == "cad_pdf":
        r = tool_pdf(args)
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