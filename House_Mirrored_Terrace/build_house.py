"""Editable, mirrored apartment draft. Original-plan x is east, y is north.
All architectural coordinates are reflected through the original west wall: x -> -x.
Run the three build phases in the live Blender MCP session.
"""
import bpy
import math
import json
from pathlib import Path
from mathutils import Vector, Quaternion, Matrix

ROOT = Path(r"E:\blender建模\House_Mirrored_Terrace")
WIDTH, TERRACE_DEPTH = 11.1, 4.0
INDOOR_DEPTH, NORTH_STEP = 8.15, 6.62
WALL_HEIGHT, OUTER_WALL, INNER_WALL = 2.8, .24, .16
SCENE = None
COL = {}
MAT = {}
FONT = None


def collection(name):
    c = bpy.data.collections.new(name)
    SCENE.collection.children.link(c)
    return c


def rgba(hex_color):
    c = [int(hex_color[i:i+2], 16) / 255 for i in (0, 2, 4)]
    return tuple(v / 12.92 if v < .04045 else ((v + .055) / 1.055)**2.4 for v in c) + (1,)


def material(key, color, roughness=.7, metal=0, transmission=0):
    m = bpy.data.materials.new(key)
    m.use_nodes = True
    m.diffuse_color = rgba(color)
    n = next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
    n.inputs['Base Color'].default_value = rgba(color)
    n.inputs['Roughness'].default_value = roughness
    n.inputs['Metallic'].default_value = metal
    n.inputs['Transmission Weight'].default_value = transmission
    MAT[key] = m
    return m


def prism(name, points, z0, z1, mat, group, mirror=True):
    n = len(points)
    verts = [( -x if mirror else x, y, z) for z in (z0, z1) for x, y in points]
    faces = [tuple(reversed(range(n))), tuple(range(n, n*2))]
    faces += [(i, (i+1) % n, (i+1) % n+n, i+n) for i in range(n)]
    if mirror:
        faces = [tuple(reversed(f)) for f in faces]
    mesh = bpy.data.meshes.new(name + '_mesh')
    mesh.from_pydata(verts, [], faces)
    mesh.update()
    o = bpy.data.objects.new(name, mesh)
    COL[group].objects.link(o)
    o.data.materials.append(MAT[mat])
    return o


def box(name, x0, x1, y0, y1, z0, z1, mat, group):
    return prism(name, [(x0,y0),(x1,y0),(x1,y1),(x0,y1)], z0, z1, mat, group)


def rounded(name, cx, cy, sx, sy, z0, z1, radius, mat, group='furniture', angle=0):
    pts = []
    r = min(radius, sx/2, sy/2)
    for xc, yc, a in [(sx/2-r,sy/2-r,0),(-sx/2+r,sy/2-r,90),
                      (-sx/2+r,-sy/2+r,180),(sx/2-r,-sy/2+r,270)]:
        for j in range(6):
            t = math.radians(a + j*18)
            x, y = xc+r*math.cos(t), yc+r*math.sin(t)
            rot = math.radians(angle)
            pts.append((cx+x*math.cos(rot)-y*math.sin(rot),cy+x*math.sin(rot)+y*math.cos(rot)))
    return prism(name, pts, z0, z1, mat, group)


def ellipse(name, cx, cy, rx, ry, z0, z1, mat, group='furniture'):
    return prism(name, [(cx+rx*math.cos(i*math.tau/40),cy+ry*math.sin(i*math.tau/40))
                        for i in range(40)], z0,z1,mat,group)


def line(name, points, width=.012, mat='ink', group='labels', z=.03):
    # Mesh strips avoid curve enum/version dependencies and remain directly editable.
    verts, faces = [], []
    for p, q in zip(points, points[1:]):
        dx, dy = q[0]-p[0], q[1]-p[1]
        length = math.hypot(dx,dy)
        if length < 1e-7:
            continue
        nx, ny = -dy/length*width/2, dx/length*width/2
        k = len(verts)
        verts += [(-(p[0]+nx),p[1]+ny,z), (-(p[0]-nx),p[1]-ny,z),
                  (-(q[0]-nx),q[1]-ny,z), (-(q[0]+nx),q[1]+ny,z)]
        faces.append((k+3,k+2,k+1,k))
    mesh = bpy.data.meshes.new(name+'_mesh')
    mesh.from_pydata(verts,[],faces)
    mesh.update()
    o = bpy.data.objects.new(name,mesh)
    COL[group].objects.link(o)
    o.data.materials.append(MAT[mat])
    return o


