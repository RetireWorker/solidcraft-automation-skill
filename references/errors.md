# 报错 → 修法

按错误原文检索。前几条是本轮实跑撞到的，其余来自 SolidCraft 自带技能文档（同版本）。

## 参数与执行

| 错误原文 | 原因 | 修法 |
|---|---|---|
| `invalid parameters for sketch.create: plane needs x_dir` | 平面写成对象但没有方向 | 用 `"XZ"` + `offset`，或补 `x_dir`/`y_dir` |
| `invalid parameters for file.save: ... .scdwg ... save the design as .sc` | 图纸不是独立文档，存在 `.sc` 里 | 只 `file.save` `.sc`；`.scdwg` 用 `drawing.open` 打开 |
| `drawing.open: drawing must be a drawing's id or name (drawing.list)` | `drawing.open` 不接受空参数 | 先 `drawing.list` 取 id/name |
| `2 drawings are called X: give one's id` | 同名图纸 | 用 `drawing.list` 里的 id；建图前先查重 |
| `drawing.export: sheet is needed` | svg/png/dxf 必须指定图纸 | 加 `"sheet":"Sheet 1"`（pdf 可省）|
| `drawing.inspect is not available right now: open a drawing first` | 打开的设计没顺手打开图纸 | `drawing.open {drawing:id}` 后再 inspect |
| `missing commands array` | `--in` 拿到的不是设计文件（把结果 JSON 当设计了）| `--in` 只接 `.sc`/`.step`；脚本才是命令数组 |
| `a step of the script that fails stops the run` + `{"error":{step,command,error}}` | 脚本在某步失败，什么都没写 | 读 `step` 下标，只修那一步 |

## 草图与特征

| 错误原文 | 原因 | 修法 |
|---|---|---|
| `that dimension is already determined by k3 (Vertical)... add it as a driven (reference) dimension with driven: true` | 过约束 | 删掉冗余尺寸；确实要参考尺寸就 `driven:true` |
| `that conflicts with the sketch: neither entity can move to satisfy it` | 几何上无法同时满足（如对称+等径）| 去掉一条约束 |
| `unknown sketch entity 'p1'` | id 不是这张草图的 | 用 `created` 里的 id；圆心是 `c1.center` |
| `the corner must join exactly two lines` | 对 `rectangle.center` 的角做圆角 | 用 `{a:"l1", b:"l4", radius}` 或 3D `solid.fillet` |
| `... is not available right now: no sketch is being edited` | 草图命令在草图外执行 | 先 `sketch.create` 或 `sketch.edit` |
| `unsupported dimension role for this creator` | 该创建器没有这个尺寸角色 | 查 `sketch.draw.dimensioned` 的角色表 |
| `a count must be a whole number` | 阵列数是小数 | `round(n)`，且所有用到处一致 |
| `the nearest edge is 15.000 mm away` | 拾取点离所有边超过体尺寸 5% | 用几何算出的边中点，别用目测坐标 |
| `an edge is a point [x,y,z], {point} or {body, index}` | 边拾取里写了表达式 | 边拾取只能是纯数字 |
| `<Feature> cannot be patterned or mirrored yet` | 对阵列/镜像结果再阵列 | 阵列原始特征 |

## 布尔与抽壳

| 错误原文 | 原因 | 修法 |
|---|---|---|
| `boolean Cut: the operation failed ... planar faces only` | 图元布尔碰到曲面 | 改用草图轮廓拉伸切除 |
| `offset: only bodies with planes, cylinders, cones, spheres and tori` | 对放样/扫掠体抽壳 | 用小一号的放样体 `operation:cut` 挖空 |
| `Boolean retry: temporary coincident-face separation ...`（warning）| 共面布尔微调 | 体积对得上就无害；对不上就改拓扑（环形轮廓一次拉伸）|
| `tool displacement`（warning）| 同一位置既有 join 又有 cut | 通常体积正确；要消除就合并成一个环形轮廓 |

## 装配

| 错误原文 | 原因 | 修法 |
|---|---|---|
| 驱动返回 `moved:false` + `unconnected` | 链没连到接地件 | 加 `joint.rigid_group` 或关节接回结构 |
| 零件在接合瞬间翻转 180° | 两端 origin 同点同轴没 `flip` | `flip:true` |
| `conflicts` 非空 | 闭合环无法闭合 | 逐个环单独提交，读 conflicts |
| `stopped_by_loop: {joint, fraction}` | 行程到极限 | 正常停止；核对停止角度 |

## MCP

| 现象 | 修法 |
|---|---|
| 回复带 `Backend: headless`，用户看不到 | app 没开；bridge 只连已打开的 app |
| `list_commands` 输出 100 KB+ | 用 `find_commands {"query":...}` 或 `--filter` |
| batch 返回 `failing` 但没有 `failed` | 每步都执行并保留，但某特征现在失败；**不要重发**，改特征或 undo |
| `dry_run:true` + `rolled_back:true` | 什么都没保留，改步骤重跑，不要 undo |
