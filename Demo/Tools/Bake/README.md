# L01 动画与特效烘焙

在 Windows x64 上安装 Visual Studio 2022 或 Build Tools 2022 的「使用 C++ 的桌面开发」工作负载，含 MSVC 和 Windows SDK。准备 Git for Windows、`curl.exe` 和 PowerShell 5.1 或更高版本。脚本将固定版本的 CMake、ozz-animation 和 Effekseer 安装到 `Demo/.tools`，首次运行需要联网。它不需要全局安装 CMake 或 Effekseer，也不需要 UE 插件。 [Visual Studio C++ 安装说明](https://learn.microsoft.com/cpp/build/vscpp-step-0-installation)

从仓库根目录运行

```powershell
& .\Demo\Tools\Bake\Install.ps1
```

默认使用 Visual Studio 17 2022 生成器，以 x64 Release、4 个并行任务构建 `AshbellBake` 和 `gltf2ozz`。脚本从自身目录计算路径，可以从其他工作目录运行。已有同版本缓存时复用；每次都验证归档 SHA-256，检查 ozz 的 HEAD 和受跟踪文件。若缓存归档校验失败，先保留报错中给出的期望和实际散列，再移走对应归档并重跑。

脚本通过 Effekseer 的 `-cui` 导出 `Stone.efkproj` 与 `Fire.efkproj`，在 `.tools` 生成 `Stone.efk`、`Fire.efk`，再用 `AshbellBake` 采样。`gltf2ozz` 也会构建，E01 的现有步态由 `bake.cpp` 直接构造关键帧。

|输出|内容|
|---|---|
|`Demo/.tools/E01.ozz`|15 关节的 E01 骨架与一秒步态|
|`Demo/Content/AshMotion/Walker.csv`|每个关节的 60 帧位置，900 行|
|`Demo/Content/AshMotion/Stone.csv`|投石粒子位置，帧号与厘米坐标|
|`Demo/Content/AshMotion/Fire.csv`|落火粒子位置，帧号与厘米坐标|

每次运行会重写烘焙产物并打印 SHA-256。修改源后可用 `git diff -- Demo/Content/AshMotion` 查看 CSV 的内容变化。游戏读取厘米坐标 CSV；`.tools` 下的工具、缓存和中间文件只用于制作。

已在含空格的独立目录完成首次全新下载、构建、导出与烘焙，并用 Windows PowerShell 5.1 复跑缓存路径。三个 CSV、`E01.ozz` 和两个 `.efk` 的 SHA-256 均与项目现有产物一致。投石和落火分别采得 237 和 577 条粒子帧记录。

## 来源与授权

|依赖|锁定版本与上游授权|
|---|---|
|CMake|PyPI 的 `cmake-3.31.6-py3-none-win_amd64.whl`。CMake 使用 BSD 3-Clause 许可，wheel 附带 BSD 和 Apache 2.0 许可文本，其他随包组件见归档内通知。 [PyPI 发行文件](https://pypi.org/project/cmake/3.31.6/#files) · [Kitware 许可](https://cmake.org/licensing/)|
|ozz-animation|`0.17.0`，提交 `744eb9d99f606eda849acb0b1204f7a3dc20bca1`，MIT。 [版本与许可](https://github.com/guillaumeblanc/ozz-animation/blob/0.17.0/LICENSE.md)|
|Effekseer 工具与 C++ 运行时|官方发行标签 `1808` 的 `Effekseer1.80.8Win.zip` 与 `EffekseerForCpp1.80.8.zip`。Effekseer 使用 MIT 许可。分发工具或库时保留各自的 `LICENSE_TOOL`、`LICENSE.txt` 及相关第三方许可。 [官方发行页](https://github.com/effekseer/Effekseer/releases/tag/1808) · [上游许可](https://github.com/effekseer/Effekseer/blob/1808/LICENSE)|

`bake.cpp`、`Stone.efkproj` 和 `Fire.efkproj` 是本项目源。烘焙只采样项目步态与粒子位置，生成过程不导入上游示例资产。