def text(name, body, x, y, size=.25, z=3.02, mat='ink'):
    data = bpy.data.curves.new(name, 'FONT')
    data.body = body
    data.size = size
    data.font = FONT
    data.align_x = 'CENTER'  # Enum confirmed against this Blender instance.
    o = bpy.data.objects.new(name, data)
    COL['labels'].objects.link(o)
    o.location = (-x,y,z)
    data.materials.append(MAT[mat])
    return o


def wall_piece(name, axis, fixed, a, b, thick, group, z0=0, z1=WALL_HEIGHT, cap=True):
    if b-a < .001:
        return
    rect = (a,b,fixed-thick/2,fixed+thick/2) if axis=='x' else (fixed-thick/2,fixed+thick/2,a,b)
    box(name,*rect,z0,z1,'wall',group)
    if cap and abs(z1-WALL_HEIGHT)<.001:
        box(name+'_剖切顶面',*rect,z1,z1+.012,'cap',group)


def wall(name, axis, fixed, a, b, gaps=(), outer=False):
    group, thick = ('outer',OUTER_WALL) if outer else ('inner',INNER_WALL)
    cursor = a
    for j, (start,end,sill,head) in enumerate(sorted(gaps)):
        wall_piece(name+'_'+str(j),axis,fixed,cursor,start,thick,group)
        if sill>0:
            wall_piece(name+'_窗下墙',axis,fixed,start,end,thick,group,0,sill,False)
        wall_piece(name+'_上部门楣',axis,fixed,start,end,thick,'headers',head,WALL_HEIGHT,False)
        cursor = end
    wall_piece(name+'_末段',axis,fixed,cursor,b,thick,group)


def framed_opening(name, axis, fixed, a, b, sill=0, head=2.2, sliding=False):
    def part(suffix, t0,t1, depth,z0,z1,mat='frame',offset=0):
        rect = (t0,t1,fixed+offset-depth/2,fixed+offset+depth/2) if axis=='x' else \
               (fixed+offset-depth/2,fixed+offset+depth/2,t0,t1)
        return box(name+suffix,*rect,z0,z1,mat,'openings')
    part('_边框A',a,a+.035,.08,sill,head)
    part('_边框B',b-.035,b,.08,sill,head)
    part('_下轨',a,b,.08,sill,sill+.035)
    part('_上框',a,b,.07,head-.035,head)
    split = (a+b)/2
    part('_中框',split-.018,split+.018,.07,sill,head)
    part('_玻璃A',a+.035,split-.018,.014,sill+.035,head-.035,'glass',-.028 if sliding else 0)
    part('_玻璃B',split+.018,b-.035,.014,sill+.035,head-.035,'glass',.028 if sliding else 0)


def door(name, hinge, width, closed_angle, opening_sign=1):
    a0 = math.radians(closed_angle)
    a1 = a0+opening_sign*math.radians(78)
    ex,ey = hinge[0]+width*math.cos(a1),hinge[1]+width*math.sin(a1)
    dx,dy = ex-hinge[0],ey-hinge[1]
    nx,ny = -dy/width*.019,dx/width*.019
    prism(name+'_门扇',[(hinge[0]+nx,hinge[1]+ny),(hinge[0]-nx,hinge[1]-ny),
                          (ex-nx,ey-ny),(ex+nx,ey+ny)],.03,2.10,'door','openings')
    arc = [(hinge[0]+width*math.cos(a0+opening_sign*math.pi/2*i/32),
            hinge[1]+width*math.sin(a0+opening_sign*math.pi/2*i/32)) for i in range(33)]
    line(name+'_开启弧线',arc,.011,'muted','openings',.035)


