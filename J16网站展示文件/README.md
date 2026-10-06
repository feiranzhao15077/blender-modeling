# J-16 网站展示渲染图

基于已完成的 `J16_FocusedRefinement.blend`，保留原模型几何和材质。五个视角各输出 A 暖白工作室与 B 透明背景两版，共十张 PNG。全部为 **3840×2160**，Cycles / CUDA、128 最大采样、自适应采样和降噪、AgX / sRGB、8 bit。

A 版使用 Cycles 阴影捕捉器渲染落地阴影，合成到 `#F8F6F2` 暖白背景，PNG 为 RGB；B 版为真正含 Alpha 的 RGBA，关闭地面与烘焙地面阴影，适合任意网页背景。两版使用相同相机和灯光。玻璃保留自身反射与透射表现。

| 用途 | 视角说明 | A 暖白背景文件 | B 透明背景文件 |
| --- | --- | --- | --- |
| 首页 Hero / 前侧 3/4 | 前侧 3/4 视角，完整机身位于右侧，左侧约 35% 预留网站标题。 | [J16_Web_01_Hero_A_Studio.png](J16_Web_01_Hero_A_Studio.png) | [J16_Web_01_Hero_B_Transparent.png](J16_Web_01_Hero_B_Transparent.png) |
| 标准侧视 / 完整轮廓 | 右侧正交侧视，完整展示机首、座舱、机背、翼尾及起落架轮廓。 | [J16_Web_02_Side_A_Studio.png](J16_Web_02_Side_A_Studio.png) | [J16_Web_02_Side_B_Transparent.png](J16_Web_02_Side_B_Transparent.png) |
| 后上方斜视 / 翼尾与喷口 | 后上方 3/4 斜视，展示翼身融合、双垂尾、喷口及可见翼下挂载。 | [J16_Web_03_TopQuarter_A_Studio.png](J16_Web_03_TopQuarter_A_Studio.png) | [J16_Web_03_TopQuarter_B_Transparent.png](J16_Web_03_TopQuarter_B_Transparent.png) |
| 机首与双座舱 / 细节 | 前侧近景，突出圆润机首、前后双座玻璃和机背过渡。 | [J16_Web_04_NoseCockpit_A_Studio.png](J16_Web_04_NoseCockpit_A_Studio.png) | [J16_Web_04_NoseCockpit_B_Transparent.png](J16_Web_04_NoseCockpit_B_Transparent.png) |
| 尾部与双喷口 / 细节 | 后侧近景，突出双喷口瓣片、金属环和热端结构。 | [J16_Web_05_TailExhaust_A_Studio.png](J16_Web_05_TailExhaust_A_Studio.png) | [J16_Web_05_TailExhaust_B_Transparent.png](J16_Web_05_TailExhaust_B_Transparent.png) |

Hero 左侧约 35% 是标题留白区；主体位于右侧。小屏幕建议单独裁切透明版，避免用 `cover` 直接裁掉翼尖。照片本身未叠加标题、标注、边框或文字。

顶部斜视采用后上方机位，让双喷口出口与双垂尾同时可见；挂载按真实遮挡呈现，不将挂载人为移出机翼。两张细节图有意裁切相邻机翼、起落架或垂尾，整体图完整保留飞机轮廓。

`J16_Web_ContactSheet.png` 为十张图的对照预览，透明版棋盘格只出现在对照表中。`J16_Web_PNG_Pack.zip` 包含十张原图、对照预览、说明和渲染清单。

`J16_WebStudio.blend` 保存独立展示场景与五个相机；原模型源文件没有修改。该场景采用透明胶片和阴影捕捉器，直接 F12 得到合成用 RGBA；暖白最终图由打包脚本合成。

重新输出：以 Blender 后台打开原模型，运行 `render_web_showcase.py`，然后用安装了 Pillow 的 Python 运行 `package_web_showcase.py`。两者都支持 `--preview`；渲染脚本还支持 `--views`、`--variants` 和 `--resume`。

本打包脚本用于全套十张图的整理。如只渲染部分视角，B 可直接使用；A 是 `_studio_rgba` 目录内的 RGBA 合成底稿，需要叠加暖白背景。OptiX 在当前显卡驱动下无法加载内核，因此本次采用经实际渲染验证的 CUDA 后端。
