"""QX-450 original modular research UAV. Run in live Blender via MCP.
Units: metres. Front: -Y. No original scene data are deleted.
"""
import bpy, bmesh, math, os, json
from math import sin, cos, pi, radians, sqrt
from mathutils import Vector

OUT = r'E:\blender建模\Quadrotor_UAV'
os.makedirs(OUT, exist_ok=True)
SC = bpy.data.scenes.new('QX-450 | Research Quadrotor')
bpy.context.window.scene = SC
C, M, G, MODEL, PROPS = {}, {}, {}, [], []

def enum_set(obj, prop, value):
    valid = [i.identifier for i in obj.bl_rna.properties[prop].enum_items]
    if value in valid:
        setattr(obj, prop, value)
        return True
    return False

def socket(sockets, identifier):
    return next(s for s in sockets if s.identifier == identifier)

def col(name):
    c = bpy.data.collections.new('QX | ' + name)
    SC.collection.children.link(c)
    C[name] = c
    return c

for name in ['01 Body','02 Frame','03 Motors','04 Propellers','05 Electronics',
             '06 Battery','07 Gimbal','08 Sensors','09 Landing','90 Studio']:
    col(name)

ROOT = bpy.data.objects.new('Quadrotor_UAV', None)
C['01 Body'].objects.link(ROOT)
enum_set(ROOT,'empty_display_type','PLAIN_AXES')
ROOT.empty_display_size = .045
MODEL.append(ROOT)
ROOT['platform'] = 'QX-450 / Autonomous Sensing Research Platform'
ROOT['motor_diagonal_mm'] = 450.0
ROOT['propeller_diameter_mm'] = 254.0
ROOT['battery_dimensions_mm'] = [155.0,48.0,40.0]
ROOT['dimension_interpretation'] = '320 mm is the approximate motor-centre square span; shell 108 x 184 mm. Reference proportions take priority.'
ROOT['design_status'] = 'Visualization prototype; no claimed flight or electromagnetic performance.'

def link(obj, group, parent=None):
    C[group].objects.link(obj)
    if group != '90 Studio':
        obj.parent = ROOT if parent is None else parent
        MODEL.append(obj)
    return obj

def empty(name, group, loc=(0,0,0), parent=None):
    o = link(bpy.data.objects.new(name,None),group,parent)
    o.location = loc
    enum_set(o,'empty_display_type','PLAIN_AXES')
    o.empty_display_size = .016
    return o

for name, group in [('Main_Body','01 Body'),('Carbon_Frame','02 Frame'),
('Propeller_System','04 Propellers'),('Flight_Controller','05 Electronics'),
('Power_Distribution','05 Electronics'),('ESC_System','05 Electronics'),
('Battery_Module','06 Battery'),('Camera_Gimbal','07 Gimbal'),
('Front_Sensor_Module','08 Sensors'),('Communication_Module','08 Sensors'),
('Landing_Gear','09 Landing')]:
    G[name] = empty(name,group)

def material(name,color,metal=0,rough=.4,coat=0):
    m = bpy.data.materials.new('QX | ' + name)
    m.use_nodes = True
    m.diffuse_color = (*color,1)
    bs = next(n for n in m.node_tree.nodes if n.type=='BSDF_PRINCIPLED')
    for ident,val in [('Base Color',(*color,1)),('Metallic',metal),('Roughness',rough),('Coat Weight',coat),('Coat Roughness',.24)]:
        socket(bs.inputs,ident).default_value=val
    M[name] = m
    return m

