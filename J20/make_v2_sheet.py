"""Arrange native Blender renders into a labeled review sheet; no image synthesis."""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, ImageOps

out=Path(r'E:\blender建模\J20')
font_path=Path(r'C:\Windows\Fonts\msyh.ttc')
if not font_path.exists(): font_path=Path(r'C:\Windows\Fonts\segoeui.ttf')
def font(size): return ImageFont.truetype(str(font_path),size)

sheet=Image.new('RGB',(2000,1560),(12,23,34))
d=ImageDraw.Draw(sheet)
d.text((30,25),'歼-20  |  优化版多视图',font=font(48),fill=(160,206,237))
d.text((31,91),'参考图视觉比例：约 21.2 m × 13.0 m × 4.5 m    双垂尾外倾约 26.5°',font=font(26),fill=(184,197,211))
d.line((24,135,1976,135),fill=(71,133,168),width=2)

def panel(rect,label,file,crop_h=None):
    x0,y0,x1,y1=rect
    d.rectangle(rect,fill=(21,34,47),outline=(67,91,113),width=2)
    d.text((x0+20,y0+12),label,font=font(31),fill=(217,230,240))
    image=Image.open(out/file).convert('RGB')
    if crop_h:
        left=(image.height-crop_h)//2
        image=image.crop((0,left,image.width,left+crop_h))
    image=ImageOps.contain(image,(x1-x0-32,y1-y0-77),Image.Resampling.LANCZOS)
    bx=x0+(x1-x0-image.width)//2
    by=y0+60+(y1-y0-77-image.height)//2
    sheet.paste(image,(bx,by))

panel((24,156,770,1482),'俯视  /  TOP','J20_优化_俯视.png')
panel((794,156,1976,578),'侧视  /  SIDE','J20_优化_侧视.png',420)
panel((794,604,1976,1026),'正视  /  FRONT','J20_优化_正视.png',500)
panel((794,1052,1976,1482),'后视  /  REAR','J20_优化_后视.png',500)
d.text((30,1510),'所有视图来自同一优化版工程；尺寸按提供的插画标注调整。',font=font(23),fill=(157,177,195))
sheet.save(out/'J20_优化_多视图.png')
print(str(out/'J20_优化_多视图.png'))
