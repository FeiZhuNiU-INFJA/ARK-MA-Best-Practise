# 用免费资产制作镜头

先确定素材在镜头里的作用。比如客户给出咖啡机的外观时，保留客户参考控制商品身份，分别检索棚拍灯光和木台材质。将镜头需求转成短英文关键词，查看候选预览，按机位、风格、体积和可见细节挑规格。

```bash
LIB="$SKILL_DIR/scripts/asset_library.py"
python3 "$LIB" search_assets --kind hdri --query studio --limit 3
python3 "$LIB" search_assets --kind material --query wood --limit 3
python3 "$LIB" fetch_asset --project "$PROJECT" --id hdri:studio_small_09 --variant 1k
```

`PROJECT` 是当前影片工程目录。从检索输出复制实际 ID 和规格。所有入口匿名免费。获取变体失败可选择同库其他规格或候选。缓存目录由 `A2V_ASSET_CACHE` 指定，默认在工作区的 `.asset-cache`。已取回的同一项目文件可离线复用。

| kind | 来源与选法 | 使用方式 |
|---|---|---|
| hdri | Poly Haven，按 studio、sunset 等英文标签找 HDR | Three.js 模板通过 data-environment 加载工程内 HDR；Blender 使用 World Environment Texture。旋转环境直到高光勾出主体轮廓。 |
| model | Poly Haven，返回 glTF 的分辨率与含依赖的字节数 | 读取收据的 entry。将 glTF 和同目录的 BIN、纹理一起保留，用 Three.js GLTFLoader 或 Blender 导入。按模型局部包围盒和场景节点变换核对尺寸。 |
| material | ambientCG，检索结果带预览、贴图类型和公开下载规格 | 先用 1K 贴到实际表面。Color 用 sRGB，Roughness 和 NormalGL 用数据色彩空间；按镜头比例调整 UV 平铺。 |
| animation | Quaternius 免费 Standard 人形动作，按 walk、idle、dance 等查具体 clip | 取回含骨架和动作的 GLB，按收据中的 clip 播放。该版本为原地动作，由场景控制位移。用目标角色预演起步、落脚和循环衔接。 |
| particle | Kenney Particle Pack，按 smoke、spark 等查单张精灵，返回的本地标注预览图可直接查看 | 取回选中的透明 PNG，作为粒子贴图或合成图层，试不同背景和发射时机。 |

这些来源的入选文件均为 CC0。免费是选库条件，后续加入其他许可的免费文件时，按条目登记实际许可、署名和工程分发条件。使用 Poly Haven 在线 API 时向用户标明素材来自 Poly Haven，可放在交付说明里。Quaternius 使用按 SHA-256 固定的 Standard 镜像，Kenney 的精灵从作者在 OpenGameArt 发布的包中提取，随 Skill 分发，可离线检索和取用。 [Poly Haven API](https://polyhaven.com/our-api) · [ambientCG](https://docs.ambientcg.com/license/) · [Quaternius 免费版](https://quaternius.itch.io/universal-animation-library) · [动作文件镜像](https://github.com/WaviestSun/atelier-packs) · [Kenney 发布页](https://opengameart.org/content/particle-pack-80-sprites)

下载返回收据相对路径、来源、免费规格、许可、文件相对路径和 SHA-256。先按目标机位试渲染代表帧或动作短段，查看后再按制作契约登记采用文件的 id、kind、path、sha256、source 和实际观察。镜头渲染产物通过 source_asset_ids 引用这些输入。完整工程包含用到的文件、收据、场景入口和重放命令，解包后从相对路径渲染。预览接入参见 [Three.js](three.md) 与 [Blender](offline-scene.md)。
