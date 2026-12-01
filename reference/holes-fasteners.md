# 孔与紧固件

## 三种孔

`solid.hole` 的 `type`：

| type | 必填 | 说明 |
|---|---|---|
| `simple`（默认） | `diameter` | 通孔或 `depth` 盲孔 |
| `counterbore` | `cb_diameter` + `cb_depth`，或 `head` + `clearance` | 内六角/圆头螺钉沉孔 |
| `countersink` | `cs_diameter` + `cs_angle`（即使给了 `clearance`） | 沉头螺钉 |

> 未实跑：countersink 与 head 库（ISO 4762 / ISO 7380-1 / ISO 10642）。本轮只验证 simple 与 counterbore。

参数化写法（跟随参数，不写死数字）：

```json
{"command":"solid.hole","params":{"position":["L/2 - inset","W/2 - inset","T"],
  "diameter":3.4,"type":"counterbore","cb_diameter":6.5,"cb_depth":3.3,"name":"Hole"}}
```

- `position` 是孔开始的那个面上的点；孔从**离它最近的面**钻进去。
- 顶面开孔就把位置放在顶面（z = T）；底面开孔放在 z = 0 或更低。
- `depth` 默认通孔。通孔高度给 `T + 2` 之类越过材料的余量，避免零厚度布尔。
- `references: [{edge:[x,y,z], distance}]`（最多两条直边）让孔心跟着边的距离走；
  本轮未验证该路线，孔位用坐标 + 草图尺寸。

## 定位：草图 vs 坐标

两个都能参数化，区别在"跟随谁"：

- **草图打点**（示例 01）：`sketch.create` + `sketch.point` + `origin` 到点的水平/垂直尺寸，
  然后 `solid.hole {"sketch":"HolePts","diameter":...}`。点跟参数，孔跟点，最稳。
- **坐标表达式**：`position:["L/2 - inset","W/2 - inset","T"]`。少一张草图，但只在命令执行时求值。

## 阵列与螺栓圆周

```json
{"command":"solid.cylinder","params":{"diameter":9,"height":"t + 2",
  "base":["bcd/2",0,-1],"operation":"cut","name":"BoltHole"}},
{"command":"solid.pattern.circular","params":{"features":["BoltHole"],"axis":"Z","count":"n","name":"Bolts"}}
```

- 矩形阵列：`dir1`/`dir2` + `count1`/`count2` + `spacing1`/`spacing2`（可写表达式）。
- 圆周阵列：`axis` 可为 `"Z"`、`{origin, dir}`、`{face:[x,y,z]}`。
- `count` 必须是整数（1..1000），分数会报 `a count must be a whole number`。
  需要取整就用 `round(n)`，并且所有用到该数量的地方都用同一个 `round(n)`，否则阵列不居中。
- 圆周阵列的对称件质心不会移动：位置对不对只能看俯视截图或
  `body_topology {"body":"Body1","faces":"cylinders"}` 的 `radius/origin/extent`。

## 体积验算（对照示例）

法兰（`examples/02`）：

```
V = π(R² − r²)t − n·π(d/2)²t
  = π(60² − 30²)·10 − 6·π·4.5²·10 = 81005.97 mm³
```

沉孔板（`examples/01`）：

```
每孔 = π·1.7²·(T − 3.3) + π·3.25²·3.3
V    = L·W·T − 4·r²(1 − π/4)·T − 4·每孔 = 23335.17 mm³
```

算不出解析式时，至少验证"孔数 × 单孔体积"的增量：在无孔模型上量一次，加孔后再量，差值必须对得上。

## 常见错误

| 报错 | 原因 |
|---|---|
| `cs_diameter must be a number or an expression` | countersink 少给了 `cs_diameter`/`cs_angle` |
| `that conflicts with the sketch` | 过约束：对称约束已经让两个圆等径，别再标等径/直径 |
| 孔"成功"但体积不变 | 切在空处；检查 `position` 的 z 与草图平面 |
| `boolean Cut ... planar faces only` | 图元布尔碰到曲面；改用草图轮廓拉伸切除 |