def build_structure():
    global SCENE, FONT
    ROOT.mkdir(parents=True,exist_ok=True)
    SCENE = bpy.data.scenes.new('镜像户型_南向4米露台_初稿')
    bpy.context.window.scene = SCENE
    SCENE.unit_settings.system = 'METRIC'
    SCENE.unit_settings.scale_length = 1
    SCENE['镜像方式'] = '原图上北下南，沿最西侧外墙 x=0 左右镜像；世界坐标 x=-原图x'
    SCENE['露台宽度_m'] = WIDTH
    SCENE['露台总进深_m'] = TERRACE_DEPTH
    SCENE['露台面积_m2'] = WIDTH*TERRACE_DEPTH
    SCENE['尺寸依据'] = '原图开间4.4+3.1+3.6m；室内进深、分隔、门窗按照片比例估算'
    for key,name in [('floor','01_结构与房间地面'),('outer','02_外墙'),('inner','03_内墙'),
                     ('openings','04_门窗与开启方向'),('furniture','05_家具示意_可调整'),
                     ('terrace','06_南向大露台'),('labels','07_房间标注与尺寸'),
                     ('presentation','08_相机与灯光'),('headers','09_上部门楣_俯瞰隐藏'),
                     ('reference','10_原始参考图_隐藏')]:
        COL[key] = collection(name)
    COL['headers'].hide_render = True
    COL['headers'].hide_viewport = True
    COL['reference'].hide_render = True
    COL['reference'].hide_viewport = True
    for args in [('wall','F1EEE7'),('cap','344B4C'),('wood','CABCA5'),('floor','EAE3D7'),
                 ('bath','D1DFDB'),('terrace','C7D1CA'),('tile_seam','A8B5AE'),
                 ('slab','A1AAA5'),('frame','576D6D'),('glass','A6CCD2',.16,.1,.15),
                 ('door','B59A75'),('ink','223C3D'),('muted','617677'),('white','F5F3EA'),
                 ('fabric','D7D9CF'),('linen','D6E2DF'),('bed_throw','849F9B'),
                 ('rug','D2D4C8'),('dark','465B5D'),('counter','F0EFE8'),
                 ('background','EDF0EC'),('accent','719386')]:
        material(*args)
    FONT = bpy.data.fonts.load(r'C:\Windows\Fonts\msyh.ttc')
    footprint = [(0,0),(WIDTH,0),(WIDTH,NORTH_STEP),(4.95,NORTH_STEP),(4.95,INDOOR_DEPTH),(0,INDOOR_DEPTH)]
    prism('室内结构楼板_按图轮廓',footprint,-.24,0,'slab','floor')
    prism('室内基本地面',footprint,0,.012,'floor','floor')
    for name,x0,x1,y0,y1,mat in [('客餐厅',.24,4.4,.24,6.38,'floor'),
                                  ('玄关',.24,1.90,6.38,7.91,'bath'),
                                  ('厨房',1.90,4.71,6.38,7.91,'bath'),
                                  ('次卧',4.40,7.50,.24,3.00,'wood'),
                                  ('主卧',7.50,10.86,.24,4.00,'wood'),
                                  ('书房',5.95,9.35,4.00,6.38,'wood'),
                                  ('公卫',4.40,5.95,4.00,6.38,'bath'),
                                  ('主卫',9.35,10.86,4.00,6.38,'bath')]:
        box(name+'_地面',x0,x1,y0,y1,.012,.026,mat,'floor')
    terrace = box('露台楼板_11.1m乘4m',0,WIDTH,-TERRACE_DEPTH,0,-.24,-.035,'terrace','terrace')
    terrace['总宽_m'],terrace['总进深_m'],terrace['面积_m2'] = WIDTH,TERRACE_DEPTH,44.4
    wall('原西墙_镜像后东墙','y',.12,.12,8.03,outer=True)
    wall('北侧入口与厨房外墙','x',8.03,.12,4.83,[(.35,1.40,0,2.2)],True)
    wall('厨房西向窗墙','y',4.83,6.50,8.03,[(6.91,7.69,.95,2.2)],True)
    wall('北侧书房及双卫外墙','x',6.50,4.83,10.98,
         [(5.05,5.66,1.05,2.2),(6.51,8.90,.85,2.2),(9.91,10.72,1.05,2.2)],True)
    wall('原东墙_镜像后西墙','y',10.98,.12,6.50,outer=True)
    wall('南侧客厅露台门墙','x',.12,.12,4.40,[(.70,3.80,0,2.3)],True)
    wall('南侧次卧露台门墙','x',.12,4.40,7.50,[(4.87,7.03,0,2.3)],True)
    wall('南侧主卧飘窗墙','x',.12,7.50,10.98,[(8.10,10.58,.88,2.2)],True)
    wall('玄关与厨房分隔','y',1.90,6.38,8.03)
    wall('厨房与餐厅分隔','x',6.38,1.90,4.83,[(2.50,4.08,0,2.2)])
    wall('公卫与餐厅分隔','y',4.40,4.00,6.50)
    wall('公卫与书房分隔','y',5.95,4.00,6.50)
    wall('公卫南侧入口','x',4.00,4.40,5.95,[(5.04,5.87,0,2.1)])
    wall('公卫干湿分隔','x',4.93,4.40,5.95,[(5.08,5.83,0,2.1)])
    wall('书房与主卫分隔','y',9.35,4.00,6.50)
    wall('书房南侧门墙','x',4.00,5.95,9.35,[(6.15,7.03,0,2.1)])
    wall('主卫南侧门墙','x',4.00,9.35,10.98,[(9.53,10.38,0,2.1)])
    wall('客厅与次卧分隔','y',4.40,.12,3.00)
    wall('次卧北侧门墙','x',3.00,4.40,7.50,[(4.59,5.49,0,2.1)])
    wall('次卧与主卧分隔及入口','y',7.50,.12,4.00,[(3.08,3.92,0,2.1)])
    for name,axis,fixed,a,b,sill,head,sliding in [
        ('厨房窗','y',4.83,6.91,7.69,.95,2.2,False),
        ('公卫北窗','x',6.50,5.05,5.66,1.05,2.2,False),
        ('书房北窗','x',6.50,6.51,8.90,.85,2.2,False),
        ('主卫北窗','x',6.50,9.91,10.72,1.05,2.2,False),
        ('厨房移门','x',6.38,2.50,4.08,0,2.2,True),
        ('客厅露台移门','x',.12,.70,3.80,0,2.3,True),
        ('次卧露台移门','x',.12,4.87,7.03,0,2.3,True),
        ('主卧南向窗','x',-.28,8.10,10.58,.88,2.2,False)]:
        framed_opening(name,axis,fixed,a,b,sill,head,sliding)
    box('主卧飘窗台',8.10,10.58,-.35,.24,.79,.88,'counter','openings')
    box('飘窗侧板A',8.10,8.17,-.35,.24,.88,2.2,'wall','openings')
    box('飘窗侧板B',10.51,10.58,-.35,.24,.88,2.2,'wall','openings')
    for args in [('入户门',(.35,8.03),1.05,0,-1),('公卫入口',(5.87,4.00),.83,180,-1),
                 ('公卫湿区门',(5.83,4.93),.75,180,-1),('书房门',(6.15,4.00),.88,0,1),
                 ('主卫门',(10.38,4.00),.85,180,-1),('次卧门',(4.59,3.00),.90,0,-1),
                 ('主卧门',(7.50,3.08),.84,90,-1)]:
        door(*args)
    # Reference image is embedded; hidden so it does not alter the presentation.
    ref_image = bpy.data.images.load(str(ROOT/'reference_original.jpg'))
    ref_image.pack()
    ref = bpy.data.objects.new('原始户型图_未镜像',None)
    COL['reference'].objects.link(ref)
    enum_values = {e.identifier for e in ref.bl_rna.properties['empty_display_type'].enum_items}
    if 'IMAGE' in enum_values:
        ref.empty_display_type = 'IMAGE'
        ref.data = ref_image
        ref.empty_display_size = 12
        ref.location = (14,3,0)
    print(json.dumps({'phase':'structure','scene':SCENE.name,'objects':len(SCENE.objects),
                      'mirror':'x -> -x','terrace_m':[WIDTH,TERRACE_DEPTH]},ensure_ascii=False))


