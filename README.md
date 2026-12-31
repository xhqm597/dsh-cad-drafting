# dsh-cad-drafting

Draw, verify and export GB-standard 2D mechanical drawings inside AutoCAD 2025, as nine MCP tools plus a `cad-drafting` skill for DeepSeek Harness.

## What's new in 1.0.1

| Change | Why it matters |
|---|---|
| Every dimension gets `TextOverride = drawing length x scale` | A 1:3 drawing shows 300 for a 100 mm line even if DIMLFAC never sticks; `dim_scale_effective` tells you whether the style itself is correct too. |
| `cad_doctor` prints server path, SHA-256 prefix, version, resolved pylibs and the loaded `pywintypesXXX.dll` | Ends the "two copies of mcp_server.py" confusion at a glance. |
| `env.py` probes `AUTOCADGB_PYLIBS` -> `<root>/pylibs` -> `../pylibs` -> `../../pylibs` | A published copy no longer fails to import win32com just because pylibs lives one level up. |
| New `cad_dxf`, `cad_png`, `cad_selftest`, `cad_recover` | Numeric geometry read-back, visual preview, one-command regression, and ESC recovery when AutoCAD is stuck at a command prompt. |
| `cad_draw` accepts `spec_path`; `cad_verify` accepts `frame`/`page` | Large specs (35k+ characters) stay in auditable JSON files; zone marks in the margin no longer trigger false CHECK. |
| Title block is configurable (`title_fields`, `zones`, `centering_marks`, `revision_block`) | Coursework title blocks and drawing-zone layouts no longer need hand-drawing with `frame=false`. |
| Hatch loops are validated (closed, non-zero area, inside frame) | A bad loop is skipped with a warning instead of flooding half the sheet. |
| PDF media is chosen from `GetCanonicalMediaNames()` after the plot device is set | A3 export is 420x297 mm instead of Letter; the chosen media name is returned. |

## Tools

| Tool | Purpose |
|---|---|
| `cad_doctor` | Environment self-check: server path/hash/version, pylibs, dependencies, AutoCAD ProgID, MCP config, error-code hints. |
| `cad_draw` | Draw a drawing from an inline `spec` or `spec_path` and save a native DWG. |
| `cad_verify` | Reopen the DWG: entity counts, display vs measured dimensions, text overlaps, outside-frame vs margin text, DXF audit. |
| `cad_dxf` | Export DXF for numeric geometry checks with ezdxf. |
| `cad_png` | Export a PNG preview (PublishToWeb PNG.pc3). |
| `cad_pdf` | Export an A3 PDF (DWG To PDF.pc3, media auto-matched). |
| `cad_selftest` | One-command regression: A3 frame + title block + three 1:3 dimensions + hatch, then read back and PASS/CHECK. |
| `cad_recover` | Read `CMDACTIVE` and send ESC when AutoCAD is stuck at the command line. |
| `cad_parts` | List part/entity/dimension types and meta layout switches. |

## Requirements

- Windows 10/11 x64
- **AutoCAD 2025 full edition** (COM ProgID `AutoCAD.Application.25`); LT has no COM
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

**Option B - from the v1.0.1 release tarball**

~~~powershell
dsh plugin --profile desktop add https://github.com/xhqm597/dsh-cad-drafting/releases/download/v1.0.1/dsh-cad-drafting-1.0.1.tgz
~~~

**Option C - from this repository**

1. Clone or download the repository.
2. Run `powershell -ExecutionPolicy Bypass -File .\scripts\install.ps1`.
3. In DSH open **Plugins -> Add plugin** and select the folder.

**Verify**: call `cad_doctor` (expect `verdict: OK`, `server_version: 1.0.1`), then `cad_selftest` (expect `verdict: PASS`).

## Version 1.0.1 spec additions

- `meta.scale` or `meta.scale_denominator` sets the dimension factor.
- `meta.title_fields` overrides title-block values (`title`, `drawing_no`, `designer`, `reviewer`, `date`, `scale`, `material`, `company`).
- `meta.zones: true` draws zone numbers 1-8 / A-F in the margin; `centering_marks: true` adds centering marks; `revision_block: true` adds a simple change block.
- Hatch loops must be closed and inside the frame, otherwise the hatch is skipped with a `warnings` entry.

## Limitations

- Windows only; needs a licensed AutoCAD full edition.
- Drawings are schematic drafts; structural details not present in the spec are illustrative and must be reviewed by an engineer.
- The MCP server runs as a separate Python process; keep `requirements.txt` installed for that interpreter.

## 中文说明

在 AutoCAD 2025 中按国标绘制、校验并导出二维机械图，提供九个 MCP 工具与一个 `cad-drafting` 技能。

1.0.1 重点：每条标注自动写实际值（图面长度×比例）；`cad_doctor` 输出服务路径/哈希/版本与 pylibs 解析结果；新增 `cad_dxf`、`cad_png`、`cad_selftest`、`cad_recover`；支持 `spec_path`、`frame/page`、标题栏字段与分区编号；剖面线先校验后绘制；PDF 自动匹配 A3 纸张。

安装：`dsh plugin --profile desktop add dsh-cad-drafting`，再运行包内 `scripts/install.ps1` 填三处绝对路径；随后 `cad_doctor` 应返回 OK，`cad_selftest` 应返回 PASS。

## License

MIT