material('Ceramic Alloy',(.59,.64,.65),.38,.31,.2)
material('Dark Anodized',(.025,.033,.039),.72,.29,.15)
material('Graphite Polymer',(.018,.023,.027),.12,.43)
material('Silver Machined',(.42,.49,.53),.92,.23)
material('Titanium Fastener',(.14,.18,.20),.92,.25)
material('Copper Windings',(.56,.17,.047),.94,.25)
material('Safety Orange',(.82,.20,.022),.30,.34)
material('Rubber',(.011,.014,.018),.0,.76)
material('PCB Soldermask',(.018,.089,.066),.32,.42)
material('Gold Contacts',(.61,.36,.082),.93,.21)
material('Cable Black',(.007,.012,.017),.0,.46)
material('Cable Red',(.49,.018,.012),.0,.36)
material('Optical Glass',(.008,.032,.045),.55,.085,.72)
material('Lens Coating',(.016,.067,.065),.77,.11,.65)
material('Marking White',(.7,.77,.78),.12,.50)
material('Carbon Fiber',(.026,.033,.039),.42,.34,.26)
material('Carbon Propeller',(.035,.043,.048),.42,.25,.34)
material('Studio Floor',(.009,.017,.024),.24,.39)
material('Status Teal',(.008,.36,.33),.12,.22)
bs=next(n for n in M['Status Teal'].node_tree.nodes if n.type=='BSDF_PRINCIPLED')
socket(bs.inputs,'Emission Color').default_value=(.01,.72,.52,1)
socket(bs.inputs,'Emission Strength').default_value=2.5

# A small packed seamless 2/2 twill, with physical UV scaling.
im=bpy.data.images.new('QX Carbon | 2x2 twill',width=256,height=256)
pixels=[]
for j in range(256):
    for i in range(256):
        u,v=i/32,j/32
        warp=(int(u)-int(v))%4 < 2
        a=u%1 if warp else v%1
        filament=.88+.12*cos(2*pi*(i if warp else j)/4)
        lum=(.032+.032*sin(pi*a)**.7)*filament
        pixels.extend((lum*.87,lum*.96,lum,1))
im.pixels.foreach_set(pixels)
im.pack()
for key in ['Carbon Fiber','Carbon Propeller']:
    nt=M[key].node_tree
    bs=next(n for n in nt.nodes if n.type=='BSDF_PRINCIPLED')
    tx=nt.nodes.new('ShaderNodeTexImage');tx.image=im
    enum_set(tx,'extension','REPEAT')
    coord=nt.nodes.new('ShaderNodeTexCoord')
    bump=nt.nodes.new('ShaderNodeBump')
    socket(bump.inputs,'Strength').default_value=.15
    socket(bump.inputs,'Distance').default_value=.00005
    nt.links.new(socket(coord.outputs,'UV'),socket(tx.inputs,'Vector'))
    nt.links.new(socket(tx.outputs,'Color'),socket(bs.inputs,'Base Color'))
    nt.links.new(socket(tx.outputs,'Color'),socket(bump.inputs,'Height'))
    nt.links.new(socket(bump.outputs,'Normal'),socket(bs.inputs,'Normal'))

def mesh(name,verts,faces,mat,group,parent=None,smooth=False,uv=True):
    me=bpy.data.meshes.new(name+' | geometry')
    me.from_pydata(verts,[],faces);me.update()
    bm=bmesh.new();bm.from_mesh(me)
    bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
    bm.to_mesh(me);bm.free()
    o=link(bpy.data.objects.new(name,me),group,parent)
    if mat:me.materials.append(M[mat])
    for p in me.polygons:p.use_smooth=smooth
    if uv:
        layer=me.uv_layers.new(name='Physical_Surface')
        for p in me.polygons:
            ax=max(range(3),key=lambda a:abs(p.normal[a]))
            ij=[a for a in range(3) if a != ax]
            for k in p.loop_indices:
                co=me.vertices[me.loops[k].vertex_index].co
                layer.data[k].uv=(co[ij[0]]*125,co[ij[1]]*125)
    return o

def bevel(o,w=.00065,seg=3):
    typ=[i.identifier for i in bpy.types.Modifier.bl_rna.properties['type'].enum_items]
    if 'BEVEL' in typ:
        md=o.modifiers.new('Precision edge radius',typ[typ.index('BEVEL')])
        md.width=w;md.segments=max(seg,4);md.harden_normals=True
        for face in o.data.polygons:face.use_smooth=True
    if 'WEIGHTED_NORMAL' in typ:
        md=o.modifiers.new('Planar surface normals',typ[typ.index('WEIGHTED_NORMAL')])
        md.keep_sharp=True;md.weight=50
    return o

def box(name,loc,size,mat,group,parent=None,w=.001):
    x,y,z=[s/2 for s in size]
    v=[(-x,-y,-z),(-x,-y,z),(-x,y,-z),(-x,y,z),(x,-y,-z),(x,-y,z),(x,y,-z),(x,y,z)]
    f=[(0,4,6,2),(1,3,7,5),(0,1,5,4),(2,6,7,3),(0,2,3,1),(4,5,7,6)]
    o=mesh(name,v,f,mat,group,parent);o.location=loc
    return bevel(o,min(w,min(size)*.38)) if w else o

