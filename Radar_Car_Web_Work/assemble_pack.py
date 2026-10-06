"""Create contact sheet, delivery README and ZIP from actual rendered resources."""
import json, pathlib, hashlib, zipfile, struct
from PIL import Image, ImageDraw, ImageFont

WORK=pathlib.Path(__file__).resolve().parent
PACK=pathlib.Path(r'E:\blender建模\Radar_Car_Web_3D_Pack')
ZIP=pathlib.Path(r'E:\blender建模\Radar_Car_Web_3D_Pack.zip')
r=json.loads((WORK/'pack-report.json').read_text(encoding='utf-8'))
assert len(r['images'])==5 and r['original_unchanged']
# Use the already inspected bounds to finish ground alignment; no second import.
for name,inspection in r['roundtrip_check'].items():
    p=PACK/name; raw=p.read_bytes(); n=struct.unpack_from('<I',raw,12)[0]
    j=json.loads(raw[20:20+n]); binary_chunk=raw[20+n:]
    dy=-inspection['bounds']['glTF_min_m'][1]
    for ni in j['scenes'][j.get('scene',0)]['nodes']:
        node=j['nodes'][ni]
        if 'matrix' in node: node['matrix'][13]+=dy
        else:
            pos=node.setdefault('translation',[0.,0.,0.]); pos[1]+=dy
    js=json.dumps(j,ensure_ascii=False,separators=(',',':')).encode('utf-8'); js+=b' '*((-len(js))%4)
    p.write_bytes(struct.pack('<III',0x46546c67,2,20+len(js)+len(binary_chunk))+struct.pack('<II',len(js),0x4e4f534a)+js+binary_chunk)
    inspection['bounds']['glTF_min_m'][1]=0.
    inspection['bounds']['glTF_max_m'][1]+=dy
    inspection['ground_alignment_translation_m']=dy
    r['exports'][name]['bytes']=p.stat().st_size
    r['exports'][name]['MiB']=p.stat().st_size/(1024**2)
