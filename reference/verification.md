# 验证：把"看起来对"变成数字

SolidCraft 命令的成功只代表"内核没抛错"。几何对不对，只能靠数字和图像。

## 1. 每阶段必查的量

```bash
solidcraft-cli eval design.sc --json-out eval.json
```

返回：`bodies[]`（`volume_mm3`、`area_mm2`、`bbox`、`center_of_mass`、`faces`、`closed`）、
`sketches[]`（`dof`、`status`、`profiles`）、`timeline[]`（每个特征的 `error`/`warning`）、`params`。

| 检查 | 判定 |
|---|---|
| 体积 | 与手算值差 ≤ 0.1%（长浅弧可到 0.1%；阵列件逐个加） |
| 面数 | `faces` 是逻辑面数，和设计数一致；`kernel.faces` 可能更大 |
| 包围盒 | 与设计尺寸一致，容差 0.05 mm |
| `closed` | 必须 true；false 说明布尔留下了开放壳 |
| `sketches[].dof` | 必须 0 |
| `timeline[].error` | 必须为空 |
| `timeline[].warning` | 出现就要解释；`Boolean retry` 必须验证体积 |

## 2. 手算公式（示例已用）

```
矩形板     V = L·W·T
圆角板     再减 4·r²(1 − π/4)·T（四角各一个圆角）
通孔       V_h = π(d/2)²·T
沉孔       再加 π(cb_d/2)²·cb_depth − π(d/2)²·cb_depth
圆环       V = π(R² − r²)·T
抽壳盒     V = L·W·H − (L−2t)(W−2t)(H−t)   （只抽一个面）
折弯件     V ≈ 展开面积 × 板厚
```

`examples/` 的 `expected.json` 就是这些公式的结果（含容差），`scripts/verify.py` 直接比对。

## 3. 位置验证（体积查不出来的）

- **对称件**（阵列、镜像）质心不动 ⇒ 用 `snapshot --view top` 截图，按已知尺寸量像素距离。
- **圆孔/圆柱** ⇒ `body_topology {"body":"Body1","faces":"cylinders"}`：
  每个圆柱给 `radius`、`origin`、`axis`、`extent`（沿轴的 [min,max]）。孔位、孔径、深度一次看全。
- **非圆特征**（方孔、矩形凸台）没有圆柱条目 ⇒ 只能看俯视截图。
- 全量 `body_topology` 25–45 KB，最后手段；先 `faces:"cylinders"`。

## 4. 参数测试

```bash
solidcraft-cli run - --in design.sc --param L=120 --results
```

或 MCP 改参数——bridged 用 `set_parameter {"name":"L","value":"120 mm"}`，headless 用
`call_command {"id":"parameters.change","params":{"name":"L","expression":"120 mm"}}`
——然后**重新 measure**：

- `errors` 必须为空；
- 质心/包围盒的移动量等于手算值；
- 每张草图仍 dof 0；
- 每个孔仍在正确位置（圆柱条目的 origin/extent）。

多参数同时变：`inspect.parameter_variants`（bridged 用 `execute`，headless 用 `call_command`），
每个方案都给体积/质量/回归，设计不变；只想一起改现有参数用 `parameters.change {"changes":{…}}`（一次重建，全成或全不成）。

## 5. 范围扫描（参数走到端点）

只测默认值不够：**每个驱动参数走到两端，再回到默认**，每一步都 measure。
原因：尺寸到 0 的瞬间，草图点会保留原侧，回到正值时翻面 —— 体积不变，位置全错。

```json
{"commands":[
  {"command":"parameters.change","params":{"name":"L","value":"40 mm"}},
  {"command":"document.inspect","params":{"measure":true}},
  {"command":"parameters.change","params":{"name":"L","value":"200 mm"}},
  {"command":"document.inspect","params":{"measure":true}},
  {"command":"parameters.change","params":{"name":"L","value":"80 mm"}}
]}
```

`scripts/run.py` 会为每个 `document.inspect` 打印 BODY/SKETCH 行（`inspect_design` 的 `document.inspect` 命令同义）。

## 6. 导出回读

| 产物 | 回读方式 |
|---|---|
| STEP | `solidcraft-cli eval part.step`，体积/面数必须与源一致（本轮实测 22 面、23335.17 mm³）|
| STL/3MF | 体积只用于粗查；3MF 加 `lay_on_print_faces` 后看 `print_faces` 列表 |
| URDF | 解析 XML：link/joint 数量、joint 类型、limits；闭合环关节会缺失（正常）|
| PDF | 页数、纸张、文字是否可选中（`text:"outlines"` 时不可选）|
| DXF | 图层与折弯线；单位 mm 1:1 |

## 7. 门禁

```bash
python3 scripts/run.py build.json --strict   # 失败/告警/自由度 → 退出码 1
python3 scripts/verify.py                    # 全部示例重建比对 → 退出码 1
```

两个都过，且 `git diff --stat` 只包含本次范围，才算完成。

## 8. 容差速查

| 量 | 容差 |
|---|---|
| 解析形状体积 | 0.001–0.01% |
| 长浅弧 | 0.1% |
| 钣金体积 vs 展开面积×厚度 | 1% |
| 包围盒/质心 | 5e-5 × 零件尺寸（实际比对用 0.05 mm）|
| 关节闭合环 | 1e-6 mm |
| 停止点（二分） | 0.01° |
