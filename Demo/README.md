# 火塘边 · Windows 试玩 0.4.1

本目录收录 L01 的操作、构建和验收文档。客户端工程、素材、安装包和采样记录单独保存在本地。指向这些文件的相对链接需要完整工程目录。在完整工程根目录用 PowerShell 启动已有的 Windows 成品。把可执行文件和同级 `Ashbell`、`Engine` 目录一起保留。

```powershell
& .\Demo\Builds\Release\Windows\Ashbell.exe
& .\Demo\Builds\Release\Windows\Ashbell.exe -AshClassic
```

上面第一条命令启动 Shipping 试玩包。鼠标悬停只高亮图标，移出后显示约 1.15 秒短说明，按 `F1` 可逐项回查。默认进入曲线河道，可以在合适的空地上自由建造。`-AshClassic` 启动原版固定地块模式，可在 P01–P08 布阵。两种模式各自保留波前存档。

| 模式 | Windows 存档目录 |
|---|---|
| 曲线河道 | `%LOCALAPPDATA%\Ashbell\HearthDemo\RiverV3` |
| 原版固定点位 | `%LOCALAPPDATA%\Ashbell\HearthDemo\ClassicV2` |

0.4.1 沿用 0.4.0 的存档和净距规则。从旧 `RiverV2` 升级时保留原目录，自由模式从新档开始。战中退出后可从本波规划起点继续。失守后选择本波重试，可在同一个规划起点重新布防。

## 操作

| 操作 | 方式 |
|---|---|
| 自由建造 | 左键点空地固定预览，同一处再点一次或按 `Enter` 确认。右键或 `Esc` 取消，方向键移动选址，按住左 `Shift` 可细调。湿岸、道路和已有设施附近按预览提示避让。 |
| 查看和调整塔 | 左键选塔，或用 `Tab` 循环选择。规划时可出售、精工和选分支。`L` 指派领唱，`T` 切换目标偏好。 |
| 开波和暂停 | `B` 开波，倒数期间可按右键或 `Esc` 取消。`Space` 暂停或继续，`V` 查看波表。 |
| 落火 | 装备后在波中按 `Q` 或 `1` 瞄准，左键或 `Enter` 确认落点，右键或 `Esc` 取消。方向键可移动准星。 |
| 操作提示 | 鼠标悬停只高亮，移出图标后显示约 1.15 秒短释。按 `F1` 依次回查，每条约 2.25 秒。 |
| 镜头和声音 | 入场、开波、选塔、施法与结算都保持构图。滚轮主动缩放，`Home` 恢复初始镜头，`M` 静音，`F10` 退出。 |

## 实机回放

先看 [1× 全景](Builds/Review/River-gameplay.mp4)。镜头从自由建造到第二波规划都保持原位。火球命中时撤圈，爆光很快收住，烟从爆点升起、向侧面飘散，落地约 2.1 秒后散尽。

[实速击杀对照](Builds/Review/Fireball-smoke.mp4)里，前排先被投石击倒，衣物保留原色。随后两名灰行者被火球击倒，衣物焦黑，余火和火星跟着各自的动作走。三人都从中招时的步态倒下，身体与影子在各自被击杀后 2.4 秒内淡去。稍后，第四名灰行者被投石击倒，随即进入下一波布防。

