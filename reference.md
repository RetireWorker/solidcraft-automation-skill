# SolidCraft automation：总参考

SolidCraft 自带技能（`solidcraft-modeling` 等）讲一次会话怎么把零件建对；本技能讲**可重复**：
命令脚本从零重建、每个样例带可断言的预期数字、结论钉在具体的 SolidCraft 版本上。
`SKILL.md` 是流程，这一页是索引和不变量；命令细节在 `reference/` 里按主题分页。

## 两个后端，工具面不同（先判断能调什么）

服务端 instructions 的末尾写着 `Backend: headless` 或 `Backend: connected to the SolidCraft app`。

| | headless（`solidcraft-cli mcp --headless`）| bridged（驱动已打开的 app）|
|---|---|---|
| `tools/list` 默认给 | `find_commands` `call_command` `batch` `measure` `inspect_design` `body_topology` `skill_reference` `pending` | headless 那 8 个 **加上** `execute` `screenshot` `set_parameter` `check_parameters` `undo` `new_design` `open` `save` `export` … |
| 跑任意命令 | `call_command {"id":"solid.hole","params":{…}}` | `execute` / `call_command` |
| 改参数 | `call_command {"id":"parameters.change",…}`，或 CLI `run … --param L=120mm` | `set_parameter`；试值用 `check_parameters {"set":{…}}`（自动还原）|
| 看外观 | `solidcraft-cli snapshot --view top --out p.png`（shell） | `screenshot {"source":"model","view":"iso"}` |

在 headless 里调 `set_parameter` / `screenshot` / `export` 会报"未知工具"——不是权限问题。
工具全名与回复大小见 `reference/mcp-entry.md`。

## 五条不变量

1. **先算数。** 体积、包围盒、配合间隙、开孔高度，在第一次建模前算出来并写下来。
2. **分批 + 每批一次 `measure`。** 参数/草图/首个特征 → 圆角与抽壳 → 孔、切除、阵列。
3. **草图 dof 0。** 有自由度的草图在参数变化后会解成另一个形状，而且不报错。
4. **分清 `batch` 的三种结果：** `failed`（回滚，改那一步重发）、`failing`（都执行了但特征现在失败，**不要重发**）、
   `dry_run`（什么都没保留，改步骤重跑，不要 undo）。
5. **打印件先标打印面再导出。** `body.print_face` → `body.print_faces` 的 `all_set` → 导出带
   `lay_on_print_faces`，并回读导出结果里的 `print_faces`。

命令"成功"不等于特征存在：切偏的切除同样返回成功，只有数字对得上才算做出来了。

## 导出打印件的桥接坑

MCP 的 `export` **工具**不传 `lay_on_print_faces`，必须走命令：

```json
{"id":"file.export","params":{"path":"part.3mf","lay_on_print_faces":true}}
```

以 `call_command`（headless）或 `execute`（bridged）发出；STL/3MF 之外会拒绝这个参数。
CLI 等价物就是 `solidcraft-cli run` 脚本里的同名命令，见 `examples/08-enclosure-fdm`。

## 读哪一页

| 任务 | 参考 | 可重建的样例 |
|---|---|---|
| 板件、支架、法兰、壳 | `reference/part-modeling.md` | `examples/01`–`04` |
| 孔、沉头、螺栓圆、阵列 | `reference/holes-fasteners.md` | `examples/01` `02` |
| FDM 外壳、配合、打印面 | `reference/enclosure-fdm.md` | `examples/08` |
| 钣金、展开、折弯表、DXF | `reference/sheet-metal.md` | `examples/05` |
| 组件、关节、运动、URDF | `reference/mechanisms.md` | `examples/06` |
| 工程图、标注、PDF/SVG/DXF | `reference/drawings.md` | `examples/07` |
| STEP/STL/3MF 导出与打印朝向 | `reference/export-print.md` | `examples/07` `08` |
| 怎么证明一个数字 | `reference/verification.md` | `scripts/verify.py` |
| MCP 工具契约、batch 结果、回复大小 | `reference/mcp-entry.md` | — |
| 报错原文 → 改法 | `reference/errors.md` | — |
| CLI、版本、headless vs bridged | `reference/troubleshooting.md` | — |

## 能力与版本

`capabilities.yaml` 是唯一真源：`verified` 已在本仓库从零重建并断言，
`pilot` 只有文档、交付前必须演示并人工复核，`reference_only` 不得无人值守交付。
当前基线写在它的 `baseline:` 段（SolidCraft 版本 + 验证日期 + 平台）；升级 SolidCraft 后先跑
`python3 scripts/verify.py`，再决定要不要改基线。
