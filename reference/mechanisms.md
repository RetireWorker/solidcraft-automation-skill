# 装配与机构

装配 = 组件 + 关节。全部用世界坐标写：每个销、滑轨、铰链的世界点与轴向，以及每个位姿下预期数值。

## 1. 组件

```json
{"command":"component.from_bodies","params":{"bodies":["Frame","Lid"]}},
{"command":"occurrence.ground","params":{"occurrence":"Frame:1","grounded":true}}
```

- 每个 body 一个组件最快的方式是 `component.from_bodies`（按 body 命名）。
- 更细的拆法：`component.create {name, parent:"root"}` + `component.move_bodies {bodies, component}`。
- 实例名是 `<组件>:<n>`；关节命令也接受组件名（取第一个实例），`occurrence.ground` 只接受实例名。
- 设计里第一个顶层零件默认接地；接地件拒绝 `occurrence.move`。`joint.list` 的 `fixed` 会列出来。
- 嵌套设计用 `component.insert_design`；同一子装配的多个实例默认刚性，需要 `component.link_mode {flexible:true}` 才能各自运动。

## 2. 关节

```json
{"command":"joint.create","params":{"type":"revolute","name":"Hinge",
  "a":{"occurrence":"Frame:1","point":[0,-30,8],"z":[1,0,0]},
  "b":{"occurrence":"Lid:1","point":[0,-30,8],"z":[1,0,0]},
  "limits":[[0,120]]}}
```

- **永远显式给 `occurrence`**，否则取最近的实体，容易挂错件。
- 两个 origin 是同一点同一轴（即"装在一起"）时，`b` 的 z 会与 `a` 的相反，零件会翻 180°：
  这种情形必须 `flip: true`。
- 零件已经在位、只想加关系：`joint.as_built` 保持当前位置。
- 角度单位 deg，距离 mm；角度绕关节 z 轴右手定则。新关节从 `values`（默认 0）开始；
  超出 limits 会先转到最近的 limit 并在 `warnings` 里说明。
- 每条链必须连到接地件。悬空链表在 `joint.list` 的 `floating` 里，`dof: 6`，
  驱动它会返回 `moved:false` 并给出 `unconnected` 的原因。

## 3. 驱动与验证

```json
{"command":"joint.drive","params":{"joint":"Hinge","value":45}}
```

然后**读回**，不要相信返回值：

```bash
solidcraft-cli exec --in hinge.sc joint.list '{}'          # values[].value = 45，unit = deg
solidcraft-cli exec --in hinge.sc occurrence.properties '{"occurrence":"Lid:1"}'
```

验证公式（铰链在 H，销点 T，根部 R）：

```
L(θ) = |T(θ) − R|，T(θ) 是 T 绕 H 的铰链轴转 θ
行程 = L(θ) − L(0)
```

闭合环的数值应对到 1e-6 mm；停止点由二分法找到，误差约 0.01°。

## 4. 联动（pilot）

`joint.motion_link`（b = r·a + o）、`joint.gear`、`joint.rack_pinion`、`joint.screw`、
`joint.cam`、`contact.create`、`motion.study/play/export/trace/plot`、`joint.sweep`、`joint.find_limits`。

- 只驱动链头，从动关节不要同时驱动。
- 齿轮/齿条/丝杠的半径可以给 `{occurrence, circle:[x,y,z]}`，改尺寸后自动重读。
- 闭合环（电动推杆、四连杆、曲柄滑块）：除铰链外还要 root 销、滑块（行程=limits）、tip 销；
  驱动铰链，其余跟随，`stopped_by_loop` 会指出哪个关节先跟不动。
- 本轮只验证了单铰链开链。以上全部按 **pilot**：演示可以，交付必须人工复核（见 `capabilities.yaml`）。

## 5. URDF

```json
{"command":"file.export","params":{"path":"hinge.urdf"}}
```

- 同时在同目录写每个 link 的 `hinge-<link>.stl`（相对路径按调用方 cwd 解析，不是脚本所在目录）。
- 单位 m/kg/rad；`<limit lower upper effort velocity>` 已按 limits 生成。
- **URDF 是树**：闭合环关节不会导出。四连杆/推杆这类机构，URDF 只能表达其中一棵生成树，
  运动学仿真请用 `motion.export` 的位姿序列，或拆分简化。
- 机器人导出需要额外坐标系时，在 `joint.origin` 上设 `export_frame: true`。

## 6. 已实跑示例

`examples/06-hinge-urdf`：两块板 → 两个组件 → 铰链 0..120° → 驱动 45° → 导出 URDF。
`scripts/verify.py` 断言：`joint.list` 里 Hinge 是 revolute、角度 45°、无 conflicts；
URDF 含 `<robot`、`joint name="Hinge"`、`type="revolute"`，两个 STL 存在。

## 7. 陷阱

- `component.list` 在大装配上可达 140 KB；查单个位姿用 `occurrence.properties`。
- 关节的 `frame_b` 看起来是反的（z 取负）是正常的共面配合表示；看 `values` 与 `offset_axis_world` 判断实际轴。
- 驱动后保存前把姿态转回设计位姿（`joint.drive` 回 0，或 `motion.play` 第 0 步）。
