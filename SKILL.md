---
name: solidcraft-automation
description: "SolidCraft CAD 自动化技能：用命令脚本和 MCP 工具完成参数化零件、孔槽/紧固件、圆角抽壳、钣金展开、装配关节与 URDF、工程图出图和交付复核；能力等级以 capabilities.yaml 为准，verified 之外的路线必须人工复核。"
metadata:
  openclaw:
    homepage: "https://github.com/RetireWorker/solidcraft-automation-skill"
    os: ["darwin", "linux", "win32"]
    requires:
      bins: ["solidcraft-cli"]
---

# SolidCraft 自动化技能

SolidCraft 是一个参数化 CAD 内核：设计是一串命令（`parameters.add` → `sketch.*` → `solid.*` → `sheet.*`/`joint.*`/`drawing.*`），
每条命令要么成功，要么带错误文本失败；没有"大概对了"的中间态。这套技能把"用命令建出可交付的零件"固化成流程：
先算数字，再分批建模，每一步用 `measure` 对照自己算出的体积/包围盒，最后导出并复核。

本仓库的每条 `verified` 结论都由 `scripts/verify.py` 在真实 `solidcraft-cli 0.53.0` 上重建验证，
记录在 `docs/evidence/verification.md`。能力等级见 `capabilities.yaml`。

## 快速开始

### 1. 环境自检

```bash
python3 scripts/preflight.py          # cli 版本、命令注册表、冒烟建模、app 是否存在
python3 scripts/verify.py             # 从零重建全部示例并比对体积/面数/关节/文件
```

需要 `solidcraft-cli`（随 SolidCraft.app 安装，或在 PATH 上）。要用 MCP 驱动已打开的 app：

```bash
solidcraft-cli mcp setup --client claude-code   # 或 opencode / cursor / claude-desktop
solidcraft-cli mcp --headless                    # 无界面常驻，供脚本/CI 使用
```

### 2. 用脚本建模（可复现、可入 git）

一个脚本就是 `{"commands":[{command, params}, ...]}`。`solidcraft-cli run` 从零重放它：

```bash
solidcraft-cli run examples/01-plate-4-counterbore/build.json --save plate.sc
solidcraft-cli eval plate.sc                       # 体积、面数、包围盒、草图自由度、特征告警
python3 scripts/run.py examples/01-plate-4-counterbore/build.json --strict
```

`scripts/run.py` 只报告它真正测到的东西：失败的步骤、特征告警、未完全约束的草图、每个体的体积与包围盒。

### 3. 用 MCP 建在用户当前设计里

工具面只有一组核心工具，越大的命令空间越要按关键词过滤：

| 工具 | 用途 | 注意 |
|---|---|---|
| `find_commands` | 按关键词找命令与参数签名 | 不要无过滤列全量命令（>100 KB） |
| `call_command` | 执行单条命令 | 参数先按 schema 校验，错就整条不执行 |
| `batch` | 一串命令，失败整批回滚 | 有 `dry_run`、`expect`、`report` |
| `measure` | 体积/面积/质心/包围盒/面数 | 每阶段必查 |
| `inspect_design` | 参数、时间线错误/告警、体、草图 | 大设计加 `timeline:"summary"` |
| `body_topology` | 面/边坐标，圆柱面半径与轴线 | `faces:"cylinders"` 最省 |
| `skill_reference` | 读 SolidCraft 自带技能文档 | 命令形状的权威来源 |

细节见 `references/mcp-entry.md`（batch 三种结果、expect、回复大小）。

## 核心工作流

