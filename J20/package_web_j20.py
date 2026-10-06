from pathlib import Path
import json,shutil,zipfile
BASE=Path(r'E:\无人机unity\ArtSource\Aircraft\J16\WebShowcase')
PACK=BASE/'J16_Web_3D_Pack'
WORK=BASE/'J20_Web_3D_Work'
SRC=Path(r'E:\blender建模\J20')
def main():
    build=json.loads((WORK/'build_manifest.json').read_text(encoding='utf-8'))
    validation=json.loads((PACK/'validation.json').read_text(encoding='utf-8'))
    images=PACK/'images';images.mkdir(exist_ok=True)
    for path in SRC.glob('J20_V3_*.png'):
        shutil.copy2(path,images/path.name)
    for path in SRC.glob('J20_V6_*.png'):
        shutil.copy2(path,images/path.name)
    for name in ['J20_V4_正面参考姿态.png','J20_V4_姿态对比.png']:
        previous=images/name
        if previous.exists():previous.unlink()
    for name in ['standard','cockpit','lite']:
        shutil.copy2(WORK/f'reimport_{name}.png',PACK/f'j20-{name}-preview.png')
    shutil.copy2(WORK/'build_manifest.json',PACK/'build_manifest.json')
    shutil.copytree(WORK/'textures',PACK/'textures',dirs_exist_ok=True)
    rows=[]
    for name,info in validation.items():
        sizes=', '.join(f"{t['size'][0]}×{t['size'][1]} {t['colorspace']}" for t in info['reimport']['textures'])
        rows.append(f"| `{name}` | {info['bytes']:,} bytes / {info['bytes']/1e6:.2f} MB | {info['triangles']:,} | {info['material_count']} | {sizes} |")
    batch_count=validation['j20.glb']['mesh_count']
    dims=build['variants']['j20.glb']['dimensions_blender_m']
    text=f'''# 歼-20网页三维展柜素材包（V6 参考优化，鸭翼平放）

本包为歼-20，交付目录与压缩包沿用用户指定的 J16 名称；手机版文件名按要求为 `j16-lite.glb`，其内容同样是歼-20。已有歼-16包备份在同级 `J16_Web_3D_Pack_previous_J16_20261004`，未混入本包。

源工程：`{build['source']['path']}`。Blender {build['source']['blender_version']}。原V3文件保留未覆盖；导出时源文件SHA256：`{build['source']['source_sha256']}`。
可复查的网页材质导出副本：`{WORK / 'j20-web-export.blend'}`。
采用 V6 第 {build['source']['frame']} 帧的停放姿态：起落架伸出、鸭翼平放、座舱盖关闭，与 `images/J20_V6_前侧.png` 一致。V6 基于用户已确认的 V3 优化，未采用 V5 竖起鸭翼修改。按最新参考图改进鼻部折面、低座舱、DSI开口/内衬与低对比迷彩和喷口金属表面。导出为静态展示几何，不包含动画。旧V3素材包备份在同级 `J20_V3_平放_旧素材包_20261005.zip`。

## 文件与规格

| 文件 | 文件大小（十进制） | 三角面数 | 材质数 | 内嵌贴图 |
| --- | --- | --- | --- | --- |
{chr(10).join(rows)}

桌面和高性能设备使用 `j20.glb`；手机及较慢网络使用 `j16-lite.glb`。无需 Draco/Meshopt 解码器。每版 {batch_count} 个按材质合并的网格批次，贴图与几何全部内嵌，不依赖外部文件。`textures/` 是标准版烘焙贴图副本，方便后续编辑。

模型尺寸约长 {dims[0]:.2f} m、翼展 {dims[1]:.2f} m、高 {dims[2]:.3f} m，单位为米。按新参考图标注21.2×13.0×4.7米调整，非工程测量校准。Blender导出副本 +Z向上、机头-X；GLB标准坐标 +Y向上、机头-X，翼展沿Z。原点位于整机水平包围盒中心的地面投影，轮胎最低点Y=0，适合直接放在转盘表面；具体边界及手机版轻微减面误差见 `build_manifest.json`。

## 材质与保留细节

保留完整轮廓、机翼、鸭翼、双垂尾、DSI进气道、起落架、喷口分瓣及内部叶片、座舱框架与原有座椅、武器舱轮廓和面板线。**当前歼-20源工程仅有单座座椅，未改成双座**；本次以保留原工程为准。

程序化机身迷彩烘焙为2048²底色与切线空间法线；两种喷口钛合金微纹理各使用1024²底色/法线。手机版分别缩为1024²与512²。底色为sRGB/JPEG，法线为Non-Color/OpenGL PNG。烘焙保留源材质的根对象空间坐标，使迷彩跨机身、翼面连续。使用无光照的EMIT底色烘焙，不含灯光、AO或固定投影。金属度、粗糙度、IOR保留为PBR均匀数值；法线贴图带有UV和切线。

座舱使用 `KHR_materials_transmission`：透射约0.83、IOR约1.46、粗糙度约0.12，保持烟色玻璃。采用物理透射，Alpha=1并非不透明错误。需要支持该扩展的glTF加载器和透射渲染，配合环境反射与实时灯光；避免再次降低opacity导致双重透明。玻璃双面显示。

材质简化：程序化节点转为有限分辨率贴图；仅保留可由 glTF PBR表达的材质参数。所有材质允许双面显示，以保留薄片和进气道内表面。标准版保留主要机身/翼面/座舱细分结果，仅减少密集小部件；手机版进一步减面，微小铆钉、喷口内叶片和曲线轮廓可能更粗糙。不是工程测量模型，尺寸描述是原模型尺寸。网格合并后不保留单独活动零件控制；原工程可动版仍在源路径。

## 网页展柜接入

GLB仅含飞机和根节点；不含玻璃柜、转盘、地面、背景、灯光或相机。网页端加载GLB后保留1米单位或对根节点统一缩放；以Y轴绕原点旋转。圆形转盘覆盖整机投影时直径至少约23.6米（同比例缩放）。
柜顶左右灯光在网页端建立，悬停时对强度作约0.8～1.2秒平滑插值；保留低强度环境反射使金属在未悬停时也可读。点击后启用轨道拖动与缩放，观察目标建议设在模型中部 `(0,2.2,0)`。原有高清渲染/细节图保留在 `images/`，它们含原摄影灯光，仅作二维详情图，不是3D底色贴图。

## 验证

两版已分别从最终GLB重新导入Blender；核对三角面数、模型尺寸、内嵌贴图与透射参数。二进制检查已确认单位法线、正常索引、法线贴图UV/切线齐全、无外部资源与场景灯光/相机。详情见 `validation.json`。
`j20-standard-preview.png`、`j20-cockpit-preview.png`和`j20-lite-preview.png`均由重新导入后的网格渲染。验证用灯光/相机/阴影接收平面只存在于临时验证场景，未导入GLB。
'''
    text=text.replace('原工程可动版仍在源路径。','V6 原工程和旧 V3 完整保留。')
    (PACK/'README.md').write_text(text,encoding='utf-8')
    zip_path=BASE/'J16_Web_3D_Pack.zip'
    with zipfile.ZipFile(zip_path,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=6) as z:
        for file in sorted(PACK.rglob('*')):
            if file.is_file():z.write(file,Path(PACK.name)/file.relative_to(PACK))
    print(json.dumps({'zip':str(zip_path),'bytes':zip_path.stat().st_size,'variants':{k:{x:v[x] for x in ['bytes','triangles','material_count']} for k,v in validation.items()}},ensure_ascii=False))
if __name__=='__main__':main()
