# 验证记录

- 日期：2026-12-01
- 环境：macOS arm64，SolidCraft `0.53.0`（`solidcraft-cli --version`）
- 方式：每个示例在空临时目录里用 `solidcraft-cli run` 从零重建，`--validation each_feature`，
  然后 `eval` 重新测量，按 `expected.json` 比对。不是读 build 的返回值。

## 总结果

```
$ python3 scripts/verify.py
# solidcraft-cli 0.53.0
PASS 01-plate-4-counterbore
PASS 02-bolt-circle-flange
PASS 03-enclosure-shell
PASS 04-l-bracket
PASS 05-sheet-metal-tray
PASS 06-hinge-urdf
PASS 07-drawing-sheet
PASS 08-enclosure-fdm
8/8 examples pass
```

## 逐例

### 01 参数化板 + 沉孔阵列

| 量 | 实测 | 手算 |
|---|---|---|
| 体积 | 23335.17 mm³ | 23335.2 mm³ |
| 面数 | 22 | 22 |
| 包围盒 | −40..40 × −25..25 × 0..6 | 同 |
| 草图 dof | 0 | 0 |

参数测试：`set_parameter L=120` 后体积 35335.2 mm³，孔仍在四角（与原文档一致）。

### 02 法兰 + 螺栓圆周

| 量 | 实测 | 手算 |
|---|---|---|
| 体积 | 81005.97 mm³ | π(60²−30²)·10 − 6π·4.5²·10 = 81005.97 |
| 面数 | 10 | — |
| 参数 | `n=6` 驱动阵列数量 | — |

### 03 抽壳盒 + 前壁开窗

| 量 | 实测 | 手算 |
|---|---|---|
| 体积 | 59062.50 mm³ | 120·80·40 − 115·75·37.5 − 40·15·2.5 = 59062.5 |
| 面数 | 15 | — |
| 草图 | `Port` dof 0（XZ 平面 + offset + 两个定位尺寸）| — |

过程中撞到两次真实错误，已写进 `reference/errors.md`：
`plane needs x_dir`（对象平面缺方向）与 `that dimension is already determined`（矩形中心已定位后补尺寸）。

### 04 L 形支架

| 量 | 实测 | 手算 |
|---|---|---|
| 体积 | 69852.61 mm³ | 80·50·8 + 80·8·68 − 80·8·8 − 2π·3.3²·8 |
| 面数 | 10 | — |

### 05 钣金托盘

| 量 | 实测 |
|---|---|
| 体积 | 35249.10 mm³ |
| 展开面积（`sheet.flat_pattern` outline，shoelace）| 17555.2 mm² |
| 厚度 × 面积 | 35110.4 mm³（偏差 0.39%，K=0.44 中性层偏移）|
| DXF | `sheet.export_dxf` 10.8 KB，含折弯线/折弯注记 |
| 折弯表 | `sheet.export_bend_table format=json`，4 个折弯区 |

`scripts/verify.py` 对"展开面积 = 期望值"与"体积 ≈ 面积×厚度"两项都做了断言。

### 06 铰链 + URDF

| 量 | 实测 |
|---|---|
| 体 | Frame 48000 mm³、Lid 36000 mm³ |
| 关节 | `Hinge` revolute，limits [0,120] |
| 驱动 45° 后 `joint.list` | `values[0].value = 45.0`，`unit = deg`，`conflicts = []` |
| `dof` | 1（转动副）|
| URDF | 1.7 KB，含 `<robot`、`joint name="Hinge" type="revolute"`、limits |
| 网格 | `hinge-Frame.stl`、`hinge-Lid.stl` 各 9.2 KB |

### 07 工程图

| 量 | 实测 |
|---|---|
| 图纸 | 1 张，4 个标准视图（等轴测/前/右/上）|
| PDF | 68.6 KB，1 页 |
| SVG | 225 KB，含 `<svg`，420×297 mm |
| `drawing.check` | 6 条 `empty_field`（标题栏未填）+ 1 条 `outside_sheet` |

`outside_sheet` 是 `drawing.dimension.from_model` 带入的尺寸跑出图外，`scripts/draw.py` 会把它打印出来 —— 
这条发现本身证明了检查链路有效，不是样例数据。

### 08 ESP32 外壳（拓竹 FDM）

| 量 | 底盒 | 盖 |
|---|---|---|
| 体积 | 11336.51 mm³ | 4817.30 mm³ |
| 面数 | 51 | 24（含塞环 4 个倒角面）|
| 包围盒 | 59.4 × 32.9 × 24 | 59.4 × 32.9 × 5 |
| 草图 dof | 0（外形/腔体/USB/两条槽） | 0（盖板/塞环） |

解析式与实测差 0.000%。过程中撞到两个真实坑，已写入 `reference/enclosure-fdm.md`：
正偏移平面上的切除方向朝外（只给 warning `the cut removes no material`），以及 `XZ` 草图 y = −Z
（USB 口写到 z=−7.2 导致切空）。

导出后另做了两件实测：`body.print_face` 标底面后回读 3MF 顶点，底盒 `z 0~24`、盖 `z 0~5`、
水平投影 59.40 × 32.90（证明 `lay_on_print_faces` 真的躺平了）；配合面用 `model.faces` 读数，
腔体内壁 ±27.7/±14.45 对塞环外壁 ±27.5/±14.25，每边 0.2 mm。

## 命令行与工具面

实跑过的 CLI 子命令：`run`、`eval`、`exec`、`snapshot`、`check`、`commands`、`commands --id`、
`--results`、`--json-out`、`--save`、`--in`、`--validation each_feature`。

实跑过的 MCP 工具（headless 模式）：`find_commands`、`skill_reference`、`pending`、`inspect_design`（经桥接）。

## 没有验证的（按 pilot 处理）

见 `capabilities.yaml`：沉头孔/螺钉头库、边参考孔位、钣金 segments/hem/fold/path_flange、
运动链/齿轮/凸轮/运动算例、手工标注（除 from_model）、BOM/零件序号、多张图纸、GD&T、插件。

Windows 与 Linux 未实跑；CLI 由同一 Swift 代码构建，但路径与字体行为可能不同。
