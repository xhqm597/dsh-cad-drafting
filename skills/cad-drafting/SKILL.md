---
name: cad-drafting
description: 在 AutoCAD 2025 中按中国国标（GB）绘制、校验并导出二维机械图。用于零件图/示意图出图、图纸回读校验、DWG 转 PDF，以及需要长仿宋、GB 图框标题栏、GB 标注样式的场合。
---

# CAD 国标出图（cad-drafting）

## 何时使用
- 用户要求「在 CAD 里画图 / 出 DWG」，且需要国标样式（图幅、图框、标题栏、长仿宋、GB 标注）。
- 需要把已有 DWG 做回读校验（尺寸、样式、文字重叠、出框、DXF 审计）。
- 需要把 DWG 导出 A3 PDF。

## 可用工具（MCP：autocadgb）
| 工具 | 作用 | 关键参数 |
|---|---|---|
| cad_doctor | 环境自检（不启动 CAD） | 无 |
| cad_draw | 绘图并另存 DWG | spec, out |
| cad_verify | 回读校验 | dwg, expect(标注值 mm 列表), out |
| cad_pdf | 导出 A3 PDF | dwg, pdf |
| cad_parts | 列出零件/实体/标注类型 | 无 |

## 固定流程
1. 先 cad_doctor，确认 verdict=OK（AutoCAD 注册 + 依赖齐全）。
2. 组织 spec：meta 定图幅/比例/标题栏；part 用 flange/shaft，或 entities+dims 描述任意二维图。
3. cad_draw 出图 → 记下返回的 entities 数量与 saved 路径。
4. cad_verify 校验：必须 verdict=PASS（text_overlaps 空、outside_frame 空、expected_unmatched 空、dxf_audit.errors=0）。
5. cad_pdf 导出 PDF，确认 bytes > 20 KB。
6. 交付时附 spec、DWG、PDF 与校验 JSON，并声明哪些尺寸来自数据源、哪些是示意值。

## spec 要点
- 坐标单位为图面 mm；meta.scale 写比例（如 "1:4"），DIMLFAC 自动取分母，标注显示实际 mm。
- entities.type：line / circle / arc / polyline / solid / text / mtext / hatch。
- dims.type：linear / aligned / diameter / radial / angular；**angle 单位是度**（0=水平，90=竖直）。
- 图层固定：GB-粗实线 / GB-细实线 / GB-虚线 / GB-点画线 / GB-尺寸 / GB-文字 / GB-剖面线 / GB-图框。
- 标题栏 meta：title / drawing_no / material / scale / designer / date / company；标题建议 ≤12 字，过长会与图号挤压。

## 硬性约束（违反会导致返工）
- 不允许只画不验：没有 cad_verify=PASS 不得宣称完成。
- 不允许把示意图的结构厚度、孔位细节当制造尺寸；交付说明必须标注「示意」。
- 不允许在用户生产图上直接绘制：一律新建文档并另存。
- 不允许用 PDF 文本抽取代替 Measurement 判定尺寸；以回读测量值为准。
- 标注样式必须固化为 GB_DIMSTD（脚本已内置 -DIMSTYLE 保存步骤），否则字高会退回 0.18。

## 失败处置
- cad_draw 报 Dispatch 失败：确认 AutoCAD 能正常启动、DSH 具备完整文件权限。
- cad_verify 报 RPC 拒绝：间隔数秒重试；AutoCAD 忙时所有属性读写都要重试。
- verdict=CHECK：按 text_overlaps 挪动文字、按 outside_frame 调整位置，再重验。
