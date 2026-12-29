import os, sys

_ROOT = os.path.dirname(os.path.abspath(__file__))
_PYLIBS = os.path.join(_ROOT, "pylibs")

for _p in [_PYLIBS, os.path.join(_PYLIBS, "win32"), os.path.join(_PYLIBS, "win32", "lib"),
           os.path.join(_PYLIBS, "Pythonwin"), os.path.join(_ROOT, "src")]:
    if os.path.isdir(_p) and _p not in sys.path:
        sys.path.insert(0, _p)

try:
    os.add_dll_directory(os.path.join(_PYLIBS, "pywin32_system32"))
except Exception:
    pass

def out_dir():
    d = os.path.join(_ROOT, "out")
    os.makedirs(d, exist_ok=True)
    return d
