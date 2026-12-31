# -*- coding: utf-8 -*-
"""运行环境引导：定位 pylibs（多候选），注入 win32/pywin32 DLL，供 MCP 服务与脚本共用。

查找顺序：环境变量 AUTOCADGB_PYLIBS -> <root>/pylibs -> <root>/../pylibs -> <root>/../../pylibs。
"""
import os
import sys

_ROOT = os.path.dirname(os.path.abspath(__file__))


def _pylibs_candidates():
    cands = []
    env = os.environ.get("AUTOCADGB_PYLIBS")
    if env:
        cands.append(env)
    here = _ROOT
    for _ in range(3):
        cands.append(os.path.join(here, "pylibs"))
        parent = os.path.dirname(here)
        if parent == here:
            break
        here = parent
    return cands


def _locate_pylibs():
    for c in _pylibs_candidates():
        if c and os.path.isdir(c) and (os.path.isdir(os.path.join(c, "win32")) or os.path.isdir(os.path.join(c, "win32com"))):
            return os.path.abspath(c)
    for c in _pylibs_candidates():
        if c and os.path.isdir(c):
            return os.path.abspath(c)
    return None


PYLIBS = _locate_pylibs()
PYWIN32_SYSTEM32 = os.path.join(PYLIBS, "pywin32_system32") if PYLIBS else None

_paths = []
if PYLIBS:
    _paths += [PYLIBS, os.path.join(PYLIBS, "win32"), os.path.join(PYLIBS, "win32", "lib"),
               os.path.join(PYLIBS, "Pythonwin")]
_paths.append(os.path.join(_ROOT, "src"))
for _p in _paths:
    if os.path.isdir(_p) and _p not in sys.path:
        sys.path.insert(0, _p)

if PYWIN32_SYSTEM32 and os.path.isdir(PYWIN32_SYSTEM32):
    try:
        os.add_dll_directory(PYWIN32_SYSTEM32)
    except Exception:
        pass


def report():
    """返回环境解析结果，供 cad_doctor 打印。"""
    dll = None
    if PYWIN32_SYSTEM32 and os.path.isdir(PYWIN32_SYSTEM32):
        for f in sorted(os.listdir(PYWIN32_SYSTEM32)):
            if f.lower().startswith("pywintypes") and f.lower().endswith(".dll"):
                dll = os.path.join(PYWIN32_SYSTEM32, f)
                break
    return {"root": _ROOT, "pylibs": PYLIBS, "pywin32_system32": PYWIN32_SYSTEM32, "pywintypes_dll": dll}


def out_dir():
    d = os.path.join(_ROOT, "out")
    os.makedirs(d, exist_ok=True)
    return d
