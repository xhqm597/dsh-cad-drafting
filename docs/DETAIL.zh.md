![含图框、四孔板、尺寸与标题栏的国标图](preview.svg)

## 能力概述

在 DeepSeek Harness 中驱动 AutoCAD 2025，直接产出符合国标习惯的原生 DWG：GB 图框、180×56 标题栏、长仿宋文字、GB 图层，以及显示真实毫米值的标注样式。

## 工具集

| 工具 | 产物 |
|---|---|
| `cad_doctor` | 服务路径/哈希/版本、pylibs 解析、依赖与 AutoCAD 检查 |
| `cad_draw` | 由内联 spec 或 `spec_path` 生成 DWG |
| `cad_verify` | PASS/CHECK 报告：显示值与测量值、重叠、出框与页边距文字、DXF 审计 |
| `cad_dxf` | 导出 DXF 供几何数值核对 |
| `cad_png` | 导出 PNG 供目视检查 |
| `cad_pdf` | 导出 A3 PDF（420×297 mm） |
| `cad_selftest` | 一条命令完成端到端回归 |
| `cad_recover` | AutoCAD 卡命令行时发 ESC 恢复 |
| `cad_parts` | 零件/实体/标注类型与版式开关清单 |

## 1.0.1 修复与增强

- 每条标注自动写实际值（TextOverride），即使 DIMLFAC 无法固化到命名样式也不会显示错值。
- `cad_doctor` 明确输出正在运行的 `mcp_server.py` 路径与哈希，避免改错副本。
- `env.py` 支持向上两级查找 pylibs，并报告实际加载的 `pywintypesXXX.dll`。
- 页边距内的分区编号单独归类，不再误判为出框。
- 不合格的剖面线边界被跳过并给出 warning，不再填满半张图。
- PDF 在设置打印设备后再匹配纸张，稳定输出 420×297 mm。
