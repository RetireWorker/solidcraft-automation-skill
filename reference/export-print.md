# 导出与 3D 打印

## 1. 按用途选格式

| 用途 | 格式 | 命令 |
|---|---|---|
| CAD 交换 | `.step` | `file.export {path}` |
| 3D 打印 | `.3mf`、`.stl` | `file.export`，加 `lay_on_print_faces` |
| 机器人仿真 | `.urdf` | `file.export`，同目录写 STL |
| 工程图 | `.pdf`/`.svg`/`.dxf` | `drawing.export` |
| 钣金展开 | `.dxf` + 折弯表 | `sheet.export_dxf`、`sheet.export_bend_table` |
| 预览图 | `.png` | `solidcraft-cli snapshot` |

## 2. STEP

```json
{"command":"file.export","params":{"path":"part.step"}}
```

回读验证（必做）：

```bash
solidcraft-cli eval part.step | jq '.bodies[] | {name, volume_mm3, faces}'
```

体积/面数与源设计一致才算导出成功。多体设计可用 `bodies:["Name"]` 只导一个。

## 3. 3D 打印：先标打印面，再摆正

模型是"怎么放就怎么导"，所以零件站着建模、进切片器还是站着。两步：

```json
{"command":"body.print_face","params":{"body":"Body1","point":[0,0,6]}}
```

```json
{"command":"file.export","params":{"path":"part.3mf","lay_on_print_faces":true}}
```

- `body.print_faces` 返回 `all_set: true` 才算每个要打的体都有标记；`lost` 是某次改动把面删了。
- `lay_on_print_faces` 对 STL/3MF 生效；导出回复的 `print_faces` 列出实际摆正的体。
- `file.send_to_slicer` 自动按打印面摆正并送切片器。
- 多体装配：每个体都要标；漏标的那几个按原姿态导出，`warnings` 会点名。

本轮已实跑：`print_face` + `3MF`（用 `examples/01` 的板件，163 KB 3MF）。

## 4. URDF

见 `mechanisms.md` §5：同目录写 `<stem>-<link>.stl`，闭合环关节不导出。

## 5. 预览图

```bash
solidcraft-cli snapshot part.sc --out part.png --view iso --width 960 --height 640
solidcraft-cli snapshot part.sc --out part.png --section z=3        # 剖切看内部
solidcraft-cli snapshot part.sc --out part.png --tool Cutter        # 刀具半透明，显示切除体
```

`snapshot` 不接受 `--in` 与脚本混用以外的花招；失败步骤会直接让图失败，不会画出半成品。

## 6. 路径与 cwd

- 命令脚本里的相对路径默认按**调用方 cwd** 解析；
- `--script-relative` 改成按脚本所在目录解析（只对位置参数脚本生效）；
- 交付时用绝对路径最稳，尤其是 CI。

## 7. 命名

- `file.export` 的文件名就是产品名：`<项目>-<零件>-<版本>.step`。
- 3MF 已含颜色/材质；STL 没有，别用 STL 交付多材质件。
- URDF 引用的 STL 是相对路径，移动 URDF 时要连 STL 一起移动。
