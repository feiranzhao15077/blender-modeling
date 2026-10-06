from pathlib import Path
from PIL import Image,ImageDraw,ImageFont,ImageOps
root=Path(r'E:\blender建模\J20')
font=lambda size:ImageFont.truetype(r'C:\Windows\Fonts\msyh.ttc',size)
sheet=Image.new('RGB',(2000,1560),(12,23,34));draw=ImageDraw.Draw(sheet)
draw.text((30,25),'歼-20  |  V6 参考优化版',font=font(48),fill=(160,206,237))
draw.text((31,91),'参考图比例目标：21.2 m × 13.0 m × 4.7 m   |   鸭翼平放 · 起落架放下',font=font(26),fill=(184,197,211))
draw.line((24,135,1976,135),fill=(71,133,168),width=2)
def panel(rect,label,name,crop=None):
    x0,y0,x1,y1=rect;draw.rectangle(rect,fill=(21,34,47),outline=(67,91,113),width=2)
    draw.text((x0+20,y0+12),label,font=font(31),fill=(217,230,240))
    source=Image.open(root/name).convert('RGB')
    if crop:
        y=(source.height-crop)//2;source=source.crop((0,y,source.width,y+crop))
    preview=ImageOps.contain(source,(x1-x0-32,y1-y0-77),Image.Resampling.LANCZOS)
    sheet.paste(preview,(x0+(x1-x0-preview.width)//2,y0+60+(y1-y0-77-preview.height)//2))
panel((24,156,770,1482),'俯视 / TOP','J20_V6_俯视.png')
panel((794,156,1976,578),'侧视 / SIDE','J20_V6_侧视.png',520)
panel((794,604,1976,1026),'正视 / FRONT','J20_V6_正视.png',650)
panel((794,1052,1976,1482),'尾喷口 / EXHAUST','J20_V6_喷口细节.png')
draw.text((30,1510),'全部来自同一 V6 Blender 工程的原生渲染；比例采用参考图标注，非工程测量数据。',font=font(23),fill=(157,177,195))
sheet.save(root/'J20_V6_多视图.png')
