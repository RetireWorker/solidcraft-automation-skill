# 钣金

钣金件 = 平板 + 折弯。顺序固定：**规则 → 基面 → 边折弯 → 展开/验证 → DXF/折弯表**。

## 1. 规则（不要凭空造 K 因子）

```json
{"command":"sheet.manage_rules","params":{"name":"AL2","thickness":"2 mm",
  "k_factor":0.44,"bend_radius":"2 mm","active":true}}
```

- `sheet.rules` 先看有没有现成的规则；没有才建。
- `k_factor`、`unfold_method` 是车间/材料参数，不知道就问，不要默认 0.5 然后当已验证。
- 规则参数可用表达式，`Thickness` 指规则自身厚度。

## 2. 基面与折弯

```json
{"command":"sheet.flange","params":{"sketch":"Base","name":"Tray"}},
{"command":"sheet.flange","params":{"type":"edge",
  "edges":[[60,0,2],[-60,0,2],[0,40,2],[0,-40,2]],
  "angle":"90 deg","height":"H","name":"Walls"}}
```

- 边拾取是**板边上的一点**（顶面或底面边），不是体角点；四条边一次给全，一个特征。
- `height` 是折弯后的外高；`H=25` 的托盘包围盒 Z 到 25（含 2 mm 板厚）。
- 每条边要单独参数（不同高度/角度）时传 `{point, angle, height, segments}`；
  `segments` 把一条边切成多段折弯（`{from,to,angle,height}` 覆盖可折长度），与 `then` 互斥。
- 其它：`sheet.path_flange`（沿草图线链折）、`sheet.hem`（卷边）、`sheet.fold`（已有折弯线折叠）、
  `sheet.convert`（实体转钣金）、`sheet.hardware`（压铆螺母/螺柱）。

> 未实跑：segments、hem、fold、path_flange、convert、hardware。文档完整，交付前人工复核。

## 3. 验证：体积 ≈ 展开面积 × 厚度

```bash
solidcraft-cli run - --in tray.sc --results --json-out flat.json <<'EOF'
{"commands":[{"command":"sheet.flat_pattern","params":{"body":"Body1"}}]}
EOF
```

`sheet.flat_pattern` 返回 `flat_size_mm`、`outline`（闭合环点列）、`bends`、`bend_zones`、`thickness`。
用 shoelace 算 `outline` 面积，乘 `thickness` 与 `measure` 的体积比：

```
examples/05：展开 17555.2 mm² × 2.0 mm = 35110.4 mm³，实测 35249.1 mm³（0.39%）
```

偏差来自 K 因子 ≠ 0.5 时中性层不在板厚中间。**容差 1% 以内算通过；超过就是折弯或展开错了。**
`scripts/verify.py` 已实现这项检查（`expected.json` 里的 `sheet` 段）。

## 4. 交付物

| 命令 | 产物 | 备注 |
|---|---|---|
| `sheet.export_dxf` | 展开图 DXF | `bend_lines:true` 打标折弯线，`bend_notes:true` 写角度/半径 |
| `sheet.export_bend_table` | CSV/JSON 折弯表 | `format:"json"` 便于程序读；`angle_deg` 是折弯角，`included_angle_deg` 是剩余角 |
| `drawing.view.flat` | 工程图里的展开视图 | 需要先 `drawing.create` |
| `sheet.flat_pattern` | 内存里的展开几何 | 不写文件，供校验 |

DXF 是 mm 1:1，图层默认 VISIBLE/THIN/HIDDEN/DASHED/TEXT/FILL；`units:"inches"` 才转英寸。

## 5. 陷阱

- 相邻折弯的角部有默认转角避让（`corner_relief`），体积/展开都会受影响；不要用"矩形箱体手算"当精确值。
- `segments` 的 `{from,to}` 必须铺满可用段，留空不是"让位"，是漏定义。
- 展开尺寸超出板材时 `drawing.view.flat` 的自动比例会缩小，检查图上的比例字样。
- 折弯方向：`flip` 改变折弯朝向；正负角度在等轴测图上确认，别只看数字。