def cylinder(name,loc,r,depth,mat,group,parent=None,n=48,axis=(0,0,1),r2=None,bev=.0003):
    r2=r if r2 is None else r2
    v=[(rad*cos(i*2*pi/n),rad*sin(i*2*pi/n),z) for rad,z in [(r,-depth/2),(r2,depth/2)] for i in range(n)]
    f=[tuple(reversed(range(n))),tuple(range(n,2*n))]+[(i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n)]
    o=mesh(name,v,f,mat,group,parent,True);o.location=loc
    o.rotation_euler=Vector(axis).to_track_quat('Z','Y').to_euler()
    for p in o.data.polygons:
        if len(p.vertices)>4:p.use_smooth=False
    return bevel(o,bev,2) if bev else o

def tube(name,p1,p2,r,mat,group,parent=None,n=24):
    a,b=Vector(p1),Vector(p2)
    return cylinder(name,(a+b)/2,r,(b-a).length,mat,group,parent,n,axis=b-a,bev=.00012)

def torus(name,loc,major,minor,mat,group,parent=None,axis=(0,0,1),n=48,m=10):
    v=[];f=[]
    for i in range(n):
        a=i*2*pi/n
        for j in range(m):
            b=j*2*pi/m
            v.append(((major+minor*cos(b))*cos(a),(major+minor*cos(b))*sin(a),minor*sin(b)))
    for i in range(n):
        for j in range(m):f.append((i*m+j,((i+1)%n)*m+j,((i+1)%n)*m+(j+1)%m,i*m+(j+1)%m))
    o=mesh(name,v,f,mat,group,parent,True);o.location=loc
    o.rotation_euler=Vector(axis).to_track_quat('Z','Y').to_euler()
    return o

def wire(name,points,rad,mat,group,parent=None):
    cu=bpy.data.curves.new(name+' | spline',type='CURVE')
    cu.materials.append(M[mat])
    enum_set(cu,'dimensions','3D');cu.bevel_depth=rad;cu.bevel_resolution=3
    sp=cu.splines.new('BEZIER');sp.bezier_points.add(len(points)-1)
    for p,co in zip(sp.bezier_points,points):
        p.co=co;enum_set(p,'handle_left_type','AUTO');enum_set(p,'handle_right_type','AUTO')
    return link(bpy.data.objects.new(name,cu),group,parent)

def contour(w,l,c):
    x,y=w/2,l/2
    return [(-x+c,-y),(x-c,-y),(x,-y+c),(x,y-c),(x-c,y),(-x+c,y),(-x,y-c),(-x,-y+c)]

def loft(name,rings,mat,group,parent=None,cap=True):
    v=[(x,y,z) for w,l,c,z in rings for x,y in contour(w,l,c)]
    f=[]
    for k in range(len(rings)-1):
        for i in range(8):f.append((k*8+i,k*8+(i+1)%8,(k+1)*8+(i+1)%8,(k+1)*8+i))
    if cap:f += [tuple(reversed(range(8))),tuple(range(len(v)-8,len(v)))]
    return bevel(mesh(name,v,f,mat,group,parent),.0012,3)

def ringplate(name,z,outer,inner,t,mat,group,parent=None):
    loops=[contour(*outer),contour(*inner)]
    v=[(x,y,zz) for zz in [z-t/2,z+t/2] for loop in loops for x,y in loop]
    f=[]
    for i in range(8):
        j=(i+1)%8
        f.extend([(i,j,j+16,i+16),(i+8,i+24,j+24,j+8),(i+16,j+16,j+24,i+24),(i,i+8,j+8,j)])
    return bevel(mesh(name,v,f,mat,group,parent),.00045,2)

def screw(name,loc,group,parent=None,axis=(0,0,1),r=.0016):
    a=Vector(axis).normalized();l=Vector(loc)
    cylinder(name+' | head',l,r,.0011,'Titanium Fastener',group,parent,n=12,axis=a,bev=.00013)
    cylinder(name+' | socket',l+a*.00059,r*.43,.00008,'Cable Black',group,parent,n=6,axis=a,bev=0)

