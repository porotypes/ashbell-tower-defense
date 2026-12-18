# L01 无渲染重放

在 Windows 上用 Visual Studio 2022 x64 C++ 工具链和 Python 3.10+，从仓库根目录运行以下命令。

```powershell
& Demo/Tests/Sim/run.ps1 -OutputDirectory (Join-Path $env:TEMP 'AshbellL01')
```

脚本校验关卡编译结果和错误引用诊断，编译与客户端共用的战斗、存档代码，连续执行两个独立的重放进程并比较轨迹摘要。输出目录包含完整的 `replay.csv`、存档故障夹具和用于客户端比对的 `pair.csv`、`trio.csv`、`retry.csv`、`river.csv`。四个客户端比对轨迹按每次 `Step()` 记录 `wave,tick,hash`，值均为十进制，无表头。`retry.csv` 按时间顺序连续保留失败和复战两个 W3。

```powershell
& (Join-Path $env:TEMP 'AshbellL01/replay.exe') --hash retry
```

修改仓库内容表后，运行 `python -I Demo/Tests/Sim/compile_l01.py` 重新生成 L01 配置。导入只读取 L01、B01、E01、A01 的本切片字段。B01 的预测圆和分支数值在编译器里明确定义，源表里的中文说明不会作为运行时指令。战斗事件不依赖显示帧、音频或粒子。
