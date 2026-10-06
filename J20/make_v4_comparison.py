"""Lay out two native renders of the same articulated model."""
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont,ImageOps
out=Path(r'E:\blender建模\J20')
font_path=r'C:\Windows\Fonts\msyh.ttc'
def font(size): return ImageFont.truetype(font_path,size)
board=Image.new('RGB',(1800,850),(12,23,34)); draw=ImageDraw.Draw(board)
draw.text((30,20),'歼-20  |  可动鸭翼与正面参考姿态',font=font(44),fill=(159,206,237))
draw.text((31,85),'同一模型、同一相机，由可编辑关节驱动器完成姿态变化',font=font(24),fill=(173,194,211))
for x,file,label in [(24,'J20_V4_正面中立.png','第 1 帧  /  鸭翼平放'),
                     (912,'J20_V4_正面参考姿态.png','第 65 帧  /  鸭翼竖起')]:
    draw.rectangle((x,134,x+864,777),fill=(21,34,47),outline=(66,93,113),width=2)
    draw.text((x+20,148),label,font=font(30),fill=(215,230,240))
    source=Image.open(out/file).convert('RGB')
    source=source.crop((0,115,1500,835))
    preview=ImageOps.contain(source,(832,544),Image.Resampling.LANCZOS)
    board.paste(preview,(x+(864-preview.width)//2,207+(544-preview.height)//2))
draw.text((30,802),'打开 V4 工程后按空格播放；选择“动作总控 ACTION MASTER”调节角度。',font=font(24),fill=(173,194,211))
board.save(out/'J20_V4_姿态对比.png')
print('V4 comparison saved')
