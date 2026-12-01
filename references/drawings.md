# 工程图

SolidCraft 的图纸是设计文件里的一个文档对象（`.sc` 内），不是独立文件；导出才是 PDF/SVG/DXF/PNG。

## 1. 建图

```json
{"command":"drawing.create","params":{"name":"Cover-DWG","template":"iso-a3-part","standard_views":true}}
```

- 模板：`iso-a3-part`（零件）、`iso-a2-assembly`（装配）；`drawing.template.list` 看全部。
- `standard_views:true` 直接生成 前/上/右/等轴测 四个基视图。
- `projection:"first"` 第一角（国标），默认 `third` 第三角 —— 中国图纸要显式写第一角。

## 2. 视图 id 是随机的，必须两段式

`drawing.create` 的回复里 `sheets[].views[].id` 是 13 位随机串（如 `dgp42vytjwzf9`），
下一次运行就变。所以标注**不可能**和建图写在同一个静态脚本里。正确流程：

1. 跑建图脚本并 `file.save`；
2. 读回：`drawing.list` → `drawing.open {drawing:id}` → `drawing.inspect`，取 `sheets[].views[]`；
3. 用真实 id 生成第二个脚本：`drawing.dimension.from_model {view}`、`drawing.export`、`drawing.check`。

`scripts/draw.py` 把这三步做完了：

```bash
python3 scripts/draw.py cover.sc --create --template iso-a3-part \
    --dimensions --formats pdf,svg
```

它会打印视图数、带入的模型尺寸数、导出的文件大小，以及 `drawing.check` 的发现，并把完整结果写到 `<name>.check.json`。

## 3. 标注

| 命令 | 用途 | 说明 |
|---|---|---|
| `drawing.dimension.from_model` | 把模型草图尺寸带进视图 | **本轮已验证**；可按 `sketch`/`feature`/`body` 过滤 |
| `drawing.dimension.add` | 手工加尺寸 | `kind` 支持 linear/length/angle/radial/cylinder/overall/chain/baseline/ordinate |
| `drawing.dimension.tidy` | 整理尺寸位置 | 带进来的尺寸跑到图外时用 |
| `drawing.hole_callout` | 孔标注（`2× Ø6 THRU`） | 需视图 id 与孔边 |
| `drawing.balloon.add` / `drawing.parts_list` | 零件序号/BOM | **pilot**：本轮未实跑 |
| `drawing.gdt` / `drawing.surface_texture` | 形位公差/表面粗糙度 | **pilot** |

> `drawing.dimension.suggest`、`drawing.dimension.chain`、`drawing.balloon.auto`、`drawing.parts_list`
> 无输入参数（依赖当前选择），在无人值守脚本里不可用。

## 4. 导出

```json
{"command":"drawing.export","params":{"format":"pdf","path":"cover.pdf"}},
{"command":"drawing.export","params":{"format":"svg","path":"cover.svg","sheet":"Sheet 1"}}
```

- `pdf` 可省略 `sheet`（导出全部图纸）；`svg`/`png`/`dxf` 必须给 `sheet` 的 id 或名字。
- 其它选项：`colour`（grey/black_white/rgb/transparent）、`paper`（white/blueprint/prussian_blue）、
  `text:"outlines"`（无字体环境）、`dpi`。
- 路径按**调用方 cwd** 解析；脚本里的相对路径不会落到脚本目录，除非加 `--script-relative`。

## 5. 出图检查

```bash
solidcraft-cli check cover.sc          # 每张图纸跑 drawing.check，有发现时退出码 1
solidcraft-cli check cover.sc --sheet "Sheet 1" --json-out check.json
```

实际发现的类型（本轮实测）：

- `empty_field`：标题栏的 title/number/organization/material/mass/finish 为空；
- `outside_sheet`：尺寸跑到纸外（`from_model` 带入后常见，用 `drawing.dimension.tidy` 或手动挪）；
- `no_view_draws_a_face`：特征的覆盖情况（`coverage` 段）。

**交付前必须看这些发现**：标题栏空着、尺寸出图，图纸就是废的。

## 6. 已实跑示例

`examples/07-drawing-sheet`：参数板（四角沉孔阵列）→ 图纸 → PDF + SVG → `file.save`。
`scripts/verify.py` 断言：PDF 1 页且 >10 KB，SVG 含 `<svg` 与 `mm`，`.sc` 能再次打开并含图纸。

## 7. 陷阱

- `drawing.create` 名字重复会产生第二张图纸（`2 drawings are called X`）；`draw.py` 先列后建，避免重复。
- 图纸存在 `.sc` 里；`file.save` 保存的是当前文档，`.scdwg` 只能打开不能由 `file.save` 写出。
- 视图比例默认取能放下的最大 ISO 5455 比例，图上比例字样要和实际一致；改了图幅要重看。
- 第一角/第三角是图纸属性，不是视图属性；中国项目统一 `projection:"first"`。