[游戏内半速](Builds/Review/River-half.mp4)在施法前切换到 0.5×，落地后恢复 1×，便于检查火核、焰尾与身体接触。两段全景都检查了相机变换和视野角。材质近景只在 `-AshTest=surfaces` 中单独拍摄。见[评审与实测时序](Review.md#可重复检查)。

## 构建与复现

从源码构建需要 Unreal Engine 5.9、Visual Studio 2022 的 C++ x64 工具链和 Windows SDK。先确认本地有 `Demo/Ashbell.uproject`、源码、制作工具及完整素材。运行关卡编译和回归脚本还需要 Python 3.10 或更新版本。

```powershell
git lfs pull
& .\Demo\Package.ps1
& .\Demo\Package.ps1 -Shipping -SkipCook
& .\Demo\Saved\StagedBuilds\Windows\Ashbell.exe
& .\Demo\Tests\RunClient.ps1 -IncludeRiver -RenderOffscreen
```

`Package.ps1` 默认生成带检查日志的 Development 包，`-Shipping` 生成独立的玩家包。两条命令连续使用时，可用 `-SkipCook` 沿用上一步刚生成的内容。配置或美术变更后必须重做 Cook。如果没有自动找到引擎，可用 `-EngineRoot` 指定安装目录。`RunClient.ps1` 默认使用暂存的客户端，可用 `-Executable` 指定已有成品。它运行无渲染夹具、客户端夹具和逐 tick 摘要比对。日志保存在 `%TEMP%\AshbellClient-*`，客户端截图和轨迹位于 `%LOCALAPPDATA%\Ashbell\HearthDemo\QA`。单独运行无渲染重放的命令见 [重放说明](Tests/Sim/README.md)。

改动动画、投石粒子或落火粒子时，可用 ozz-animation 与 Effekseer 重新烘焙。合成音频和材质分别由 Python 音频工具和 UE 编辑器 Python 脚本生成。[动画与特效烘焙](Tools/Bake/README.md) · [音频工具](Tools/Audio/README.md) · 材质脚本 `Tools/World/build_materials.py`

## 画面、声音及性能复核

```powershell
python -I Demo/Tests/check_walk.py
python -I Demo/Tests/check_grip.py
python -I Demo/Tests/check_contrast.py Demo/Builds/Review/river
python -I Demo/Tests/check_timing.py Demo/Builds/Review/effects Demo/Builds/Review/effects/engine.log
python -I Demo/Tools/Audio/verify_mix.py Demo/Builds/Review/show --show
python -I Demo/Tools/Audio/verify_mix.py Demo/Builds/Review/half --half
& .\Demo\Saved\StagedBuilds\Windows\Ashbell.exe -AshTest=surfaces -RenderOffscreen -Unattended -Windowed -ResX=1920 -ResY=1080 -ForceRes
& .\Demo\Tests\Profile.ps1
& .\Demo\Tests\Profile.ps1 -Capped
```

时序复核采用独立的 `-AshTest=effects` 录制目录及同一次运行的 `engine.log`。日志可核对命中、余烟和倒地对象的存续，轮廓、遮挡与消散过程还要看原图。握持、音频和像素检查合计需要 NumPy、SciPy 和 Pillow。材质近景用固定机位，截图时关闭 HUD，E01 和 B01 冻结指定动作。素材、模型和光照与游戏共享。

Development 包加 `-AshFilm -AshTest=show` 录制实速画面与混音，再加 `-AshHalf` 录制游戏内半速。1080p 两段原始 BGRA 和 WAV 合计约 9.5 GB。分别把同次录制的混音、事件和日志放入 `show` 与 `half` 目录复核。后台录音时使用 `-ini:Engine:[Audio]:UnfocusedVolumeMultiplier=1.0` 与 `-ExecCmds="au.DisableAppVolume 1"`，不改变系统音量。

性能脚本的两条命令分别做三轮不限帧和三轮限 60 帧。每轮固定三波双岗，10 秒战斗预热后统计 120 秒，不截图或录音。输出帧表、战斗记录和阈值报告，失败时返回错误。首次本机测量及适用范围见[评审](Review.md)。材质来源、导入命令与重建步骤见[地表和建筑](Tools/World/GroundSources.md)。

## 范围

试玩覆盖 L01「火塘边」三波、投石岗 B01、灰行者 E01、落火 A01，以及波间结算和同波重试。其余 17 关及后续敌种、建筑和法术仍在战役设计范围内。评审记录见 [试玩评审](Review.md)。