def chair(name, x,y,angle=0):
    rounded(name+'_座面',x,y,.44,.44,.38,.46,.07,'fabric',angle=angle)
    a = math.radians(angle)
    bx,by = x-.18*math.sin(a),y+.18*math.cos(a)
    rounded(name+'_椅背',bx,by,.44,.065,.45,.82,.025,'wood',angle=angle)


def bed(name,cx,cy,sx,sy):
    rounded(name+'_床架',cx,cy,sx+.10,sy+.10,.10,.31,.06,'wood')
    rounded(name+'_床垫',cx,cy,sx,sy,.31,.49,.09,'white')
    rounded(name+'_床头',cx+sx/2+.025,cy,.09,sy+.15,.10,.96,.025,'wood')
    rounded(name+'_被褥',cx-.23,cy,sx-.51,sy-.05,.49,.535,.06,'linen')
    rounded(name+'_床尾毯',cx-sx/2+.32,cy,.58,sy-.04,.535,.55,.025,'bed_throw')
    for d in [-1,1]:
        rounded(name+'_枕头'+str(d),cx+sx/2-.30,cy+d*sy*.24,.42,sy*.38,.50,.61,.10,'white')


def toilet(name,x,y):
    rounded(name+'_水箱',x,y+.23,.38,.19,.05,.75,.045,'white')
    ellipse(name+'_底座',x,y-.035,.19,.26,.04,.33,'white')
    ellipse(name+'_座圈',x,y-.065,.205,.275,.33,.415,'white')
    ellipse(name+'_内槽',x,y-.09,.125,.18,.416,.418,'bath')


