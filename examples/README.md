# 示例

每个目录是"一条命令脚本 + 一份预期数字"：

```
<name>/build.json      命令脚本，从零重放（单零件）
<name>/<part>.json     多零件示例：每个零件一个脚本（如 08 的 base.json / lid.json）
<name>/expected.json   体积/面数/包围盒/关节/展开面积/导出文件；
                       多零件写成 {"parts": {"base": {...}, "lid": {...}}}
```

运行单个：

```bash
python3 scripts/run.py examples/01-plate-4-counterbore/build.json --strict
solidcraft-cli run examples/01-plate-4-counterbore/build.json --save /tmp/plate.sc
solidcraft-cli snapshot /tmp/plate.sc --out plate.png --view iso --width 960 --height 640
```

运行全部（CI 门禁）：

```bash
python3 scripts/verify.py
```

`expected.json` 是手算值，不是"跑出来再抄回去"。要改示例，先改手算，再改脚本。

所有脚本使用相对路径写产物（URDF/STL/PDF/SVG），这些路径按**调用方 cwd** 解析；
`verify.py` 会切到临时目录执行，所以工作区不会被产物污染。
