# L01 地表扫描素材

下载和核验日期为 2026-12-18。两套素材来自 Poly Haven，发布许可为 CC0 1.0 Universal。允许改编、商用及随源码或成品再分发，署名自愿。作者与派生关系保留在下表。[Poly Haven 素材授权](https://polyhaven.com/license) · [Creative Commons 原文](https://creativecommons.org/publicdomain/zero/1.0/legalcode) · [原文纯文本存档](CC0-1.0.txt)

| 项目资产 ID | 来源与作者 | 实地扫描面积 | 使用位置 |
|---|---|---:|---|
| `T_AshUnderstory_BaseColor`、`T_AshUnderstory_Normal`、`T_AshUnderstory_Masks` | Forest Ground 01，Rob Tuytel。[素材页](https://polyhaven.com/a/forrest_ground_01) · [原件清单](https://api.polyhaven.com/files/forrest_ground_01) | 2 m 宽 | L01 林下地被和路肩 |
| `T_AshTrail_BaseColor`、`T_AshTrail_Normal`、`T_AshTrail_Masks` | Forest Ground 04，Rob Tuytel 摄影与处理，Rico Cilliers 局部调整。[素材页](https://polyhaven.com/a/forest_ground_04) · [原件清单](https://api.polyhaven.com/files/forest_ground_04) | 3.2 m 宽 | L01 砂砾泥路 |

每套取 2K PNG 的 Diffuse、Normal (DX)、Rough 和 AO。下载原件与官方清单的 MD5 已逐项比对，八个 SHA-256 固定在[贴图打包脚本](pack_ground_maps.py)。CC0 纯文本存档的 SHA-256 为 `A2010F343487D3F7618AFFE54F789F5487602331C0A8D03F49E9A7C547CF0499`。

## 派生与离线复现

把两套共八张原件放在同一目录后，使用 Python 3 和 Pillow 运行以下命令。本次使用 Pillow 10.4.0。脚本保留 2048×2048 尺寸，转换为 8 位 RGB，把 AO 放入红通道、粗糙度放入绿通道。蓝通道为零。DirectX 法线沿用源坐标系。

```powershell
python -I Demo/Tools/World/pack_ground_maps.py <原件目录> <UE导入目录>
```

在包含 `/Game/AshWorld` 的独立 UE 5.9 工程中，设置 `ASH_GROUND_TEXTURE_DIR` 为导入目录，设置 `ASH_MATERIAL_GROUND_ONLY=1`，用 Python Script Commandlet 执行 [build_materials.py](build_materials.py)。使用 `-NullRHI` 保存图时同时设置 `ASH_MATERIAL_DEFER_COMPILE=1`，然后以与游戏相同的 Windows 目标 Cook `/Game/AshWorld` 并检查着色器日志。首批包括六个纹理包。当前地面还需要下节的草地贴图。日常构建和运行读取这些包，重建材质图时可省去 `ASH_GROUND_TEXTURE_DIR` 并直接使用已导入的纹理。游戏运行不访问素材站。

地表按实地尺度采样，另取旋转、偏移和异尺度的副样，用连续噪声混合，减少可见平铺。底色、法线和遮蔽、粗糙度在同一位置采样。L01 地表网格以顶点色 A 写入路肩权重，混合带内再加入小尺度边缘变化。底色使用 sRGB，法线使用线性 BC5，材质遮罩使用线性色彩。道路几何、导航和建造判定由各自的游戏数据驱动。

### 2026-12-18 导入与编译记录

UE 5.9.0-61469031 在无原图输入的情况下从 Texture2D 包重新保存了材质图，并对 Windows `PCD3D_SM6`、`PCD3D_SM5` 重新编译 `M_AshSurface`。最终 Cook 为 0 错误、0 警告。日志在 `Demo/.tools/GroundPBR-0cc0fca0b5894339bb68065f10e70942`，其中 `generate.log` 记录导入，`offline-rebuild.log` 记录从本地包重建，`cook-verified.log` 记录最终着色器验证。以下列出首批六张纹理与当前三层地表材质的 SHA-256。

| 资产 | SHA-256 |
|---|---|
| `M_AshSurface.uasset` | `4A829DF74F1B494CB2701871EAA792F99AA8D94925CE8C634E698C714E9D8BB1` |
| `T_AshTrail_BaseColor.uasset` | `8992EDC97292B1D458D7C9148DAEFA6CC69E58CAAB83A25C2928497879CCB8D8` |
| `T_AshTrail_Masks.uasset` | `8721F747542F6B40DBAB63E9DB16A9646E378A46BB48488FF161EB602EED73AE` |
| `T_AshTrail_Normal.uasset` | `BF2ED78ECA98E62E9C0AD8FDA846E1A6102A6D9D0BC1E11B895CF10967CF1C82` |
| `T_AshUnderstory_BaseColor.uasset` | `C72D39D27A85E8D311E6AA111A3C0A350DD4466224638A7B10A26FFE98C2E05D` |
| `T_AshUnderstory_Masks.uasset` | `2C92EF4C517BC2C9F728AAC7FE7646791D759AEA04B01F313A15E32CFB6EF0EA` |
| `T_AshUnderstory_Normal.uasset` | `7F966E618EE9B2D97D6B1CCA2205E24CA33E70464FDC4C58223D4D7B0529D659` |

## 木岗、皮棚、白岩与草地

第二批使用[风化木和皮革](WoodAndHide.md)、[地衣岩和草叶](RockAndMeadow.md)。四套扫描共 16 张原图。运行下列命令生成 12 张 UE 待导入图。脚本对照已固定的 SHA-256 检查全部输入，保留原尺寸。第二批只需在导入原图时指定 `ASH_PROP_TEXTURE_DIR`。两批都已存在工程内时，两个输入路径均留空。

```powershell
python -I Demo/Tools/World/pack_ground_maps.py Demo/.tools/SurfacePBR/Raw Demo/.tools/SurfacePBR/Packed --surfaces
$env:ASH_PROP_TEXTURE_DIR = (Resolve-Path 'Demo/.tools/SurfacePBR/Packed').Path
$env:ASH_MATERIAL_GROUND_ONLY = '1'
$env:ASH_MATERIAL_DEFER_COMPILE = '1'
```

`ASH_MATERIAL_GROUND_ONLY` 重建地表与同场景不透明材质，保留水体、烟和发光图。0.4.1 的 AshWorld 目录共 19 张 2K 纹理和 12 个材质。木纹沿原木轴向绕周长贴合，台板顶面共享连续 UV。皮革跟随棚面经纬，边缘加厚、压暗。岩石使用三轴世界空间投射，按水位调节明度和粗糙度。地表混合枯叶、腐殖土和砂砾，保留营地磨损。

### 重建河岸模型和落火

从仓库根目录运行 `blender -b --factory-startup --python-exit-code 5 -P Demo/Tools/World/author_landing.py`。脚本以厘米和 Z 轴向上建模，生成 [Blender 源件](../../ArtSource/Landing/Landing.blend)、岩层法线和三个分角点索引网格。客户端从 `Content/AshModels` 读取几何、UV、法线与切线。烘焙法线在物体空间中，白岩只做平移。旋转资产时应同步转换法线。

用上面的 UE Python 命令行工程，保留原先三张岩石纹理。设置 `ASH_LEDGE_DIR` 为 `Demo/ArtSource/Landing` 的绝对路径，`ASH_LANDING_ONLY=1`，运行 `build_materials.py` 生成 `M_AshWater`、`M_AshLedge` 和 `T_AshLedge_NormalOS`。单独运行 [build_emberfall.py](build_emberfall.py) 将 [火焰着色代码](Emberfall.ush) 写入 `M_AshEmberfall`。独立重建两种死亡材质时，设置 `ASH_FALLEN_ONLY=1` 并执行 `build_materials.py`。`M_AshFallen` 让尸身与投影同时淡出，`M_AshCinder` 让炭化轮廓发出短暂余光。两者由客户端的顶点覆盖率驱动，暂停时保持当前形状。输出复制到 `Demo/Content/AshWorld` 后重新 Cook。核对 [四个固定机位](../../Builds/Review/surfaces) 和[文件校验值](../../Builds/Review/SHA256.txt)。

## 视觉验收追溯

以曲线河道 `-AshTest=river -ResX=1600 -ResY=900` 的 `05-stone-flight.png` 检查实战全景。单独用 `-AshTest=surfaces` 检查路肩过渡、碎石尺度、塔旁地被、重复图样和接地。0.3.1 的首击取景经过自动拉近，不能直接用于新版全景的逐像素比较。详见[试玩评审](../../Review.md)。