def text(name,body,loc,size,mat,group,parent=None,rotation=None):
    cu=bpy.data.curves.new(name+' | lettering',type='FONT');cu.body=body;cu.size=size
    cu.extrude=.000025;cu.bevel_depth=.000009
    enum_set(cu,'align_x','CENTER');enum_set(cu,'align_y','CENTER')
    cu.materials.append(M[mat]);o=link(bpy.data.objects.new(name,cu),group,parent)
    o.location=loc
    if rotation:o.rotation_euler=rotation
    return o

# Load-bearing composite sandwich and mounting outriggers.
frame=G['Carbon_Frame'];body=G['Main_Body'];land=G['Landing_Gear']
ringplate('Frame | upper open composite deck',.168,(.112,.184,.015),(.072,.131,.012),.0045,'Carbon Fiber','02 Frame',frame)
ringplate('Frame | lower open composite deck',.153,(.102,.177,.014),(.063,.126,.011),.0035,'Carbon Fiber','02 Frame',frame)
for sy in [-1,1]:
    for y in [sy*.057,sy*.026]:
        box('Frame | transverse web', (0,y,.153),(.086,.009,.0035),'Carbon Fiber','02 Frame',frame,w=.0005)
for sx in [-1,1]:
    for sy in [-1,1]:
        x,y=sx*.042,sy*.066
        cylinder('Frame | deck spacer',(x,y,.1605),.0025,.013,'Silver Machined','02 Frame',frame,n=24)
        screw('Frame | captive M3',(x,y,.171),'02 Frame',frame)
        box('Arm | split clamp',(sx*.055,sy*.071,.176),(.028,.023,.019),'Dark Anodized','02 Frame',frame,w=.002)
        for dy in [-.007,.007]:screw('Arm | clamp bolt',(sx*.055,sy*.071+dy,.186),'02 Frame',frame)

