# dsh-cad-drafting

Draw, verify and export GB-standard 2D mechanical drawings inside AutoCAD 2025, as five MCP tools plus a `cad-drafting` skill for DeepSeek Harness.

## What you get

| Tool | Purpose |
|---|---|
| `cad_doctor` | Environment self-check (dependencies, AutoCAD registration, install paths). |
| `cad_draw` | Draw a drawing from a JSON spec (flange, shaft, or generic entities and dimensions) and save a native DWG with a GB frame, title block, long-Fangsong text and GB dimension style. |
| `cad_verify` | Reopen the DWG and report entity counts, measured dimensions, text overlaps, out-of-frame text and DXF audit errors. |
| `cad_pdf` | Export the DWG to an A3 PDF. |
| `cad_parts` | List supported part, entity and dimension types. |

The bundled skill `cad-drafting` tells the agent when to use them, which spec shape to build, and the verification gate it must pass before claiming success.

## Requirements

- Windows 10/11 x64
- **AutoCAD 2025 full edition** (COM ProgID `AutoCAD.Application.25`)
- Python 3.10+ with `pywin32`, `ezdxf`, `pypdf`, `Pillow` (`pip install -r requirements.txt`)
- DeepSeek Harness 0.3.0-rc.4 or newer, with full file access so AutoCAD can initialize

## Install

**Option A - from npm (recommended)**

~~~powershell
dsh plugin --profile desktop add dsh-cad-drafting
~~~

Then run the bundled setup script once so `cordis.patch.yml` gets this machine's three absolute paths:

~~~powershell
powershell -ExecutionPolicy Bypass -File "$env:USERPROFILE\.dsh\profiles\desktop\node_modules\dsh-cad-drafting\scripts\install.ps1"
~~~

**Option B - from the v1.0.0 release tarball**

~~~powershell
dsh plugin --profile desktop add https://github.com/xhqm597/dsh-cad-drafting/releases/download/v1.0.0/dsh-cad-drafting-1.0.0.tgz
~~~

**Option C - from this repository**

1. Clone or download the repository.
2. Run `powershell -ExecutionPolicy Bypass -File .\scripts\install.ps1` - it detects a real Python (skipping the Windows Store stub), checks `pywin32`/`ezdxf`, and rewrites `__PYTHON__`, `__SERVER__`, `__SKILLS__`.
3. In DSH open **Plugins -> Add plugin** and select the folder.

**Verify**: call `cad_doctor`; expect `verdict: OK`, then draw and verify a sample with `cad_draw` / `cad_verify`.

If your Python lives elsewhere: `install.ps1 -Python C:\Python312\python.exe`.

## Example spec

~~~json
{
  "meta": {"title": "带孔板", "drawing_no": "GEN-001", "material": "Q235", "scale": "1:1",
           "designer": "name", "date": "2026-12-29", "sheet": {"size": "A3"}, "frame": true},
  "entities": [
    {"type": "line", "p1": [60,120], "p2": [260,120], "layer": "GB-粗实线"},
    {"type": "circle", "c": [90,145], "r": 5, "layer": "GB-粗实线"},
    {"type": "text", "text": "2×φ10", "p": [150,105], "h": 3.5, "layer": "GB-文字"}
  ],
  "dims": [
    {"type": "linear", "p1": [60,120], "p2": [260,120], "at": [160,100], "angle": 0},
    {"type": "diameter", "c": [90,145], "r": 5, "angle": 45}
  ]
}
~~~

`angle` is in degrees (0 = horizontal, 90 = vertical). Coordinates are drawing-space millimetres; `meta.scale` sets `DIMLFAC` so dimensions read true values.

## Limitations

- Windows only; needs a licensed AutoCAD full edition. AutoCAD LT has no COM and is not supported.
- Drawings are schematic drafts. Structural thicknesses and hole positions not present in the spec are illustrative and must be reviewed by an engineer.
- The MCP server runs as a separate Python process; keep `requirements.txt` installed for that interpreter.

## 中文说明

在 AutoCAD 2025 中按国标绘制、校验并导出二维机械图，提供五个 MCP 工具与一个 `cad-drafting` 技能。

安装：先运行 `scripts/install.ps1` 自动填入 Python、服务与技能三处绝对路径，再在 DSH 的 **插件 → 添加插件** 选择本目录；随后调用 `cad_doctor` 应返回 `verdict: OK`。

前置：Windows、AutoCAD 2025 完整版、Python 3.10+ 与 `pywin32/ezdxf/pypdf/Pillow`、DSH 完整文件权限。图纸为方案初稿，结构细节须工程师复核。

## License

MIT
