# 暮榛河谷木构与皮棚素材

2026-12-18 从 Poly Haven 官方 API 下载两套实物表面贴图，原始文件保存在本地 `Demo/.tools/SurfacePBR/Raw/`。八张地图的文件大小和 MD5 均与官方 API 一致，PNG 全图解码通过，分辨率均为 2048 × 2048。下表物理尺寸为一张纹理实际覆盖的幅面。 [Poly Haven API](https://polyhaven.com/our-api)

|用途|素材与作者|实尺寸与选取依据|
|---|---|---|
|风化原木、刨削板和棚架|`rough_wood` · Rough Wood · Rob Tuytel|50 × 50 cm。灰褐纵纹带顺纤维开裂和磨损，预览中无规则拼板缝，适合在构件几何上分别控制原木与板材形状。 [素材页](https://polyhaven.com/a/rough_wood) · [尺寸与作者](https://api.polyhaven.com/info/rough_wood)|
|棕褐皮棚与皮制附件|`brown_leather` · Brown Leather · Rob Tuytel|40 × 40 cm。原始采集面为哑光复古棕皮。图中保留毛孔、皱纹和磨痕，没有可见的成品缝线或家具轮廓。 [素材页](https://polyhaven.com/a/brown_leather) · [尺寸与作者](https://api.polyhaven.com/info/brown_leather)|

颜色图为 8-bit RGB，使用 sRGB。`nor_dx` 为 8-bit RGB DirectX 法线，AO 和粗糙度使用线性值。`rough_wood_rough_2k.png` 是 16-bit 灰度，其余 AO 和粗糙度为 8-bit 灰度。`brown_leather_albedo_2k.png` 是官方 `Diffuse` 入口对应的文件名。 [木材文件 API](https://api.polyhaven.com/files/rough_wood) · [棕皮文件 API](https://api.polyhaven.com/files/brown_leather)

## 原始文件校验

|本地文件名|字节|API MD5|本地 SHA-256|
|---|---:|---|---|
|`rough_wood_diff_2k.png`|7,806,028|`ac65dc0b19c59128da8d0198b0edd9c4`|`fba12c4eae067fd78fdc0d9f8e59a3569b5d362c273c9454dcf782a19d513ddc`|
|`rough_wood_nor_dx_2k.png`|6,604,059|`f3c067f0bb5c86ac5f3947b481a829e6`|`e0bcd917d992b59995ed6534bc909654d7d63ba91d6752f743fa72be1e0c80ef`|
|`rough_wood_rough_2k.png`|7,260,975|`40e8cca6a79e9ab88fc1d8b9fed6a580`|`1914654d9227ab49b9d5caaeac1fd37178819ffd780eab1d02e14c2a7cc268fd`|
|`rough_wood_ao_2k.png`|3,276,537|`68e495538650801ee7c4b76df00a3403`|`243e72d0d4d41b59b75288a40c19874b5b9b1787ab3bb53b5a1b4c99f1855200`|
|`brown_leather_albedo_2k.png`|7,372,676|`73575f35a81a1243a4cd0b941e47a7cd`|`e3d2b4be0c73560e7ca061743a803531bff565a50ba6eee3ad77c6001d775feb`|
|`brown_leather_nor_dx_2k.png`|7,283,893|`9f1c1a25da2f1b86bff92e5d0ca45257`|`c76cba0a99c2828d5ff210363fb4838b9a348ebc0082e4c9b3bc95cd358ae47c`|
|`brown_leather_rough_2k.png`|3,959,148|`6d95a0d3d528efb41567e1708fa0911a`|`f41d74519a09f24e5a58b0c3bd2f2439f292ab8c3553d6e88ed0cbca690c6e73`|
|`brown_leather_ao_2k.png`|3,203,538|`ad1de0cd052858413aa1e1db9d172a66`|`b3dfeab2df1ca7486775e20912ae51e5b24fc2b4b6f08458634e0f17f5204655`|

## 授权

两套原始素材均发布于 CC0 1.0 Universal。素材可修改、用于商业项目并再分发，保留作者及来源记录供版本交接。 [Poly Haven 素材授权](https://polyhaven.com/license) · [CC0 许可原文](https://creativecommons.org/publicdomain/zero/1.0/legalcode) · [本地许可原文](CC0-1.0.txt)