D=.450/(2*sqrt(2))
motor_positions={'FL':(-D,-D),'FR':(D,-D),'RL':(-D,D),'RR':(D,D)}
for code,(mx,my) in motor_positions.items():
    sx,sy=(1 if mx>0 else -1),(1 if my>0 else -1)
    start=Vector((sx*.056,sy*.073,.177));end=Vector((mx,my,.182))
    arm=tube('Arm_'+code+' | woven carbon tube',start,end,.0075,'Carbon Fiber','02 Frame',frame,n=40)
    axis=(end-start).normalized()
    for fraction in [.07,.86,.93]:
        pos=start.lerp(end,fraction)
        cylinder('Arm_'+code+' | machined clamp',pos,.0088,.012,'Dark Anodized','02 Frame',frame,axis=axis)
        torus('Arm_'+code+' | orange witness band',pos,.0088,.00045,'Safety Orange','02 Frame',frame,axis=axis,n=32,m=8)
    plate=box('Motor_'+code+' | mounting plate',(mx,my,.180),(.037,.043,.0035),'Carbon Fiber','02 Frame',frame,w=.003)
    for ox in [-.012,.012]:
        for oy in [-.015,.015]:screw('Motor_'+code+' | mount M2',(mx+ox,my+oy,.182),'02 Frame',frame,r=.0011)
    module=empty('Motor_'+code,'03 Motors');G['Motor_'+code]=module
    module['position_code']=code;module['diameter_mm']=28;module['motor_height_mm']=30
    cylinder('Motor_'+code+' | stator base',(mx,my,.186),.014,.006,'Silver Machined','03 Motors',module)
    torus('Motor_'+code+' | lower isolation ring',(mx,my,.189),.0135,.0011,'Dark Anodized','03 Motors',module)
    cylinder('Motor_'+code+' | vented rotor bell',(mx,my,.200),.014,.017,'Dark Anodized','03 Motors',module)
    torus('Motor_'+code+' | copper stator rim',(mx,my,.210),.0115,.0010,'Copper Windings','03 Motors',module)
    for k in range(12):
        a=k*2*pi/12
        torus('Motor_'+code+' | winding %02d'%k,(mx+.0095*cos(a),my+.0095*sin(a),.2112),.002,.00048,'Copper Windings','03 Motors',module,n=20,m=6)
        pos=(mx+.01405*cos(a),my+.01405*sin(a),.201)
        fin=box('Motor_'+code+' | cooling slot',pos,(.0006,.0023,.010),'Cable Black','03 Motors',module,w=.0002)
        fin.rotation_euler.z=a
    cylinder('Motor_'+code+' | upper bearing',(mx,my,.215),.0057,.004,'Silver Machined','03 Motors',module)
    cylinder('Motor_'+code+' | drive shaft',(mx,my,.219),.002,.009,'Titanium Fastener','03 Motors',module,n=24)
    pivot=empty('Propeller_'+code+'_'+('CW' if code in ['FL','RR'] else 'CCW'),'04 Propellers',(mx,my,.2205),G['Propeller_System'])
    pivot['rotation_direction']='CW' if code in ['FL','RR'] else 'CCW'
    pivot['diameter_mm']=254
    pivot.rotation_euler.z=radians(23 if code in ['FL','RR'] else -23)
    PROPS.append(pivot)
    cylinder('Propeller_'+code+' | centre hub',(0,0,.0015),.0078,.005,'Dark Anodized','04 Propellers',pivot,n=40)
    cylinder('Propeller_'+code+' | lock cap',(0,0,.0060),.0060,.004,'Silver Machined','04 Propellers',pivot,n=32)
    screw('Propeller_'+code+' | shaft lock',(0,0,.0083),'04 Propellers',pivot,r=.0014)
    handed=1 if code in ['FL','RR'] else -1
    stations=[(.006,.010,0,23),(.018,.018,.000,21),(.042,.024,.003,15),(.076,.023,.008,11),(.108,.018,.014,7),(.123,.008,.018,5),(.127,.0008,.019,4)]
    for blade_index in range(2):
        verts=[];faces=[];segments=10
        for rr,chord,sweep,pitch in stations:
            for top in [True,False]:
                for j in range(segments+1):
                    t=j/segments
                    yy=handed*(sweep+(t-.40)*chord)
                    camber=.00095*sin(pi*t)
                    thick=max(.00009,.00065*sin(pi*t)**.65)*(1 if top else -1)
                    zz=.001+(t-.4)*chord*sin(radians(pitch))+camber+thick
                    verts.append((rr,yy,zz))
        stride=2*(segments+1)
        for k in range(len(stations)-1):
            for side in range(2):
                for j in range(segments):
                    i=k*stride+side*(segments+1)+j
                    faces.append((i,i+1,i+1+stride,i+stride))
            for j in [0,segments]:
                a=k*stride+j;b=a+segments+1
                faces.append((a,a+stride,b+stride,b))
        for k in [0,len(stations)-1]:
            for j in range(segments):
                a=k*stride+j;b=a+segments+1
                faces.append((a,b,b+1,a+1))
        blade=mesh('Propeller_'+code+' | curved blade '+str(blade_index+1),verts,faces,'Carbon Propeller','04 Propellers',pivot,True)
        blade.rotation_euler.z=blade_index*pi
        # Small safety-tip insert follows the same blade pitch.
        tip=box('Propeller_'+code+' | tip mark '+str(blade_index+1),(.120,handed*.017,.002),(.002,.006,.0006),'Safety Orange','04 Propellers',pivot,w=.0002)
        tip.rotation_euler.z=blade_index*pi
        tip.location.x*=1 if blade_index==0 else -1;tip.location.y*=1 if blade_index==0 else -1

# Removable chamfered aerospace shell and panel seams.
loft('Body | lower carbon perimeter',[(.109,.184,.017,.167),(.109,.184,.017,.177)],'Carbon Fiber','01 Body',body)
loft('Body | removable alloy upper fairing',[(.108,.182,.019,.178),(.104,.177,.020,.191),(.081,.156,.020,.210)],'Ceramic Alloy','01 Body',body)
loft('Body | hatch gasket',[(.063,.117,.010,.2101),(.063,.117,.010,.2120)],'Rubber','01 Body',body)
loft('Body | maintenance hatch',[(.060,.113,.009,.2116),(.058,.110,.009,.2140)],'Ceramic Alloy','01 Body',body)
for sx in [-1,1]:
    rail=box('Body | safety-orange side rail',(sx*.0535,.004,.184),(.0022,.065,.0043),'Safety Orange','01 Body',body,w=.0007)
    for sy in [-1,1]:
        screw('Body | hatch captive screw',(sx*.025,sy*.046,.215),'01 Body',body,r=.0014)
        screw('Body | shell captive screw',(sx*.042,sy*.066,.201),'01 Body',body,r=.00145)
    for k in range(8):
        vent=box('Body | side cooling louvre',(sx*.0529,-.022+k*.006,.190),(.0012,.0031,.009),'Graphite Polymer','01 Body',body,w=.0006)
        vent.rotation_euler.y=sx*radians(20)
    text('Body | autonomy identification '+str(sx),'QX / 450',(sx*.054,.040,.1865),.0055,'Marking White','01 Body',body,(pi/2,0,sx*pi/2))