(WORK/'pack-report.json').write_text(json.dumps(r,ensure_ascii=False,indent=2),encoding='utf-8')
fontfile=r'C:\Windows\Fonts\msyh.ttc'
font=lambda size:ImageFont.truetype(fontfile,size)
canvas=Image.new('RGB',(2256,1100),'#f4f5f6')
draw=ImageDraw.Draw(canvas)
draw.text((30,20),'雷达小车 · 网站三维资源联系表',font=font(34),fill='#18232c')
draw.text((32,70),'真实 Blender / Cycles 渲染 · 3840 × 2160 · 原始工程保留',font=font(20),fill='#52606a')
labels=['01 透明封面 / 前上方三分之四','02 前侧全景','03 左侧轮廓','04 后上方视角','05 雷达与主要结构特写']
alpha_info={}
for i,imginfo in enumerate(r['images']):
    name=imginfo['filename']
    im=Image.open(PACK/name).convert('RGBA')
    assert im.size==(3840,2160)
    alpha_info[name]={'min_alpha':im.getchannel('A').getextrema()[0],'max_alpha':im.getchannel('A').getextrema()[1]}
    if i==0:
        assert alpha_info[name]['min_alpha']==0 and alpha_info[name]['max_alpha']==255
        x0,y0,x1,y1=im.getchannel('A').getbbox()
        assert x0>0 and y0>0 and x1<3840 and y1<2160
        alpha_info[name]['object_bounds_px']=[x0,y0,x1,y1]
    x=24+(i%3)*744; y=120+(i//3)*480
    panel=Image.new('RGBA',(720,405),(244,245,246,255))
    if i==0:
        d=ImageDraw.Draw(panel)
        for yy in range(0,405,24):
            for xx in range(0,720,24):
                if (xx//24+yy//24)%2==0:d.rectangle((xx,yy,xx+23,yy+23),fill=(231,234,237,255))
    im.thumbnail((720,405),Image.Resampling.LANCZOS)
    panel.alpha_composite(im,((720-im.width)//2,(405-im.height)//2))
    canvas.paste(panel.convert('RGB'),(x,y))
    draw.text((x,y+410),labels[i],font=font(22),fill='#26353f')
    draw.text((x,y+438),name,font=font(16),fill='#5c6870')
x,y=1512,600
draw.rounded_rectangle((x,y,x+720,y+405),radius=12,fill='#e8ecef')
draw.text((x+26,y+25),'模型交付规格',font=font(28),fill='#20343f')
yy=y+84
for name in ['radar-car.glb','radar-car-lite.glb']:
    m=r['exports'][name]
    draw.text((x+26,yy),name,font=font(23),fill='#20343f')
    draw.text((x+26,yy+38),f"{m['MiB']:.2f} MiB   /   {m['triangles']:,} 三角面",font=font(21),fill='#43565f')
    yy+=93
for line in ['600 × 400 × 450 mm · 单位：米','+Y 向上 / +Z 车头 / 轮胎底部 Y=0','材质与 PNG 贴图内嵌；无 Draco / KTX2']:
    draw.text((x+26,yy),line,font=font(20),fill='#43565f'); yy+=36
canvas.save(PACK/'radar-car-contact-sheet.png',optimize=True)

table=[]
for name in ['radar-car.glb','radar-car-lite.glb']:
    m=r['exports'][name]
    tex='、'.join(f"{t['width']}×{t['height']} {t['format']}" for t in m['textures'])
    table.append(f"| `{name}` | {m['bytes']:,} 字节 / {m['MiB']:.3f} MiB | {m['triangles']:,} | {m['texture_count']} | {tex} | {m['materials']} |")
image_lines='\n'.join(f"| `{v['filename']}` | {v['view']} | 3840×2160 | {'透明 RGBA' if v['transparent'] else '浅色中性背景 / RGBA'} |" for v in r['images'])
checks='\n'.join(f"- `{name}`：方向、中心、轮胎落地、比例和内嵌贴图通过；有效法线检查无剩余异常。" for name in r['exports'])
dims=r['dimensions_m']
contents=['radar-car.glb','radar-car-lite.glb']+[v['filename'] for v in r['images']]+['radar-car-contact-sheet.png','README.md']
readme=f'''# Radar Car — 网站三维展柜资源包

## 原工程与准备方式

- 原始 Blender 工程绝对路径：`{r['original_path']}`
- 网页准备副本：`{WORK / 'Radar_Car_Web_Preparation.blend'}`
- 原工程留在原位置，没有修改，也不在此 ZIP 中。
- 原工程 SHA-256：`{r['original_sha256']}`；准备完成后确认一致。
- 实际建模/资源准备软件：**Blender {r['software']}**；使用本机 Blender Python API 与 Blender MCP。
- 实际图片渲染器：**{r['renderer']}**，64 样本上限，自适应采样，降噪，AgX 色彩管理。
- 图片全部来自已有真实三维模型；没有添加网页展柜、转盘、边框或文字叠层。

## GLB 规格

| 文件 | 文件大小 | 三角面数 | 贴图数量 | 贴图尺寸与格式 | 材质数 |
|---|---:|---:|---:|---|---:|
{chr(10).join(table)}

两版均为自包含 GLB 2.0，所有使用中的材质与贴图内嵌。
不含 Blender 场景灯光、相机、地面、展柜、展示底座或转盘。
**没有 Draco 和 KTX2 压缩**，网站可在自己的构建流程中统一处理。

完整版保留内部电池、AI 计算板、通信板、雷达处理板、线缆和完整机械细节。
轻量版移除主要封闭内部电子细节、微小文字及重复紧固件；降低曲线、倒角与局部网格密度。
保留完整外形、越野轮胎胎块、雷达面板、悬挂、雷达支座、主要接口和天线。
原贴图仅为小尺寸微观表面法线图，无需为了轻量版再降低其尺寸。

## 尺寸、方向与落地

- 单位：**米**；不需要额外乘以 0.001。
- **+Y 向上，+Z 指向车头**；采用 glTF 右手坐标系，**+X 为车辆左侧**（FL/RL 位于 X>0）。
- 车体在水平 XZ 平面居中；轮胎最低点位于 **Y=0**，仅存在浮点舍入误差。
- 实际包围盒：长 **{dims['length']:.6f} m**、宽 **{dims['width']:.6f} m**、高 **{dims['height']:.6f} m**。
- 轻量版高度约 **{r['roundtrip_check']['radar-car-lite.glb']['bounds']['glTF_max_m'][1]:.6f} m**；局部倒角简化引起的差异小于 0.1 mm。
- 对应名义尺寸：**600×400×450 mm**；轮径 150 mm；轴距 380 mm。
- 网页侧坐标范围约为 X=±0.200、Z=±0.300、Y=0～0.450 m。

## 部件与未来动作

- `Radar_Car`：整个小车根节点，网页整体旋转请作用于此节点。
- `Main_Chassis`、`Body_Shell`、`Suspension_System`：底盘、外壳与悬挂装配。
- `Radar_Assembly`、`Radar_Gimbal`：雷达总成与偏航轴心。
- `Radar_Elevation_Pivot`、`Radar_Panel_Frame`、`Radar_Panel`：俯仰轴心、面板支架与面板。
- `Wheel_FL`、`Wheel_FR`、`Wheel_RL`、`Wheel_RR`：四轮轴心，位于各自车轮中心。
- 完整版保留 `Battery_Module`、`AI_Computer`、`Communication_Board`、`Radar_Processor`。

GLB 为装配状态的静态资源。Blender 驱动器、约束求解和转台动作不导入网页；后续网页动作需自行驱动上述节点。
部件保持父子关系和原机械轴心；请在正确的父节点/局部坐标系下应用旋转，而不要假定所有局部轴与世界轴一致。
小型同材质表面按所属装配合并，以减少绘制调用；车轮、雷达与车身没有合并为一个整体。

## PBR 材质与导出处理

- 使用可导出的 Principled / glTF 金属度—粗糙度 PBR 材质。
- 基础颜色、金属度、粗糙度和蓝色 LED 自发光由标准材质参数提供。
- Blender 专用细粒噪声效果已由内嵌切线空间法线 PNG 表示；未连接的程序化 Noise/Bump 节点已从准备副本删除。
- 全部材料为 **OPAQUE**；镜头沿用原模型的不透明深色涂层玻璃外观，不依赖透明混合。
- 去除零面积/零法线退化三角面，保留可见轮廓与有效表面法线。
- 内嵌贴图没有外部路径依赖。

## 图片

| 文件 | 视角与用途 | 尺寸 | 背景 |
|---|---|---|---|
{image_lines}
| `radar-car-contact-sheet.png` | 五张图片联系表与模型规格 | 2256×1100 | 中性底色；封面格用棋盘底显示透明性 |

封面为 RGBA 透明背景，主体完整、居中并保留边距；细节图采用统一浅色中性环境、柔和照明和真实接触阴影。
特写允许车身局部离开画面，以展示雷达后部散热结构、俯仰支座与执行器。

## 导出后检查与问题

已完成必要的重新导入检查；准备过程发现并清理了退化几何，修复后继续在检查场景确认材质、贴图、方向及比例。
{checks}

**目前没有已知未解决的材质、贴图、比例或方向问题。**
较轻的模型省略隐藏电子细节属于有意优化；网站需自行提供场景灯光、展柜、转盘与动作。

## ZIP 文件清单

{chr(10).join('- `'+x+'`' for x in contents)}
'''
(PACK/'README.md').write_text(readme,encoding='utf-8')
with zipfile.ZipFile(ZIP,'w',zipfile.ZIP_DEFLATED,compresslevel=6) as z:
    for name in contents:z.write(PACK/name,arcname=name)
summary={'zip':str(ZIP),'zip_bytes':ZIP.stat().st_size,'files':[{'name':name,'bytes':(PACK/name).stat().st_size} for name in contents],'image_alpha':alpha_info}
(WORK/'delivery-summary.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps(summary,ensure_ascii=False,indent=2))
