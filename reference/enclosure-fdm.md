# FDM 外壳（拓竹 / Bambu Studio）

## Overview

一个可打印外壳 = 底盒 + 盖，两个零件各自平放打印，不需要支撑。所有尺寸先由板子推出：

```text
腔体   = 板尺寸 + 2 × 侧间隙
外形   = 腔体 + 2 × 壁厚
盖板   = 外形（同轮廓，圆角一致）
盖塞环 = 腔体 − 2 × 装配间隙，高 3 mm
```

本页数字来自 `examples/08-enclosure-fdm`（ESP32 DevKit V1），每个值都由 `scripts/verify.py` 重建比对。

## Before the first call

1. 确认板子型号与三个尺寸：长、宽、最高元件（USB 座、排针、模块）。
   DevKit V1 30 pin：54.4 × 27.9 mm、板厚 1.6 mm、USB-C 在短边、天线在另一端。
2. 确认打印方向：底盒底面朝下；盖板**外表面朝下**、塞环朝上。
3. 确认热床尺寸，单件不超过 250 × 250（P1S/X1C）；本例外形 59.4 × 32.9，两个一起放得下。
4. 写下预期体积（见本页公式），不要"看着差不多"。

## 关键参数（先定，再建）

| 参数 | 建议值 | 说明 |
|---|---|---|
| 侧间隙 `clr` | 0.5 mm/边 | 板放进腔体；打印件普遍 +0.1~0.2，取 0.5 稳妥 |
| 壁厚 `wall` | 2.0 mm | 0.4 喷嘴 5 圈，足够刚度 |
| 底厚 `floor_t` | 2.0 mm | 与壁同厚，避免底部鼓包 |
| 支撑高度 `stand` | 5 mm | 板下有排针时改成 11 mm |
| 圆角 `r` | 3 mm | 竖直外角，抗翘、手感好 |
| 盖塞间隙 `fit` | 0.2 mm/边 | 小于 0.15 装不进，大于 0.3 会松 |
| 通风槽 | 3 × 8 mm | 竖槽，桥接短，免支撑 |

> 参数名不能叫 `floor`：它是表达式函数名，`parameters.add` 会拒绝。

## Build

底盒（`examples/08-enclosure-fdm/base.json`）：

1. 外形矩形拉伸 `H`，四个竖边圆角 `r`。
2. 腔体矩形从 `floor_t` 高度向上整体切除 —— **不要用 `solid.shell`**：抽壳会给内角自动加圆角，
   腔体尺寸就不再等于"板 + 间隙 + 壁厚"，验算对不上。
3. 四个 Ø4 支撑柱（板角下方）join。
4. USB 口：`YZ` 平面 + `offset:-(bw/2+clr+wall)`，矩形居中在 `z = usb_z0 + usb_h/2`，切除 3 mm。
5. 长边通风槽：`XZ` 平面 + `offset:±(bd/2+clr+wall)`，每边 3 个，切除 3 mm。

盖（`lid.json`）：

1. 盖板：外形矩形拉伸 `plate_t`，四角圆角 `r`。
2. 塞环：同一 `XY` 平面 + `offset:"plate_t"`，两个同心矩形（外 = 腔体 − `fit`，内 = 外 − 2 × `wall`），
   拉伸 `ring_h` 并 `join`。两个矩形之间就是环。

### 平面方向的两个坑（本轮真撞到）

- **带偏移的平面，切除方向可能朝外。** 在 `XZ`/`YZ` 上 `offset` 为正时，`direction:"positive"` 的切除
  落在材料外，命令仍返回成功，只给一条 warning：
  `the cut removes no material; check where its profile lies, the direction and the distance`。
  正偏移用 `direction:"negative"`，负偏移用 `"positive"`；**永远看这条 warning**。
- **`XZ` 的草图 y 是 −Z。** 想在 `z=7.2` 开孔，草图 y 写 `−7.2`；写成 `+7.2` 会切到零件外面。

## Verify

底盒解析式（方形外形、四角圆角、矩形腔、矩形切口）：

```text
V = Wx·Wy·H − 4r²(1−π/4)H
  − (Wx−2w)(Wy−2w)(H−f)
  − usb_w·usb_h·w − n_slot·slot_w·slot_h·w
  + n_post·π·(d/2)²·stand
```

`examples/08` 的默认值：底盒 **11359.07 mm³ / 51 面**，盖 **4851.87 mm³ / 20 面**；
实测与公式差 0.000%。`scripts/verify.py` 就是按这两个数断言的。

另外必查：

- 每张草图 dof 0（外形、腔体、USB、槽、盖板、塞环）；
- 盖与底盒的间隙：腔体 55.4 × 28.9，塞环外 55.2 × 28.7；
- `snapshot --view top` 看 USB 口与板端是否对齐（体积查不出位置）。

## Finish（拓竹）

```bash
solidcraft-cli run base.json --save esp32_base.sc
solidcraft-cli run lid.json  --save esp32_lid.sc
solidcraft-cli run - --in esp32_base.sc --results --json-out b.json <<'EOF'
{"commands":[
 {"command":"body.print_face","params":{"body":"Body1","point":[0,0,0]}},
 {"command":"body.print_faces","params":{}},
 {"command":"file.export","params":{"path":"esp32_base.3mf","lay_on_print_faces":true}},
 {"command":"file.export","params":{"path":"esp32_base.step"}}
]}
EOF
```

盖板把打印面标在 `z=0`（外表面），塞环自然朝上，不加支撑。

| Bambu Studio | 值 |
|---|---|
| 层高 / 首层 | 0.2 mm / 0.25 mm |
| 墙 / 顶底 | 3 圈 / 4 层 |
| 填充 | 15% gyroid |
| 支撑 | 关闭（本设计无超过 45° 的悬垂） |
| 材料 | PLA 或 PETG；PETG 把 `clr` 加到 0.6、`fit` 加到 0.25 |
| 热床附着 | 底盒大平面可不加 brim；细长件加 5 mm brim |

## Red flags

| 想法 | 改成 |
|---|---|
| "用抽壳做腔体就行" | 用矩形切除，尺寸才和"板 + 间隙"对得上 |
| "间隙给 0.2 更紧凑" | FDM 收缩与挤出胀大：0.4~0.5/边，塞环 0.2/边 |
| "盖子做卡扣" | 卡扣要材料韧性；先用塞环摩擦配合，验证后再升级 |
| "体积对了就是对的" | USB 口、槽的位置只能靠俯视图或 `body_topology` 查 |
| "两个零件放一个 3MF" | 分开导出；`lay_on_print_faces` 会把每个体摆到 Z=0，同文件会重叠 |