def vanity(name,x,y,width=.60):
    rounded(name+'_柜体',x,y,.50,width,.03,.77,.025,'wood')
    rounded(name+'_台面',x,y,.54,width+.03,.77,.81,.025,'counter')
    ellipse(name+'_洗手盆',x,y,.18,min(.22,width*.35),.812,.845,'white')
    ellipse(name+'_盆内',x,y,.13,min(.17,width*.28),.846,.849,'bath')


def build_contents():
    box('玄关鞋柜',.27,.66,6.53,7.61,.026,1.00,'counter','furniture')
    rounded('玄关换鞋凳',1.54,7.07,.40,.86,.05,.44,.06,'wood')
    box('厨房北侧地柜',2.18,4.65,7.37,7.90,.03,.85,'wood','furniture')
    box('厨房北侧台面',2.16,4.69,7.35,7.92,.85,.90,'counter','furniture')
    box('厨房L形地柜',4.14,4.67,6.67,7.40,.03,.85,'wood','furniture')
    box('厨房L形台面',4.11,4.70,6.65,7.41,.85,.90,'counter','furniture')
    rounded('厨房水槽',3.20,7.64,.63,.39,.901,.92,.055,'dark')
    rounded('水槽内胆',3.20,7.64,.53,.29,.921,.923,.04,'bath')
    box('厨房灶台',4.40-.215,4.40+.215,6.80,7.22,.901,.92,'dark','furniture')
    for yy in [6.91,7.12]:
        ellipse('灶具示意',4.40,yy,.09,.085,.921,.925,'frame')
    rounded('餐桌',2.89,5.12,1.02,1.35,.68,.74,.08,'wood')
    for x,angle in [(2.15,90),(3.64,-90)]:
        for y in [4.77,5.47]:
            chair('餐椅',x,y,angle)
    rounded('客厅地毯',2.60,1.91,2.13,2.30,.027,.038,.07,'rug')
    rounded('客厅沙发底座',3.66,1.96,.84,1.90,.08,.38,.09,'wood')
    rounded('沙发靠背',4.01,1.96,.15,1.90,.32,.86,.05,'fabric')
    for y in [1.51,2.41]:
        rounded('沙发坐垫',3.59,y,.63,.82,.38,.49,.06,'fabric')
    for y in [1.08,2.84]:
        rounded('沙发扶手',3.66,y,.84,.15,.30,.65,.055,'fabric')
    rounded('客厅茶几',2.44,1.97,.65,1.05,.31,.39,.08,'counter')
    chair('客厅休闲椅',2.05,2.95,0)
    rounded('电视柜',.44,1.97,.40,1.72,.04,.36,.025,'wood')
    box('电视屏幕示意',.29,.35,1.36,2.59,.69,1.40,'dark','furniture')
    bed('主卧双人床',9.54,1.50,2.05,1.80)
    for y in [.31,2.70]:
        rounded('主卧床头柜',10.45,y,.46,.46,.05,.52,.04,'wood')
    box('主卧衣柜',7.62,8.13,.29,1.99,.026,2.30,'counter','furniture')
    bed('次卧床',6.17,1.20,1.98,1.47)
    box('次卧衣柜',5.73,7.33,2.42,2.91,.026,2.30,'counter','furniture')
    rounded('次卧床头柜',7.02,2.17,.37,.37,.03,.45,.03,'wood')
    rounded('书房书桌',8.28,5.18,.75,1.30,.70,.76,.035,'counter')
    chair('书房座椅',7.55,5.18,-90)
    box('书房书柜',7.24,9.24,4.10,4.48,.026,2.20,'counter','furniture')
    rounded('书桌电脑',8.33,5.29,.42,.47,.761,.775,.015,'dark')
    box('键盘示意',7.96,8.07,4.92,5.44,.762,.776,'frame','furniture')
    toilet('公卫坐便器',4.90,5.28)
    vanity('公卫干区洗手台',4.78,4.43,.65)
    rounded('公卫淋浴地面',5.10,6.03,1.08,.68,.027,.039,.03,'white')
    framed_opening('公卫淋浴隔断','x',5.72,4.52,5.85,.04,2.0)
    toilet('主卫坐便器',10.49,5.16)
    vanity('主卫洗手台',10.56,4.45,.60)
    rounded('主卫淋浴地面',10.16,6.05,1.37,.63,.027,.039,.03,'white')
    framed_opening('主卫淋浴隔断','x',5.70,9.47,10.86,.04,2.0)
    # Open terrace: no roof. Grid and railings make the enlarged footprint readable.
    for x in range(1,12):
        if x<WIDTH:
            line('露台铺装竖缝',[(x,-4),(x,0)],.008,'tile_seam','terrace',-.033)
    for y in [-1,-2,-3]:
        line('露台铺装横缝',[(0,y),(WIDTH,y)],.008,'tile_seam','terrace',-.033)
    box('露台南侧边沿',0,WIDTH,-4,-3.91,-.035,.10,'wall','terrace')
    box('露台西侧边沿',WIDTH-.09,WIDTH,-4,0,-.035,.10,'wall','terrace')
    box('露台东侧边沿',0,.09,-4,0,-.035,.10,'wall','terrace')
    for x in [WIDTH*i/10 for i in range(11)]:
        box('露台南栏杆立柱',max(0,x-.025),min(WIDTH,x+.025),-3.97,-3.92,.10,1.10,'frame','terrace')
    for x in [.035,WIDTH-.035]:
        for y in [-3.94,-2.67,-1.35,-.15]:
            box('露台侧栏杆立柱',x-.022,x+.022,y-.022,y+.022,.10,1.10,'frame','terrace')
        box('露台侧扶手',x-.025,x+.025,-3.97,-.10,1.07,1.12,'frame','terrace')
    box('露台南扶手',0,WIDTH,-3.97,-3.92,1.07,1.12,'frame','terrace')
    print(json.dumps({'phase':'contents','objects':len(SCENE.objects)},ensure_ascii=False))