text('Body | top platform marking','QX-450',(0,-.037,.21415),.010,'Dark Anodized','01 Body',body)
text('Body | top research marking','AUTONOMY  /  RESEARCH',(0,-.049,.21415),.0025,'Dark Anodized','01 Body',body)
box('Body | orange hatch stripe',(.023,-.026,.2142),(.002,.030,.00018),'Safety Orange','01 Body',body,w=.00007)

# Four independent tube legs, shock bushings, and two supporting skid rails.
for sx in [-1,1]:
    for sy in [-1,1]:
        name=('L' if sx<0 else 'R')+('F' if sy<0 else 'R')
        a=Vector((sx*.044,sy*.063,.158));b=Vector((sx*.113,sy*.119,.016))
        leg=empty('Landing_Leg_'+name,'09 Landing',parent=land)
        tube('Landing '+name+' | composite strut',a,b,.0035,'Carbon Fiber','09 Landing',leg,n=28)
        axis=(b-a).normalized()
        cylinder('Landing '+name+' | upper joint',a,.006,.016,'Dark Anodized','09 Landing',leg,axis=(1,0,0))
        screw('Landing '+name+' | hinge bolt',a+Vector((sx*.009,0,0)),'09 Landing',leg,axis=(sx,0,0),r=.0022)
        for fraction in [.13,.18,.75,.84]:
            pos=a.lerp(b,fraction)
            cylinder('Landing '+name+' | compression sleeve',pos,.0045,.009,'Silver Machined' if fraction<.3 else 'Dark Anodized','09 Landing',leg,axis=axis)
        torus('Landing '+name+' | shock bushing',a.lerp(b,.20),.004,.0011,'Rubber','09 Landing',leg,axis=axis,n=24,m=8)
        tube('Landing '+name+' | brace',(sx*.028,sy*.038,.133),a.lerp(b,.60),.0017,'Titanium Fastener','09 Landing',leg,n=16)
        box('Landing '+name+' | rubber foot',(sx*.113,sy*.125,.007),(.022,.034,.012),'Rubber','09 Landing',leg,w=.004)
        box('Landing '+name+' | orange shoe',(sx*.113,sy*.125,.0015),(.024,.036,.002),'Safety Orange','09 Landing',leg,w=.001)
    tube('Landing | '+('left' if sx<0 else 'right')+' composite skid',(sx*.113,-.145,.010),(sx*.113,.145,.010),.0047,'Carbon Fiber','09 Landing',land,n=32)
    for sy in [-1,1]:
        cylinder('Landing | elastomer end plug',(sx*.113,sy*.146,.010),.0058,.012,'Rubber','09 Landing',land,n=32,axis=(0,1,0))

enum_set(SC.unit_settings,'system','METRIC')
SC.unit_settings.scale_length=1
enum_set(SC.unit_settings,'length_unit','MILLIMETERS')
SC['uav_build_stage']='1 / structure and propulsion'
for area in bpy.context.screen.areas:
    if area.type=='VIEW_3D':
        space=area.spaces.active
        enum_set(space.shading,'type','MATERIAL')
        space.overlay.show_overlays=False
        space.clip_start=.001;space.clip_end=100
        reg=space.region_3d
        reg.view_distance=.89;reg.view_location=(0,0,.123)
        reg.view_rotation=Vector((.75,-1,.6)).to_track_quat('Z','Y')
print(json.dumps({'stage':1,'scene':SC.name,'model_objects':len(MODEL),'motor_diagonal_m':2*sqrt(2)*D,'height_m':.250}))
