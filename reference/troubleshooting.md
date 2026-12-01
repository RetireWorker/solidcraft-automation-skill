# 环境与排障

## 1. 两种运行模式

| 模式 | 启动 | 特点 |
|---|---|---|
| Headless | `solidcraft-cli mcp --headless` 或 `solidcraft-cli run ...` | 不需要 app；不碰用户当前设计；CI 用这个 |
| Bridged（live） | app 打开 + `solidcraft-cli mcp --connect 127.0.0.1:PORT` | 用户能实时看到；MCP 回复末尾带 `Backend: connected to the SolidCraft app` |

判断当前是哪种：`inspect_design` 回复末尾的 `Backend:` 一行。
bridged 模式下 `new_design`/`open` 会丢弃用户未保存的工作，**先问**。

## 2. CLI 找不到

```bash
which solidcraft-cli                       # PATH
ls /Applications/SolidCraft.app/Contents/MacOS/solidcraft-cli   # app 内置
export SOLIDCRAFT_CLI=/path/to/solidcraft-cli                    # 本技能脚本认这个变量
```

`scripts/*.py` 的查找顺序：`$SOLIDCRAFT_CLI` → PATH → app bundle。

## 3. 版本不一致

`solidcraft-cli --version` 与 app 的 Help → About 可能不同。

- 复现用户问题时**用用户的版本**，并在报告里写清；
- 升级后先跑 `python3 scripts/verify.py`；失败说明命令契约变了，改文档/示例，不要"绕过"。

本仓库基线：`0.53.0`。

## 4. JSON 输出去哪了

- `--json-out FILE` 写文件；`-` 不保证写 stdout，脚本里一律用临时文件。
- 不加 `--results` 时，`run` 的 `--json-out` 是**测量结果**；加了才是每步回复。
  本技能脚本统一加 `--results`。
- `eval` 的输出是测量；`-` 同样不可靠。
- Windows PowerShell 的 `>` 会加 BOM；用 `--json-out`。

## 5. 相对路径

脚本里的 `file.export`/`drawing.export` 相对路径默认按**调用进程 cwd**，不是脚本目录。

- CI/脚本：传绝对路径，或把 cwd 设成输出目录（`scripts/verify.py` 用临时目录并 `cwd=`）；
- 想让脚本自带目录生效：`solidcraft-cli run --script-relative script.json`。

## 6. 慢与超时

```bash
timeout 120 solidcraft-cli run build.json --timings
solidcraft-cli bench-open design.sc --profile
```

- 大装配的 `component.list` 可达 140 KB、`body_topology` 25–45 KB：先 `faces:"cylinders"`、`occurrences:[...]`。
- 干涉/间隙检查有预算（`budget_s`）；`truncated` 时结果不完整，加大预算或缩小对象集。
- 一次 `batch` 步骤太多时按阶段拆：失败回滚的代价随批次大小上升。

## 7. Python 脚本

- 只依赖标准库，Python ≥ 3.9。
- `verify.py` 在临时目录重建，不会污染工作区；失败时目录会保留吗？不会——需要现场就单独跑 `run.py --save`。
- `verify.py --snapshot` 会把等轴测图写到 `docs/evidence/`。

## 8. MCP 客户端

```bash
solidcraft-cli mcp setup --client claude-code    # 写配置
solidcraft-cli mcp setup --client opencode
solidcraft-cli mcp setup --dry-run               # 只看要改什么
solidcraft-cli mcp --http 127.0.0.1:0 --http-info-file info.json   # 多客户端共享一个热会话
```

HTTP 只绑 loopback，必须带 Bearer token；token 从 `--http-token-file` 或
`SOLIDCRAFT_MCP_TOKEN` 读取，或用 `--http-info-file` 生成（0600）。**不要把 token 贴进聊天或提交。**

## 9. 出图/文件打不开

- 3MF/STL 打不开：检查是否 0 字节；`file.export` 失败不会留下半文件，但路径写错会静默写到别处（看 cwd）。
- PDF 无文字：导出时用了 `text:"outlines"`，改回默认。
- URDF 缺 STL：只移动了 `.urdf`；STL 是相对路径引用。
