"""Layout native Blender orthographic renders without modifying the aircraft."""
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont,ImageOps
out=Path(r'E:\blender建模\J20')
font_file=Path(r'C:\Windows\Fonts\msyh.ttc')
def font(size): return ImageFont.truetype(str(font_file),size)
sheet=Image.new('RGB',(2000,1560),(12,23,34)); draw=ImageDraw.Draw(sheet)
draw.text((30,25),'歼-20  |  V3 精修版多视图',font=font(48),fill=(160,206,237))
draw.text((31,91),'最新参考图视觉比例：约 20.3 m × 11.9 m × 4.5 m    保留细分曲面工作流',font=font(26),fill=(184,197,211))
draw.line((24,135,1976,135),fill=(71,133,168),width=2)
def panel(rect,label,file,crop_height=None):
    x0,y0,x1,y1=rect
    draw.rectangle(rect,fill=(21,34,47),outline=(67,91,113),width=2)
    draw.text((x0+20,y0+12),label,font=font(31),fill=(217,230,240))
    source=Image.open(out/file).convert('RGB')
    if crop_height:
        top=(source.height-crop_height)//2
        source=source.crop((0,top,source.width,top+crop_height))
    preview=ImageOps.contain(source,(x1-x0-32,y1-y0-77),Image.Resampling.LANCZOS)
    sheet.paste(preview,(x0+(x1-x0-preview.width)//2,y0+60+(y1-y0-77-preview.height)//2))
panel((24,156,770,1482),'俯视  /  TOP','J20_V3_俯视.png')
panel((794,156,1976,578),'侧视  /  SIDE','J20_V3_侧视.png',420)
panel((794,604,1976,1026),'正视  /  FRONT','J20_V3_正视.png',500)
panel((794,1052,1976,1482),'后视  /  REAR','J20_V3_后视.png',500)
draw.text((30,1510),'同一精修版工程的原生渲染；外观与尺寸依照提供的参考图重建。',font=font(23),fill=(157,177,195))
sheet.save(out/'J20_V3_多视图.png')
print('V3 sheet saved')
