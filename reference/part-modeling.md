# 参数化零件建模

适用于板件、支架、法兰、壳体、安装座。长度单位 mm；数值字段可写表达式。

## 1. 先算，再建

开工前写下四样东西：

- **参数与范围**：`L=80`（40..200）、`wall=3`（2..6）。SolidCraft 不校验参数范围，
  参数表里的注释就是给用户看的唯一约束。避免任何尺寸在全范围内能到 0（草图点会留在原侧，下次改值就翻面）。
- **放置**：零件居中在原点，阵列/镜像才能直接用 `XY`/`XZ`/`YZ`。
- **每个特征 + 每个边/面拾取点的世界坐标**：例如居中盒体的竖直棱边中点是 `[w/2, d/2, h/2]`。
- **预期体积与包围盒**：解析式，精度到 0.1%。

## 2. 草图：平面、id、自由度

平面坐标约定：

| `plane` | 草图 x | 草图 y | 法向（+distance） |
|---|---|---|---|
| `XY` | +X | +Y | +Z |
| `XZ` | +X | −Z | +Y |
| `YZ` | +Y | +Z | +X |
| `{plane, offset}` | 同上 | 同上 | 沿法向平移 offset |

`XZ` 的 y 是 **−Z**：在前壁（−Y）画 z=20 的特征，草图 y 写 −20。`offset` 可写表达式，随参数移动。

id 规则（同一条命令脚本里可以直接用）：

- 每张草图按类型从 1 编号：`l1`、`c1`、`a1`、`p1`。
- 点：`p1`、`l1.start`、`l1.end`、`c1.center`、`a1.center`，原点是 `"origin"`。
- `sketch.rectangle.center` 生成 `l1..l6`、`p1..p5`（p5 是中心），并返回 `sides`/`corners`。
- 圆只生成 `c1` 与 `c1.center`，没有 `p` 点。
- 约束可能追加构造线，吃掉下一个 `l` 号；拿不准就一次只发一条再读 `created`。

自由度：

- `rectangle.center` + 宽高尺寸 + 中心在原点 ⇒ dof 0。再补到原点的尺寸会报
  `that dimension is already determined by ...`，除非加 `driven: true`。
- 自由矩形（`rectangle.two_point`）需要两个方向尺寸。
- 槽 `slot.overall` 建完还差 3 个自由度：用 `origin` 到 `a1.center` 的水平/垂直、
  `origin` 到 `a2.center` 的垂直（沿 Y 的槽把最后一条换成 `a2.center` 的水平，否则过约束）。
- 留自由度的草图改参数后可能"合法地"翻面或变形：不报错，体积也可能不变。交付前每张草图都要 dof 0。

## 3. 特征

| 命令 | 关键参数 | 陷阱 |
|---|---|---|
| `solid.extrude` | `distance`（可 `through_all`、`direction`、`to`/`from`） | 默认拉伸**所有**区域，内环当孔：同心圆得到圆环；第三个圆变成独立圆片，要 `profiles` 指定 |
| `solid.box` | `length/width/height` + `center` 或 `corner` | 最快搭毛坯；`body_name` 命名体 |
| `solid.cylinder` | `radius`/`diameter`、`height`、`base`、`axis` | 必须显式给 `operation` |
| `solid.fillet` / `solid.chamfer` | `edges:[[x,y,z]]` + `radius`/`distance` | 拾取吸附**最近**边；一条拾取吃掉整条相切链 |
| `solid.shell` | `faces:[[x,y,z]]` 或面名、`thickness` | 放样/扫掠体被拒绝；先圆角后抽壳（例外：被移除面的边、两曲面之间的圆角）|
| `solid.pattern.rectangular` / `solid.pattern.circular` | `features`、方向、`count` | count 必须整数 1..1000；镜像/阵列特征不能再被阵列 |

常用顺序：**先外形（拉伸/布尔）→ 外轮廓圆角 → 抽壳 → 孔/槽切除 → 孔口倒角**。
每个 join 都要在它要保留的开口之前：后 join 会填掉先 cut 的孔。

## 4. 表达式

可用：`+ - * / ^ %`、`sin cos tan asin acos atan atan2`、`sqrt abs min max floor ceil round trunc exp ln log log10 pow sign hypot`、常数 `pi`、单位。

没有 `if`，没有比较运算。分段逻辑用 `floor`、`mod`、`min`、`max`、`sign` 拼。

## 5. 已实跑示例

- `examples/01-plate-4-counterbore`：参数化板 + 四角 R5 + 2×2 沉孔。体积 23335.17 mm³，22 面。
  `L=120` 时体积 35335.2 mm³，孔随参数走。
- `examples/02-bolt-circle-flange`：`solid.cylinder` 切一个孔 + `solid.pattern.circular`，
  半径与数量都跟参数。体积 81005.97 mm³。
- `examples/03-enclosure-shell`：盒体抽壳后在前壁用 `XZ` + `offset` 草图开窗。体积 59062.50 mm³，dof 0。
- `examples/04-l-bracket`：两块 box join + 两个孔。体积 69852.61 mm³。

## 6. 阶段验证

```bash
python3 scripts/run.py examples/01-plate-4-counterbore/build.json --strict
```

输出逐条：失败步骤、特征告警、未约束草图、每个体的体积/面数/包围盒。体积对不上就是几何不对，
不要因为命令返回 ok 就继续。
