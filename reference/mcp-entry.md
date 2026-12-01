# MCP 入口：工具契约与预算

SolidCraft 的 MCP server 由 `solidcraft-cli mcp` 启动（app 内置同一个二进制）。

```bash
solidcraft-cli mcp --headless                       # 无界面
solidcraft-cli mcp --connect 127.0.0.1:PORT --token T  # 连已打开的 app（bridged）
solidcraft-cli mcp setup --client claude-code        # 写客户端配置
```

## 工具面

核心工具（`tools/list` 默认就给这些）：

| 工具 | 输入要点 | 回复 |
|---|---|---|
| `find_commands` | `query` 关键词；`limit`；`detail` | 每个匹配 `{id, label, input, types, doc}` |
| `call_command` | `id` + `params` | 命令自己的回复；先按 schema 校验，错就整条不执行 |
| `batch` | `commands[]`、`expect`、`report`、`dry_run`、`rollback`、`coalesce_parameters`、`verbose` | 每步结果 + `expectation` + `report` |
| `measure` | `summary`、`body`、`items`、`within` | 体积/面积/质心/bbox/面数；`summary` 每体约 1 行 |
| `inspect_design` | `timeline`、`sketches`、`bodies`、`joints` | 参数、时间线错误/告警、草图 dof、体表 |
| `body_topology` | `body`、`faces:"cylinders"` | 面/边坐标；圆柱合并成 `{radius, origin, axis, extent}` |
| `skill_reference` | `skill`、`file` | SolidCraft 自带技能文档（命令形状的权威来源）|
| `pending` | — | 上一条还挂着的请求的结果 |

这 8 个是 headless 就给的核心工具。`execute`、`screenshot`、`set_parameter`、`check_parameters`、
`undo`、`new_design`、`open`、`save`、`export` 只在 bridged（连到打开的 app）时才有；headless 里
等价物是 `call_command {"id":…,"params":…}` 加 `solidcraft-cli snapshot`。调错会报"未知工具"。

## batch 的三种结果（必须分清）

1. **全成功**：`completed: n`，`ok: true`。
2. **某步失败**：`failed: {index, command, error}`，已执行步骤回滚（`rolled_back`），设计不变，
   修那一步重发。
3. **每步都执行了，但某特征现在失败**：`failing`，没有 `failed`，`ok` 可能仍为 true。
   **不要再发**（会重复建模），改特征（`timeline.edit`）或 undo。

`dry_run:true` 跑完回滚、`rolled_back:true`：什么都没保留，改步骤重跑，不要 undo。

## 用 expect 把"成功"变成断言

```json
{"commands":[{"command":"solid.box","params":{"length":40,"width":30,"height":5,"center":[0,0,2.5]}}],
 "expect":{"volume_mm3":6000,"bodies":1,"bbox":{"min":[-20,-15,0],"max":[20,15,5]}}}
```

实测回复：`expectation.ok = true`，`measured.volume_mm3 = 5999.999999999999`，
`report.bodies.added[0].closed = true`。不匹配时是工具错误，并且设计按已建状态保留。

## 回复大小（决定调用方式）

| 调用 | 体量 |
|---|---|
| 无过滤 `list_commands` | >100 KB —— 禁止 |
| `find_commands "hole"` | 几 KB |
| `inspect_design {measure:false, sketches:false}` | 单件约 4 KB |
| `body_topology` 全量 | 25–45 KB |
| `body_topology {faces:"cylinders"}` | 几十行 |
| `measure` 全量 | 约 0.9 KB/体；`summary:true` 更小 |
| `component.list` 大装配 | 可达 140 KB |

大设计里给 `batch`（bridged 下还有 `execute`）传 `verbose:false`：结果只留改了什么，是省 token 的最快一刀。
连续改参数用 `batch {"coalesce_parameters":true,…}`：一串 `parameters.change` 只重建一次，整串是一个 undo 步。

## 当前选择

每条回复可能带 `[Selected in SolidCraft right now: ...]`，用户说"这个/这些"时按它取。

## 与 CLI 的关系

- 同一个命令注册表；`call_command` ≈ `solidcraft-cli exec`，`batch` ≈ `run` 的一个脚本，
  `find_commands` ≈ `commands <filter>`。
- 并行 agent 不要共用一个 MCP 会话（共享一个设计）；并行任务用 `solidcraft-cli`，各自独立进程。
