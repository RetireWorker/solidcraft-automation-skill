# solidcraft-automation-skill

用命令脚本和 MCP 工具驱动 [SolidCraft](https://github.com/tangency-labs/solidcraft) 的自动化技能包：
参数化零件、孔与紧固件、圆角抽壳、钣金展开、装配关节与 URDF、工程图出图、交付复核。

这套技能参考了 `solidworks-automation-skill` 的组织方式（入口路由 + 能力等级 + 领域参考 + 可复现脚本），
内容按 SolidCraft 的真实命令注册表编写，**每条 verified 结论都在本机实跑验证过**。

## 它解决什么问题

CAD 自动化的失败通常不是"命令报错"，而是"命令成功但几何不是你想要的"：切偏了、镜像了、抽壳失败后留下错误实体、
参数一改孔位跑掉。本技能把这类失败变成可检查的步骤：

1. 先把数字算出来（体积、包围盒、孔位）；
2. 分批建模，每批后 `measure` 对照；
3. 用 `scripts/run.py` / `scripts/verify.py` 把"草图自由度、特征告警、体积偏差"变成退出码；
4. 交付前导出并回读（STEP 体积、工程图 check、3MF 摆正）。

## 安装

```bash
git clone https://github.com/RetireWorker/solidcraft-automation-skill.git
cd solidcraft-automation-skill
python3 scripts/preflight.py     # 自检：cli 版本、命令注册表、冒烟建模
python3 scripts/install.py --bot <orca-bot 名>   # 链到本机各 agent 的技能目录
```

`install.py` 建的是指向本仓库的符号链接（`~/.agents/skills`、`~/.config/magpie/library/skills`、
`~/.claude/skills`、`~/.codebuddy/skills`，可选 Orca bot 的 `skills/` 与 `.agents/skills/`），
所以 `git pull` 后所有 agent 同时更新；已存在的真实目录不会被覆盖。

技能目录可放在任意位置；要让 agent 自动发现，放到对应 harness 的技能目录：

| harness | 目录 |
|---|---|
| Claude Code | `~/.claude/skills/solidcraft-automation/` |
| Codex / 通用 | `~/.agents/skills/solidcraft-automation/` |
| Orca bot | `<bot home>/skills/solidcraft-automation/` |

## 目录

```
SKILL.md                  入口：路由表、流程、验证规则
reference.md              默认文档：headless/bridged 工具面、五条不变量、按任务分工的索引
capabilities.yaml         能力唯一真源：verified / pilot / reference_only
reference/                领域参考（建模、孔、钣金、机构、工程图、验证、MCP、报错）
scripts/check_commands.py 对 live 命令注册表校验文档里出现的每个命令 id
examples/                 8 个从零可重建的示例（build.json 或 <part>.json + expected.json）
scripts/preflight.py      环境自检
scripts/run.py            跑脚本并报告失败/告警/自由度/体积
scripts/verify.py         重建全部示例并比对预期数字（CI 门禁）
scripts/draw.py           建图/带入模型尺寸/导出 PDF·SVG·DXF/出图检查
scripts/install.py        链入本机各 agent 技能目录（可 --uninstall）
docs/evidence/            验证记录与截图
```

## 示例

| 示例 | 内容 | 验证点 |
|---|---|---|
| `01-plate-4-counterbore` | 参数化板 + 四角圆角 + 2×2 沉孔阵列 | 23335.17 mm³，22 面 |
| `02-bolt-circle-flange` | 法兰环 + 参数化螺栓圆周 | 81005.97 mm³，10 面 |
| `03-enclosure-shell` | 盒体抽壳 + 前壁开窗 | 59062.50 mm³，15 面 |
| `04-l-bracket` | L 形支架 + 两个安装孔 | 69852.61 mm³ |
| `05-sheet-metal-tray` | 钣金托盘 + 展开 + DXF + 折弯表 | 展开面积 17555.2 mm² |
| `06-hinge-urdf` | 两个零件 → 组件 → 铰链 → 45° 驱动 → URDF | 关节值 45°，URDF 含 STL |
| `07-drawing-sheet` | 板件 → 工程图 → PDF/SVG → check | 1 页 PDF，check 可读 |
| `08-enclosure-fdm` | ESP32 外壳：底盒 + 盖（拓竹打印） | 11336.51 / 4817.30 mm³，全部草图 dof 0 |

```bash
python3 scripts/verify.py --snapshot     # 重建 + 比对 + 输出 docs/evidence/*.png
```

## 版本基线

- SolidCraft `0.53.0`（`solidcraft-cli --version`）
- macOS 实跑；CLI 本身跨平台，Windows/Linux 未在本轮验证
- Python 3.9+（脚本只用标准库）

SolidCraft 升级后先跑 `scripts/verify.py`：任何失败都说明命令契约变了，先修文档和示例，再交付。

## 能力边界

`capabilities.yaml` 是唯一真源。`verified` 之外一律按 `pilot` 处理：可以演示，但必须人工复核。
本轮**没有**实跑验证的路线（不要当成已支持）：沉头螺钉头库、钣金分段折弯/卷边/折叠、运动链/齿轮/凸轮联动、
多张图纸与 GD&T、装配 BOM 导出、插件（plugin）。

## License

MIT
