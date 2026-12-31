![GB drawing with frame, four-hole plate, dimensions and title block](preview.svg)

## What you can do

Drive AutoCAD 2025 from DeepSeek Harness and get native DWG files that follow GB conventions: a GB frame, a 180x56 title block, long-Fangsong text, GB layers and a dimension style that shows true millimetres.

## Toolset

| Tool | Result |
|---|---|
| `cad_doctor` | server path/SHA/version, pylibs resolution, dependency and AutoCAD check |
| `cad_draw` | DWG from an inline spec or `spec_path` |
| `cad_verify` | PASS/CHECK report: display vs measured dimensions, overlaps, outside-frame vs margin text, DXF audit |
| `cad_dxf` | DXF for numeric geometry checks |
| `cad_png` | PNG preview for visual review |
| `cad_pdf` | A3 PDF (420x297 mm) |
| `cad_selftest` | one-command end-to-end regression |
| `cad_recover` | ESC recovery when AutoCAD waits at the command line |
| `cad_parts` | catalogue of parts, entities, dimensions and layout switches |

## What 1.0.1 fixes

- Dimensions always show the real value (`TextOverride`), even when `DIMLFAC` cannot be persisted into the named style.
- `cad_doctor` tells you exactly which `mcp_server.py` is running, so you never debug the wrong copy.
- `env.py` finds `pylibs` one or two levels up, and reports the loaded `pywintypesXXX.dll`.
- Zone numbers in the margin are reported separately from real out-of-frame errors.
- Bad hatch loops are skipped with a warning instead of filling half the sheet.
- PDF media is selected after the plot device is set, producing 420x297 mm output.