def dimension(a,b,label,offset_label=(0,.09)):
    line('尺寸线_'+label,[a,b],.012,'muted',z=.02)
    dx,dy = b[0]-a[0],b[1]-a[1]
    l = math.hypot(dx,dy)
    nx,ny = -dy/l*.07,dx/l*.07
    for p in [a,b]:
        line('尺寸端点',[(p[0]-nx,p[1]-ny),(p[0]+nx,p[1]+ny)],.013,'muted',z=.02)
    text('尺寸_'+label,label,(a[0]+b[0])/2+offset_label[0],
         (a[1]+b[1])/2+offset_label[1],.21,.04,'muted')


def camera(name,location,target,scale):
    data = bpy.data.cameras.new(name)
    data.type = 'ORTHO'
    data.ortho_scale = scale
    data.clip_end = 200
    o = bpy.data.objects.new(name,data)
    COL['presentation'].objects.link(o)
    o.location = location
    o.rotation_euler = (Vector(target)-o.location).to_track_quat('-Z','Y').to_euler()
    return o


def area_light(name,location,energy,size):
    d = bpy.data.lights.new(name,'AREA')
    d.energy,d.size = energy,size
    d.shape = 'DISK'
    o = bpy.data.objects.new(name,d)
    COL['presentation'].objects.link(o)
    o.location = location
    o.rotation_euler = (Vector((-5.55,2,0))-o.location).to_track_quat('-Z','Y').to_euler()