| 需求 | 看这里 | 示例 |
|---|---|---|
| 参数化板件、支架、法兰 | `references/part-modeling.md` | `examples/01` `02` `04` |
| 孔、沉孔、沉头孔、螺栓圆周 | `references/holes-fasteners.md` | `examples/01` `02` |
| 圆角、抽壳 | `references/part-modeling.md` | `examples/01` `03` |
| 钣金件、展开图、折弯表、DXF | `references/sheet-metal.md` | `examples/05` |
| 装配、关节、运动、URDF | `references/mechanisms.md` | `examples/06` |
| 工程图、标注、PDF/SVG/DXF | `references/drawings.md` | `examples/07` |
| 验证数字、参数扫描、回归 | `references/verification.md` | `scripts/verify.py` |
| 导出 STEP/STL/3MF、3D 打印摆正 | `references/export-print.md` | `examples/07` |
| 报错文本 → 修法 | `references/errors.md` | — |
| 环境/CLI/版本问题 | `references/troubleshooting.md` | — |

## 建模流程（每个零件都这样走）

1. **先把数字算出来。** 参数、放置（尽量居中在原点）、每个特征、每个边/面拾取点的世界坐标、预期体积与包围盒。
2. **分阶段建。** 一批一个阶段：参数+草图+首特征 → 圆角/抽壳 → 孔/切除/阵列。每阶段后 `measure`，和手算值比。
3. **拾取用坐标，不用序号。** 边/面拾取是最近匹配；远处拾取会被拒绝（超过体尺寸 5%）。
   需要跟随参数的位置一律写成表达式或草图尺寸，不要写死数字。
4. **每张草图 dof 0。** 留自由度的草图改参数后可能翻转，且不会报错；`run.py --strict` 与 `verify.py` 都会拦。
5. **交付前导出并回读。** STEP 回读比体积与面数；工程图 `drawing.check`；3D 打印先 `body.print_face` 再 `lay_on_print_faces`。

## 命令形状速查

长度单位 mm，可写 `"16 in"`；角度写 `"30 deg"`；任何数值字段都可以是引用参数的表达式（`"w/2 - wall - 6"`）。

```json
{"command":"parameters.add","params":{"name":"L","expression":"80 mm"}}
{"command":"sketch.create","params":{"plane":"XY","name":"PlateSketch"}}
{"command":"sketch.draw.dimensioned","params":{"command":"sketch.rectangle.center","params":{"center":[0,0],"corner":[40,25]},"dimensions":{"width":"L","height":"W"}}}
{"command":"sketch.finish","params":{}}
{"command":"solid.extrude","params":{"distance":"T","name":"Plate"}}
{"command":"solid.fillet","params":{"edges":[[40,25,3]],"radius":5,"name":"Corners"}}
{"command":"solid.hole","params":{"position":["32","17","T"],"diameter":3.4,"type":"counterbore","cb_diameter":6.5,"cb_depth":3.3}}
{"command":"solid.pattern.rectangular","params":{"features":["Hole"],"dir1":[-1,0,0],"count1":2,"spacing1":"L - 2*inset","dir2":[0,-1,0],"count2":2,"spacing2":"W - 2*inset"}}
```

草图平面的坐标约定（写错就会镜像或切反）：

| `plane` | 草图 x | 草图 y | 法向（+distance） |
|---|---|---|---|
| `XY` | +X | +Y | +Z |
| `XZ` | +X | −Z | +Y |
| `YZ` | +Y | +Z | +X |

## 验证规则（不可省）

- **体积对齐**手算值，容差 0.1%；面数对齐逻辑值。
- **"成功"不等于"切到了"**：切除没碰到材料也返回成功。体积没变就是没切到。
- **布尔重试告警**（`Boolean retry: ...`）可能留下错误几何而不报错；此时必须验证体积，
  或换"环形轮廓一次拉伸"的建模方式。
- **对称件质心不动**：阵列/镜像后要看俯视截图，或用 `body_topology {"faces":"cylinders"}` 查圆柱孔的位置与轴向范围。
- **参数测试**：`set_parameter` 后必须 `measure` 复测，质心/包围盒按手算移动量核对。

## 能力边界

`capabilities.yaml` 是唯一真源：`verified` 是本轮实跑过的，`pilot` 是命令存在但未验证、
交付前必须人工复核的，`reference_only` 不能无人值守。不要把 `pilot` 当已支持。
