---
name: cad-drafting
description: 在 AutoCAD 2025 中按中国国标（GB）绘制、校验并导出二维机械图。用于零件图/示意图出图、图纸回读校验、DWG 转 DXF/PNG/PDF，以及需要长仿宋、GB 图框标题栏、GB 标注样式与分区编号的场合。
---

# CAD 国标出图（cad-drafting）

## 何时使用
- 用户要求「在 CAD 里画图 / 出 DWG」，且需要国标样式（图幅、图框、标题栏、长仿宋、GB 标注）。
- 需要把已有 DWG 做回读校验（尺寸、样式、文字重叠、出框、DXF 审计）。
- 需要把 DWG 导出 DXF（数值核对）、PNG（目视）或 A3 PDF。

## 可用工具（MCP：autocadgb，1.0.1）
| 工具 | 作用 | 关键参数 |
|---|---|---|
| cad_doctor | 环境自检（不启动 CAD）：服务路径/哈希/版本、pylibs、依赖、AutoCAD、错误码 hints | 无 |
| cad_draw | 绘图并另存 DWG | spec 或 spec_path, out |
| cad_verify | 回读校验 | dwg, expect(显示值 mm 列表), frame, page, out |
| cad_dxf | 导出 DXF | dwg, dxf |
| cad_png | 导出 PNG 预览 | dwg, png |
| cad_pdf | 导出 A3 PDF | dwg, pdf |
| cad_selftest | 端到端自检（图框+3 标注 1:3+剖面线+回读） | out 可选 |
| cad_recover | 卡命令行时发 ESC | 无 |
| cad_parts | 列出零件/实体/标注类型与版式开关 | 无 |

## 固定流程
1. `cad_doctor`：确认 `verdict=OK`、`server_version=1.0.1`、`env.pylibs` 指向真实目录。
2. 需要回归时先 `cad_selftest`，必须 `verdict=PASS`。
3. 组织 spec（大图建议写 JSON 文件，用 `spec_path`）：meta 定图幅/比例/标题栏；part 用 flange/shaft，或 entities+dims 描述任意二维图。
4. `cad_draw` 出图 → 记录 entities、drawn_dims、warnings、saved。
5. `cad_verify` 校验：`verdict=PASS`（text_overlaps 空、outside_frame 空、expected_unmatched 空、dxf_audit.errors=0）。
6. 需要看版式时 `cad_png`；需要数值时 `cad_dxf`；需要交付时 `cad_pdf`（bytes > 20 KB）。
7. 交付附 spec、DWG、PDF/DXF 与校验 JSON，并声明哪些尺寸来自数据源、哪些是示意值。

## spec 要点（1.0.1）
- 坐标单位为图面 mm；`meta.scale`（如 "1:3"）或 `meta.scale_denominator` 决定比例；标注自动写实际值。
- `meta.title_fields` 覆盖标题栏：title / drawing_no / designer / reviewer / date / scale / material / company。
- `meta.zones: true` 画分区编号（1–8 / A–F，页边距）；`centering_marks: true` 画对中符号；`revision_block: true` 画更改栏。默认全关。
- entities.type：line / circle / arc / polyline / solid / text / mtext / hatch。
- hatch 的 loops 必须闭合、面积>0、在图框内，否则跳过并返回 `warnings`。
- dims.type：linear / aligned / diameter / radial / angular；angle 单位为度（0=水平，90=竖直）。
- 图层固定：GB-粗实线 / GB-细实线 / GB-虚线 / GB-点画线 / GB-尺寸 / GB-文字 / GB-剖面线 / GB-图框。

## 硬性约束（违反会导致返工）
- 不允许只画不验：没有 `cad_verify=PASS` 不得宣称完成。
- 不允许把示意图的结构厚度、孔位细节当制造尺寸；交付说明必须标注「示意」。
- 不允许在用户生产图上直接绘制：一律新建文档并另存。
- 不允许用 PDF 文本抽取代替回读测量；以 `cad_verify` 的 display/measurement 为准。
- `dim_scale_effective=false` 时，显示值仍正确（TextOverride），但不要把 `measurement` 当实际尺寸引用。

## 失败处置
- Dispatch 失败（0x80080005 / -2146959355）：AutoCAD 未运行或被 MCP 独占；不要在 MCP 外再 Dispatch。
- 卡在命令行（`<unknown>.Add/.Count`）：先 `cad_recover` 发 ESC；仍失败则结束我方自动化实例后重开。
- `cad_verify` 报 RPC 拒绝：间隔数秒重试；AutoCAD 忙时所有属性读写都要重试。
- verdict=CHECK：按 text_overlaps 挪字、按 outside_frame_detail 调位置（margin_annotations 属正常页边距标注）；hatch 缺失看 warnings。