def setup_presentation():
    for args in [('客厅','客厅',1.28,3.11,.28),('餐厅','餐厅',1.32,5.22,.27),
                 ('玄关','玄关',.99,7.77,.23),('厨房','厨房',3.12,6.83,.25),
                 ('次卧','次卧',5.40,2.09,.24),('主卧','主卧',9.38,3.24,.27),
                 ('书房','书房',7.57,6.03,.25),('书房功能','可作第三卧室',7.57,5.80,.12),
                 ('公卫','公卫',5.09,6.12,.17),('洗漱区','洗漱区',5.34,4.37,.15),
                 ('主卫','主卫',9.91,5.29,.17),('主卫淋浴','淋浴',10.14,6.11,.14),
                 ('走廊','走廊',6.37,3.48,.17),('露台','南向大露台',5.55,-1.86,.42),
                 ('露台面积','11.1 m × 4.0 m · 约 44.4 ㎡',5.55,-2.32,.24)]:
        text(*args)
    text('图名','镜像户型 · 南向大露台',5.55,9.47,.48,.04)
    text('副标题','三室两厅两卫  /  俯瞰布局初稿',5.55,8.96,.23,.04,'muted')
    for x in [0,4.4,7.5,WIDTH]:
        line('开间尺寸引线',[(x,-4.15),(x,-5.27)],.009,'muted',z=.02)
    for a,b,label in [(0,4.4,'4.40 m'),(4.4,7.5,'3.10 m'),(7.5,WIDTH,'3.60 m')]:
        dimension((a,-4.68),(b,-4.68),label,(0,.10))
    dimension((0,-5.19),(WIDTH,-5.19),'11.10 m',(0,-.30))
    line('露台深度引线A',[(0,0),(-.88,0)],.009,'muted',z=.02)
    line('露台深度引线B',[(0,-4),(-.88,-4)],.009,'muted',z=.02)
    dimension((-.68,-4),(-.68,0),'4.00 m',(-.47,-.08))
    text('建模说明','内墙与门窗按照片比例还原，后续可据实测调整。',5.55,-6.02,.16,.04,'muted')
    # Compass stays geographically correct after the apartment is reflected.
    cx,cy = 10.21,8.00
    line('指南针南北',[(cx,cy-.51),(cx,cy+.61)],.017,'ink',z=.04)
    line('指南针东西',[(cx-.50,cy),(cx+.50,cy)],.012,'muted',z=.04)
    prism('北向箭头',[(cx-.12,cy+.28),(cx+.12,cy+.28),(cx,cy+.68)],.041,.045,'ink','labels')
    for body,x,y in [('北 N',cx,cy+.83),('南 S',cx,cy-.77),('东 E',cx-.77,cy-.07),('西 W',cx+.77,cy-.07)]:
        text('方位_'+body,body,x,y,.16,.05,'muted')
    # Large background lies below the architectural slab.
    box('展示背景',-30,40,-35,40,-.32,-.30,'background','presentation')
    world = bpy.data.worlds.new('户型柔和环境')
    world.use_nodes = True
    bg = next(n for n in world.node_tree.nodes if n.type=='BACKGROUND')
    bg.inputs[0].default_value = (.76,.80,.76,1)
    bg.inputs[1].default_value = .65
    SCENE.world = world
    area_light('顶部柔光',(-4,3,17),2200,16)
    area_light('南侧补光',(-7,-8,12),900,11)
    top = camera('01_俯瞰相机_北向上',(-5.55,1.88,26),(-5.55,1.88,0),18.0)
    top.rotation_euler = (0,0,0)
    camera('02_斜俯视相机',(-17,-18,25),(-5.55,2,0),19.0)
    SCENE.camera = top
    SCENE.render.resolution_x,SCENE.render.resolution_y = 1800,2000
    SCENE.render.resolution_percentage = 100
    SCENE.render.image_settings.file_format = 'PNG'
    SCENE.render.film_transparent = False
    SCENE.render.filepath = str(ROOT/'overview_top.png')
    SCENE.view_settings.exposure = .35
    if hasattr(SCENE,'eevee') and hasattr(SCENE.eevee,'taa_render_samples'):
        SCENE.eevee.taa_render_samples = 64
    # Render engine remains the verified, active BLENDER_EEVEE engine.
    for o in SCENE.objects:
        o.select_set(False)
    for area in bpy.context.screen.areas:
        if area.type == 'VIEW_3D':
            space = area.spaces.active
            overlay = space.overlay
            overlay.show_overlays = False
            region = space.region_3d
            opts = {e.identifier for e in region.bl_rna.properties['view_perspective'].enum_items}
            if 'ORTHO' in opts:
                region.view_perspective = 'ORTHO'
            region.view_rotation = Quaternion((1,0,0,0))
            region.view_location = Vector((-5.55,1.9,0))
            region.view_distance = 18
            shading = space.shading
            valid = {e.identifier for e in shading.bl_rna.properties['color_type'].enum_items}
            if 'MATERIAL' in valid:
                shading.color_type = 'MATERIAL'
    description = '''已确认：沿原图最西侧墙左右镜像，上北下南。
客餐厅在东侧；主卧、次卧与书房在西侧；入户玄关在东北侧。
南侧露台覆盖全屋南立面，宽11.1m，从室内南侧外墙向南伸出4m，约44.4平方米。
原图开间尺寸：4.4m、3.1m、3.6m；镜像后西向东为3.6m、3.1m、4.4m。
室内最大进深约8.15m，依据原图9.8m及原阳台照片比例估算，须后续核对实测。
外墙暂取0.24m、内墙0.16m、墙高2.8m；未提供层高与墙厚实测值。
门窗与家具仅为布局示意。家具可单独修改或隐藏。
09_上部门楣_俯瞰隐藏：为查看室内默认隐藏，切换完整三维展示时可启用。
原图已打包到文件中，并置于隐藏的参考图集合。
当前初稿用于核对户型布局，不作施工放线依据。
'''
    notes = bpy.data.texts.new('户型说明_尺寸假设与集合用法')
    notes.write(description)
    ROOT.joinpath('model_notes.txt').write_text(description,encoding='utf-8')
    metadata = {'mirror_axis':'original west wall x=0','coordinate_system':'X east / Y north / Z up',
                'terrace_width_m':WIDTH,'terrace_depth_m':TERRACE_DEPTH,'terrace_area_m2':44.4,
                'original_bays_m':[4.4,3.1,3.6],'mirrored_west_to_east_bays_m':[3.6,3.1,4.4],
                'indoor_depth_estimate_m':INDOOR_DEPTH,'wall_height_assumed_m':WALL_HEIGHT,
                'outer_wall_assumed_m':OUTER_WALL,'inner_wall_assumed_m':INNER_WALL}
    ROOT.joinpath('layout_parameters.json').write_text(json.dumps(metadata,ensure_ascii=False,indent=2),encoding='utf-8')
    save_model()
    print(json.dumps({'phase':'saved','blend':str(ROOT/'mirrored_house_terrace.blend'),
                      'objects':len(SCENE.objects),'terrace_area_m2':44.4},ensure_ascii=False))


def save_model():
    # Give editable components local origins without changing world geometry.
    for obj in SCENE.objects:
        if obj.type == 'MESH' and obj.data.vertices:
            center = sum((Vector(c) for c in obj.bound_box), Vector()) / 8
            obj.data.transform(Matrix.Translation(-center))
            obj.location += center
    bpy.ops.file.pack_all()
    bpy.ops.wm.save_as_mainfile(filepath=str(ROOT/'mirrored_house_terrace.blend'))


def render_previews():
    """Run separately after the scene is built and saved."""
    status = ROOT/'render_status.json'
    status.write_text(json.dumps({'state':'rendering_top'}),encoding='utf-8')
    SCENE.camera = bpy.data.objects.get('01_俯瞰相机_北向上')
    SCENE.render.resolution_x,SCENE.render.resolution_y = 1800,2000
    SCENE.render.filepath = str(ROOT/'overview_top.png')
    bpy.ops.render.render(write_still=True,scene=SCENE.name)
    status.write_text(json.dumps({'state':'rendering_oblique'}),encoding='utf-8')
    SCENE.camera = bpy.data.objects.get('02_斜俯视相机')
    COL['labels'].hide_render = True
    SCENE.render.resolution_x,SCENE.render.resolution_y = 1800,1600
    SCENE.render.filepath = str(ROOT/'overview_oblique.png')
    bpy.ops.render.render(write_still=True,scene=SCENE.name)
    COL['labels'].hide_render = False
    SCENE.camera = bpy.data.objects.get('01_俯瞰相机_北向上')
    SCENE.render.resolution_x,SCENE.render.resolution_y = 1800,2000
    SCENE.render.filepath = str(ROOT/'overview_top.png')
    status.write_text(json.dumps({'state':'complete','images':['overview_top.png','overview_oblique.png']}),encoding='utf-8')
    print('HOUSE_PREVIEWS_COMPLETE')


if __name__ == '__main__':
    build_structure()
    build_contents()
    setup_presentation()
