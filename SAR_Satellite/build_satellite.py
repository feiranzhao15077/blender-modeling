"""Original SAR research exhibition spacecraft. Units: metres, Blender 5.2.
X = solar wing span; -Y = radar deployment side; Z = zenith.
Run: blender --background --factory-startup --python build_satellite.py
"""
import bpy, math, os, json, random
import numpy as np
from mathutils import Vector, Matrix
from math import pi, sin, cos, radians

OUT = os.path.dirname(os.path.abspath(__file__))
SC = bpy.context.scene
COL, MAT, MODULE, MODEL = {}, {}, {}, []
ROOT = None
random.seed(62)

def enum_set(obj, prop, value):
    options = [i.identifier for i in obj.bl_rna.properties[prop].enum_items]
    if value in options:
        setattr(obj, prop, value)
        return True
    return False

def collection(name):
    c = bpy.data.collections.new(name)
    SC.collection.children.link(c)
    COL[name] = c
    return c

def link(obj, col, parent=None, model=True):
    COL[col].objects.link(obj)
    obj.parent = parent
    if model:
        MODEL.append(obj)
    return obj

def empty(name, col, parent=None, loc=(0,0,0), explode=None):
    ob = link(bpy.data.objects.new(name, None), col, parent)
    ob.location = loc
    enum_set(ob, 'empty_display_type', 'PLAIN_AXES')
    ob.empty_display_size = .18
    if explode is not None:
        MODULE[name] = ob
        ob['explode_vector_m'] = list(explode)
        ob['assembled_location_m'] = list(loc)
    return ob

def mesh(name, vertices, faces, material, col, parent, smooth=False, uv=None):
    me = bpy.data.meshes.new(name+' | mesh')
    me.from_pydata(vertices, [], faces)
    me.update()
    if material:
        me.materials.append(MAT[material])
    for p in me.polygons:
        p.use_smooth = smooth
    if uv is not None:
        layer = me.uv_layers.new(name='UVMap')
        layer.active_render = True
        for p in me.polygons:
            for li in p.loop_indices:
                layer.data[li].uv = uv[me.loops[li].vertex_index]
    return link(bpy.data.objects.new(name, me), col, parent)

def bevel(ob, width=.012, segments=3):
    m = ob.modifiers.new('Machined edge radius', 'BEVEL')
    m.width, m.segments = width, segments
    enum_set(m, 'limit_method', 'ANGLE')
    n = ob.modifiers.new('Corner normals', 'WEIGHTED_NORMAL')
    n.keep_sharp = True
    return ob

def box(name, pos, size, mat, col, parent, radius=.01, rot=None):
    x,y,z = [s/2 for s in size]
    v = [(-x,-y,-z),(-x,-y,z),(-x,y,-z),(-x,y,z),
         (x,-y,-z),(x,-y,z),(x,y,-z),(x,y,z)]
    f = [(0,4,6,2),(1,3,7,5),(0,1,5,4),(2,6,7,3),(0,2,3,1),(4,5,7,6)]
    ob = mesh(name,v,f,mat,col,parent)
    ob.location = pos
    if rot: ob.rotation_euler = rot
    if radius: bevel(ob,radius)
    return ob

def cylinder(name, pos, r, depth, mat, col, parent, axis=(0,0,1), n=32, r2=None, radius=.003):
    r2 = r if r2 is None else r2
    v = [(rr*cos(2*pi*i/n),rr*sin(2*pi*i/n),z) for rr,z in [(r,-depth/2),(r2,depth/2)] for i in range(n)]
    f = [tuple(range(n-1,-1,-1)),tuple(range(n,n*2))]
    f += [(i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n)]
    ob = mesh(name,v,f,mat,col,parent,True)
    ob.location = pos
    ob.rotation_euler = Vector(axis).to_track_quat('Z','Y').to_euler()
    ob.data.polygons[0].use_smooth = False
    ob.data.polygons[1].use_smooth = False
    if radius: bevel(ob,radius,2)
    return ob

def ring(name, pos, outer, inner, depth, mat, col, parent, axis=(0,0,1), n=32):
    v = [(r*cos(2*pi*i/n),r*sin(2*pi*i/n),z) for z in [-depth/2,depth/2] for r in [outer,inner] for i in range(n)]
    f=[]
    for i in range(n):
        j=(i+1)%n
        f += [(i,j,j+2*n,i+2*n),(i+n,i+3*n,j+3*n,j+n),
              (i,i+n,j+n,j),(i+2*n,j+2*n,j+3*n,i+3*n)]
    ob=mesh(name,v,f,mat,col,parent,True)
    ob.location=pos
    ob.rotation_euler=Vector(axis).to_track_quat('Z','Y').to_euler()
    return ob

def rod(name,a,b,r,mat,col,parent,n=16):
    a,b=Vector(a),Vector(b)
    return cylinder(name,(a+b)/2,r,(b-a).length,mat,col,parent,b-a,n,radius=0)

def cable(name, points, r, mat, col, parent):
    cu=bpy.data.curves.new(name+' | route','CURVE')
    enum_set(cu,'dimensions','3D')
    cu.resolution_u=8
    cu.bevel_depth=r
    cu.bevel_resolution=2
    s=cu.splines.new('BEZIER');s.bezier_points.add(len(points)-1)
    for p,co in zip(s.bezier_points,points):
        p.co=co
        enum_set(p,'handle_left_type','AUTO');enum_set(p,'handle_right_type','AUTO')
    cu.materials.append(MAT[mat])
    return link(bpy.data.objects.new(name,cu),col,parent)

BOLT_CACHE={}
def bolt(name, pos, col, parent, axis=(0,0,1), scale=1.0, mat='Titanium'):
    key=(mat,round(scale,3))
    if key not in BOLT_CACHE:
        proto=cylinder(name,pos,.018*scale,.012*scale,mat,col,parent,axis,n=6,radius=.001*scale)
        BOLT_CACHE[key]=proto
        return proto
    proto=BOLT_CACHE[key]
    ob=proto.copy();ob.data=proto.data
    ob.name=name;link(ob,col,parent)
    ob.location=pos
    ob.rotation_euler=Vector(axis).to_track_quat('Z','Y').to_euler()
    return ob

def label(name, text, pos, size, col, parent, mat='Label_White', rot=(pi/2,0,0)):
    cu=bpy.data.curves.new(name+' | engraving','FONT')
    cu.body=text;cu.size=size;cu.extrude=.00035;cu.space_character=1.1
    cu.materials.append(MAT[mat])
    ob=link(bpy.data.objects.new(name,cu),col,parent)
    ob.location=pos;ob.rotation_euler=rot
    return ob

def png_texture(name, rgb):
    h,w=rgb.shape[:2]
    rgba=np.ones((h,w,4),dtype=np.float32);rgba[:,:,:3]=np.clip(rgb,0,1)
    im=bpy.data.images.new(name,width=w,height=h,alpha=False)
    im.pixels.foreach_set(rgba.ravel())
    im.filepath_raw=os.path.join(OUT,'textures',name+'.png')
    enum_set(im,'file_format','PNG');im.save()
    path=im.filepath_raw
    bpy.data.images.remove(im)
    im=bpy.data.images.load(path,check_existing=False)
    im.name=name;im.pack()
    return im

def material(name,color,metal=0,rough=.4,coat=0,texture=None,noise=None):
    m=bpy.data.materials.new(name);m.use_nodes=True
    bs=next(n for n in m.node_tree.nodes if n.type=='BSDF_PRINCIPLED')
    bs.inputs['Base Color'].default_value=(*color,1)
    bs.inputs['Metallic'].default_value=metal
    bs.inputs['Roughness'].default_value=rough
    bs.inputs['Coat Weight'].default_value=coat
    bs.inputs['Coat Roughness'].default_value=.14
    m.diffuse_color=(*color,1)
    if texture:
        t=m.node_tree.nodes.new('ShaderNodeTexImage');t.image=texture
        uv=m.node_tree.nodes.new('ShaderNodeUVMap');uv.uv_map='UVMap'
        m.node_tree.links.new(uv.outputs['UV'],t.inputs['Vector'])
        m.node_tree.links.new(t.outputs['Color'],bs.inputs['Base Color'])
    if noise:
        t=m.node_tree.nodes.new('ShaderNodeTexNoise')
        enum_set(t,'noise_dimensions','3D');enum_set(t,'noise_type','FBM')
        t.inputs['Scale'].default_value=noise[0]
        t.inputs['Detail'].default_value=3
        b=m.node_tree.nodes.new('ShaderNodeBump')
        b.inputs['Strength'].default_value=.28
        b.inputs['Distance'].default_value=noise[1]
        m.node_tree.links.new(t.outputs['Fac'],b.inputs['Height'])
        m.node_tree.links.new(b.outputs['Normal'],bs.inputs['Normal'])
    MAT[name]=m
    return m

def make_materials():
    material('MLI_Gold',(.57,.31,.062),.92,.30,noise=(48,.005))
    material('Gold_Frame',(.48,.30,.080),.84,.27)
    material('MLI_Silver',(.60,.63,.68),.97,.28,noise=(70,.003))
    material('Aluminum',(.50,.56,.64),.88,.29)
    material('Titanium',(.14,.18,.23),.83,.30)
    material('Graphite',(.038,.046,.055),.18,.49)
    material('RF_Edge',(.11,.13,.16),.58,.39)
    material('Cable_Black',(.018,.023,.028),.03,.63)
    material('Cable_Amber',(.27,.13,.04),.28,.40)
    material('Radiator_White',(.77,.80,.82),.20,.30)
    material('Optical_Glass',(.008,.025,.06),.44,.12,.7)
    material('Label_White',(.78,.81,.85),.12,.47)
    material('Label_Black',(.013,.02,.028),0,.52)
    material('Copper',(.46,.24,.09),.82,.34)
    # Photovoltaic metallization texture: fine fingers and three main bus bars.
    n=512;y,x=np.mgrid[0:n,0:n];u=x/(n-1);v=y/(n-1)
    rng=np.random.default_rng(4)
    rgb=np.zeros((n,n,3),dtype=np.float32)
    rgb[:]=(.027,.073,.225)
    rgb+=((.015*np.sin(v*70)+.014*np.cos(u*80))[:,:,None])
    rgb+=rng.normal(0,.004,(n,n,1)).astype(np.float32)
    fingers=(y%19<1)
    rgb[fingers]=(.15,.20,.32)
    for center in [.20,.50,.80]:
        rgb[np.abs(u-center)<.006]=(.53,.53,.42)
    rgb[(x<4)|(x>507)|(y<4)|(y>507)]=(.10,.15,.25)
    tex=png_texture('PV_Cell_Metallization',rgb)
    material('Solar_Blue',(.018,.045,.18),.52,.24,.40,texture=tex)
    # Slot pattern is an illustrative microwave aperture, not a specified RF design.
    n=512;y,x=np.mgrid[0:n,0:n]
    rgb=np.ones((n,n,3),np.float32)*(.155,.17,.19)
    sx=x%22;sy=y%27
    slots=(sx>5)&(sx<17)&(sy>11)&(sy<15)
    rgb[slots]=(.059,.067,.078)
    grid=(sx==0)|(sy==0);rgb[grid]=(.13,.145,.16)
    rgb+=np.random.default_rng(8).normal(0,.002,(n,n,1)).astype(np.float32)
    tex=png_texture('SAR_Array_Aperture',rgb*.42)
    m=material('RF_Composite',(.105,.12,.14),0,.90,texture=tex)
    bs=next(n for n in m.node_tree.nodes if n.type=='BSDF_PRINCIPLED')
    bs.inputs['Specular IOR Level'].default_value=.05
    bs.inputs['IOR'].default_value=1.15

def blanket(name, center, width, height, col, parent, rot=(pi/2,0,0), mat='MLI_Gold'):
    nx,nz=28,24
    v=[];uv=[]
    phase=random.random()*5
    for j in range(nz+1):
        t=j/nz
        for i in range(nx+1):
            s=i/nx
            envelope=sin(pi*s)*sin(pi*t)
            z=(.010*sin(17*s+8*t+phase)+.006*sin(47*s-19*t+phase)
               +.003*sin(90*s+45*t))*envelope
            z+=.018*(sin(pi*s)**8)*math.exp(-t*14)
            v.append(((s-.5)*width,(t-.5)*height,z*1.85));uv.append((s,t))
    f=[(j*(nx+1)+i,j*(nx+1)+i+1,(j+1)*(nx+1)+i+1,(j+1)*(nx+1)+i)
       for j in range(nz) for i in range(nx)]
    ob=mesh(name,v,f,mat,col,parent,True,uv)
    ob.location=center;ob.rotation_euler=rot
    s=ob.modifiers.new('Blanket layer thickness','SOLIDIFY');s.thickness=.003
    return ob

def build_bus():
    c='01 | Satellite bus';p=MODULE['Bus_Structure']
    # Internal load-bearing cage and a closed, separately serviceable thermal shell.
    box('Aluminum honeycomb core',(0,0,1.55),(2.86,1.86,2.10),'Titanium',c,p,.035)
    for z in [.48,2.62]:
        box('Structural deck',(0,0,z),(3,2,.06),'Aluminum',c,p,.02)
        for y in [-1,1]:
            box('Deck edge cap',(0,y,z),(3,.07,.08),'Gold_Frame',c,p,.008)
    for x in [-1.48,1.48]:
        for y in [-.98,.98]:
            box('Corner longeron',(x,y,1.55),(.095,.095,2.17),'Gold_Frame',c,p,.012)
            for z in [.63,1.05,1.55,2.05,2.47]:
                bolt('Longeron fastener',(x,y-.054,z),c,p,(0,-1,0),.9)
    for side in [-1,1]:
        for ix in range(3):
            x=(ix-1)*.977
            blanket('Gold thermal blanket / bay %s %s'%(side,ix),(x,side*1.018,1.55),.93,2.02,c,p,
                    rot=(pi/2 if side<0 else -pi/2,0,0))
            for z in [.55,2.55]:
                box('Blanket seam tape',(x,side*1.025,z),(.94,.012,.026),'Gold_Frame',c,p,.003)
            for dx in [-.44,.44]:
                box('Vertical taped seam',(x+dx,side*1.027,1.55),(.017,.014,2.0),'Gold_Frame',c,p,.002)
                for z in [.67,1.12,1.96,2.40]:
                    bolt('MLI tie-down',(x+dx,side*1.039,z),c,p,(0,side,0),.60)
    for side in [-1,1]:
        blanket('Silver lateral thermal blanket',(side*1.515,0,1.55),1.89,2.02,c,p,
                rot=(pi/2,0,side*pi/2),mat='MLI_Silver')
        for y in [-.84,.84]:
            box('Side edge tape',(side*1.53,y,1.55),(.018,.028,1.95),'Aluminum',c,p,.003)
    blanket('Zenith thermal wrap',(0,0,2.656),2.86,1.86,c,p,rot=(0,0,0))
    # Front mounted service panels, avionics interfaces and thermal straps.
    for x,z,w,h in [(-.87,1.92,.71,.85),(.45,1.98,1.04,.74),(.82,.99,.62,.55),(-.55,.86,.84,.43)]:
        box('Thermal gasket',(x,-1.043,z),(w+.04,.022,h+.04),'Graphite',c,p,.01)
        box('Service hatch',(x,-1.068,z),(w,.025,h),'Radiator_White',c,p,.018)
        for dx in [-w/2+.035,w/2-.035]:
            for dz in [-h/2+.035,h/2-.035]:
                bolt('Captive hatch bolt',(x+dx,-1.09,z+dz),c,p,(0,-1,0),.60)
        label('Hatch part ID','AV / %02d'%int(z*11),(x-w/2+.07,-1.091,z-h/2+.10),.042,c,p,mat='Label_Black')
    box('SAR mission data plate',(.26,-1.089,1.50),(1.09,.025,.22),'Graphite',c,p,.01)
    label('Mission designation','SAR  /  EO-01',(-.20,-1.106,1.48),.109,c,p)
    label('Scientific identity','MICROWAVE REMOTE SENSING',(-.22,-1.107,1.42),.035,c,p)
    for x,z in [(-1.12,1.20),(-.20,2.25),(.60,.79),(.10,1.01)]:
        cylinder('Electrical bulkhead connector',(x,-1.113,z),.065,.10,'Titanium',c,p,(0,-1,0),24)
        ring('Connector lock ring',(x,-1.176,z),.067,.05,.017,'Gold_Frame',c,p,(0,-1,0),24)
        for k in range(4):
            a=2*pi*k/4
            bolt('Connector flange screw',(x+.080*cos(a),-1.12,z+.08*sin(a)),c,p,(0,-1,0),.48)
    for k in range(3):
        x=-1.25+k*.064
        cable('Front instrument harness',[(x,-1.085,2.5),(x+.02,-1.12,1.83),(x+.20,-1.12,1.47),
                 (x+.50,-1.14,1.15),(x+.13,-1.18,.98)],.011,'Cable_Black',c,p)
    cable('Kapton protected payload harness',[(.15,-1.14,2.47),(.02,-1.15,2.15),(-.08,-1.13,1.55),
           (.25,-1.16,1.20),(.60,-1.18,.77)],.017,'Cable_Amber',c,p)
    for x in [-1.26,-.72]:
        for z in [1.47,2.15]:
            box('Harness saddle',(x,-1.16,z),(.12,.026,.05),'Aluminum',c,p,.003)
    # Large side radiator and a detailed attached electronics tray.
    for side in [-1,1]:
        box('Optical solar reflector radiator',(side*1.548,.08,1.97),(.04,1.42,.84),'Radiator_White',c,p,.015)
        for j in range(7):
            y=-.51+j*.196
            box('Radiator tile joint',(side*1.571,y,1.97),(.004,.006,.78),'Aluminum',c,p,.001)
        for y in [-.60,.73]:
            for z in [1.59,2.34]:
                bolt('Radiator screw',(side*1.575,y,z),c,p,(side,0,0),.7)
        box('Side equipment box',(side*1.64,-.20,.95),(.28,.64,.40),'Titanium',c,p,.025)
        for j in range(11):
            y=-.47+j*.052
            box('Equipment heat sink fin',(side*1.80,y,.96),(.065,.013,.30),'Aluminum',c,p,.002)
    # Deck engineering fasteners and lifting lugs.
    for x in [-1.30,-.65,0,.65,1.30]:
        for y in [-.86,.86]:
            bolt('Deck bolt',(x,y,2.701),c,p,scale=.9)
    for x in [-1.30,1.30]:
        for y in [-.78,.78]:
            ring('Lifting lug',(x,y,2.75),.084,.049,.035,'Titanium',c,p,(1,0,0),24)
    print('BUILD bus completed',flush=True)

def face_tile(name,pos,w,h,mat,col,parent):
    # Shallow clipped-corner RF/PV plate in local XY, normal +Z.
    cut=min(w,h)*.045
    outline=[(-w/2+cut,-h/2),(w/2-cut,-h/2),(w/2,-h/2+cut),(w/2,h/2-cut),
             (w/2-cut,h/2),(-w/2+cut,h/2),(-w/2,h/2-cut),(-w/2,-h/2+cut)]
    v=[(x,y,z) for z in [-.004,.004] for x,y in outline]
    f=[tuple(range(7,-1,-1)),tuple(range(8,16))]
    f += [(i,(i+1)%8,(i+1)%8+8,i+8) for i in range(8)]
    uv=[(x/w+.5,y/h+.5) for x,y,z in v]
    ob=mesh(name,v,f,mat,col,parent,False,uv);ob.location=pos
    return ob

def build_radar():
    c='02 | SAR radar array';p=MODULE['SAR_Antenna_Panel'];t=MODULE['Support_Truss']
    box('CFRP sandwich backplane',(0,0,-.053),(8.92,1.42,.106),'Graphite',c,p,.018)
    # Six mechanically distinct 1.5 m leaves; 54 replaceable RF aperture modules.
    for leaf in range(6):
        xc=-3.75+leaf*1.5
        box('RF leaf %02d substrate'%(leaf+1),(xc,0,.009),(1.47,1.39,.037),'RF_Edge',c,p,.008)
        for ix in range(3):
            for iy in range(3):
                xx=xc+(ix-1)*.486;yy=(iy-1)*.456
                ob=face_tile('RF %02d.%d.%d'%(leaf+1,ix+1,iy+1),(xx,yy,.035),.475,.445,'RF_Composite',c,p)
                ob['role']='Illustrative microwave aperture module'
                for dx in [-.215,.215]:
                    for dy in [-.198,.198]:
                        bolt('RF module corner captive screw',(xx+dx,yy+dy,.044),c,p,scale=.34)
                box('RF witness tab',(xx+.198,yy-.166,.044),(.021,.046,.003),'Aluminum',c,p,.001)
        # Front perimeter rails and wing-fold latch knuckles.
        for yy in [-.733,.733]:
            box('Radar perimeter rail',(xc,yy,-.013),(1.50,.034,.070),'Gold_Frame',c,p,.008)
        if leaf<5:
            for yy in [-.63,.63]:
                cylinder('Antenna leaf hinge',(xc+.75,yy,-.049),.065,.16,'Titanium',c,p,(0,1,0),24)
                for off in [-.048,.048]:
                    ring('Antenna hinge collar',(xc+.75,yy+off,-.049),.072,.044,.020,'Gold_Frame',c,p,(0,1,0),24)
                box('Fold latch',(xc+.69,yy,.032),(.18,.12,.027),'Aluminum',c,p,.006)
        for yy in [-.73,.73]:
            for off in [-.61,-.30,0,.30,.61]:
                bolt('Radar edge bolt',(xc+off,yy,.030),c,p,scale=.55)
    for xx in [-4.483,4.483]:
        box('Antenna end cap',(xx,0,-.013),(.034,1.50,.07),'Gold_Frame',c,p,.009)
    label('Aperture designation','SAR / ACTIVE APERTURE',(-.69,-.717,.047),.048,c,p,rot=(0,0,0))
    # Separate three-dimensional triangular beam lattice, visible below the face.
    for yy in [-.62,.62]:
        rod('Truss upper chord',(-4.43,yy,-.104),(4.43,yy,-.104),.023,'Titanium',c,t)
    rod('Truss lower chord',(-4.30,0,-.292),(4.30,0,-.292),.030,'Gold_Frame',c,t)
    for i in range(13):
        xx=-4.35+i*.725
        for yy in [-.62,.62]:
            rod('Triangular transverse rib',(xx,0,-.292),(xx,yy,-.104),.016,'Titanium',c,t)
        if i<12:
            xn=xx+.725
            rod('Diagonal lattice strut',(xx,-.62,-.104),(xn,0,-.292),.014,'Gold_Frame',c,t)
            rod('Diagonal lattice strut',(xx,.62,-.104),(xn,0,-.292),.014,'Gold_Frame',c,t)
        cylinder('Truss clevis node',(xx,0,-.292),.044,.040,'Aluminum',c,t,n=16,radius=0)
    for xx in [-3.5,-1.05,1.05,3.5]:
        box('RF rear electronics block',(xx,0,-.158),(.31,.42,.095),'Aluminum',c,p,.01)
        for iy in range(5):
            box('RF block cooling fin',(xx,-.14+iy*.07,-.221),(.28,.012,.040),'Titanium',c,p,.002)
    for yy in [-.53,.53]:
        cable('Aperture rear feed harness',[(-4.25,yy,-.15),(-2.2,yy,-.155),(0,yy,-.156),(2.2,yy,-.155),(4.25,yy,-.15)],.012,'Cable_Black',c,p)
    # Payload processing module, mounted under the spacecraft.
    p=MODULE['SAR_Payload_Module']
    box('Payload aluminum casing',(0,0,.415),(1.88,1.40,.45),'Aluminum',c,p,.045)
    for x in [-.84,.84]:
        for y in [-.60,.60]:
            rod('Payload support strut',(x,y,.54),(x,y,.69),.053,'Gold_Frame',c,p)
    for x in [-.63,0,.63]:
        box('Payload processor enclosure',(x,-.744,.43),(.47,.10,.29),'Radiator_White',c,p,.015)
        cylinder('Coaxial payload feed',(x,-.86,.43),.060,.13,'Gold_Frame',c,p,(0,-1,0),24)
    for i in range(13):
        box('Payload underside cooling fin',(-.78+i*.13,0,.092),(.026,1.16,.184),'Titanium',c,p,.003)
    label('Payload name','SAR / DIGITAL PAYLOAD',(-.74,-.803,.34),.060,c,p,mat='Label_Black')
    print('BUILD phased array completed',flush=True)

def build_deployment():
    c='03 | Deployment mechanism';p=MODULE['Antenna_Deployment_Mechanism']
    for x in [-1.04,1.04]:
        box('Bus hinge hard point',(x,-1.00,.72),(.34,.23,.25),'Aluminum',c,p,.022)
        cylinder('Antenna root rotation bearing',(x,-1.15,.72),.132,.27,'Titanium',c,p,(1,0,0),40)
        ring('Root bearing retaining collar',(x-.16,-1.15,.72),.14,.076,.035,'Gold_Frame',c,p,(1,0,0),32)
        cylinder('Root joint servo motor',(x+.19,-1.15,.72),.108,.14,'Aluminum',c,p,(1,0,0),32)
        a=Vector((x,-1.17,.71));b=Vector((x,-1.82,.42));d=Vector((x,-2.04,.47))
        for dx in [-.062,.062]:
            rod('Box-section deploy arm',a+Vector((dx,0,0)),b+Vector((dx,0,0)),.042,'Gold_Frame',c,p)
            rod('Distal deploy arm',b+Vector((dx,0,0)),d+Vector((dx,0,0)),.033,'Titanium',c,p)
        for s in [.22,.50,.78]:
            q=a.lerp(b,s)
            rod('Deploy arm cross tie',q+Vector((-.080,0,0)),q+Vector((.08,0,0)),.019,'Aluminum',c,p)
        cylinder('Elbow mechanical joint',b,.093,.23,'Titanium',c,p,(1,0,0),32)
        ring('Elbow joint lock ring',b+Vector((-.13,0,0)),.098,.052,.025,'Gold_Frame',c,p,(1,0,0),24)
        cylinder('Array clevis pin',d,.086,.25,'Aluminum',c,p,(1,0,0),32)
        rod('Linear actuator barrel',(x+.18,-1.05,.65),(x+.18,-1.61,.31),.071,'Titanium',c,p,24)
        rod('Actuator piston',(x+.18,-1.54,.36),(x+.18,-1.98,.44),.025,'Aluminum',c,p,24)
        cable('Deployment umbilical',[(x-.16,-1.03,.64),(x-.16,-1.30,.50),(x-.16,-1.74,.26),
                (x-.13,-2.04,.44),(x-.22,-2.17,.37)],.020,'Cable_Black',c,p)
        for xx in [x-.12,x+.12]:
            for z in [.62,.82]:
                bolt('Hard point fastener',(xx,-1.132,z),c,p,(0,-1,0),.90)
    rod('Deployment bridge',(-1.12,-2.04,.43),(1.12,-2.04,.43),.041,'Gold_Frame',c,p)

def build_solar():
    c='04 | Solar power system'
    for side,side_name in [(-1,'Left'),(1,'Right')]:
        p=MODULE['Solar_Array_'+side_name]
        # Root yoke, drive assembly and in-plane CFRP braces.
        cylinder('Solar array rotary drive',(side*1.65,0,1.81),.16,.30,'Titanium',c,p,(1,0,0),40)
        ring('Solar root bearing collar',(side*1.82,0,1.81),.177,.09,.042,'Gold_Frame',c,p,(1,0,0),32)
        for z in [1.39,2.23]:
            rod('Solar triangular yoke',(side*1.63,0,1.81),(side*2.12,0,z),.033,'Titanium',c,p)
        rod('Solar yoke end spar',(side*2.12,0,1.15),(side*2.12,0,2.47),.034,'Gold_Frame',c,p)
        for panel in range(4):
            xc=side*(2.12+.47+panel*.98)
            box('%s solar leaf %d backing'%(side_name,panel+1),(xc,.012,1.81),(.94,.066,1.40),'Graphite',c,p,.009)
            for xx in [xc-.46,xc+.46]:
                box('Solar frame long rail',(xx,-.015,1.81),(.020,.07,1.40),'Gold_Frame',c,p,.004)
            for z in [1.12,2.50]:
                box('Solar frame end rail',(xc,-.015,z),(.94,.07,.020),'Gold_Frame',c,p,.004)
            for ix in range(6):
                for iz in range(10):
                    xx=xc+(ix-2.5)*.147;zz=1.81+(iz-4.5)*.130
                    ob=face_tile('PV %s %d / cell %02d'%(side_name,panel+1,ix*10+iz+1),
                         (xx,-.034,zz),.139,.124,'Solar_Blue',c,p)
                    ob.rotation_euler=(pi/2,0,0)
            # Rear sparse lattice and panel-to-panel barrel hinges.
            rod('Solar rear diagonal',(xc-.43,.053,1.15),(xc+.43,.053,2.47),.012,'Titanium',c,p)
            rod('Solar rear diagonal',(xc+.43,.053,1.15),(xc-.43,.053,2.47),.012,'Titanium',c,p)
            for z in [1.18,1.81,2.44]:
                for xx in [xc-.457,xc+.457]:
                    bolt('Solar frame tie-down',(xx,-.057,z),c,p,(0,-1,0),.45)
            if panel<3:
                hx=side*(2.12+.94+panel*.98+.02)
                for z in [1.35,2.27]:
                    cylinder('Solar folding hinge',(hx,0,z),.040,.17,'Aluminum',c,p,(0,0,1),24,radius=.002)
                    for zz in [z-.075,z+.075]:
                        ring('Solar hinge collar',(hx,0,zz),.049,.026,.012,'Gold_Frame',c,p,n=20)
                    box('Solar hinge bracket',(hx,-.02,z),(.11,.045,.10),'Gold_Frame',c,p,.005)
        # Tip sensor protrudes to +/-6.25 m; cell/frame span stays 12.0 m.
        rod('Outboard sun sensor mast',(side*5.99,0,2.46),(side*6.222,0,2.46),.015,'Titanium',c,p)
        box('Outboard fine sun sensor',(side*6.223,-.011,2.46),(.054,.08,.070),'Radiator_White',c,p,.006)
        box('Sun sensor optical window',(side*6.223,-.053,2.46),(.029,.004,.034),'Optical_Glass',c,p,.001)
        cable('Solar power harness',[(side*1.60,.16,1.80),(side*1.87,.15,1.60),(side*2.17,.09,1.21),
                (side*3.60,.06,1.16),(side*5.82,.06,1.16)],.014,'Cable_Black',c,p)
        label('Solar wing ID','SA-%s / 4 LEAVES'%('L' if side<0 else 'R'),(side*2.30,-.055,1.125),.032,c,p,mat='Label_White')
    print('BUILD solar wings completed',flush=True)

def nozzle(name,base,axis,col,parent,scale=1):
    # Open bell with continuous outer and inner wall, rather than a capped cone.
    a=Vector(axis).normalized();q=a.to_track_quat('Z','Y')
    profile=[(.046,0),(.043,.055),(.075,.12),(.112,.19),(.128,.23),
             (.113,.23),(.098,.19),(.061,.12),(.030,.055),(.031,.018)]
    n=40;v=[]
    for r,z in profile:
        for i in range(n):
            v.append(tuple(Vector(base)+q@Vector((r*cos(i*2*pi/n),r*sin(i*2*pi/n),z))*scale))
    f=[(j*n+i,j*n+(i+1)%n,(j+1)*n+(i+1)%n,(j+1)*n+i)
       for j in range(len(profile)-1) for i in range(n)]
    ob=mesh(name,v,f,'Titanium',col,parent,True)
    ring('Thruster bell lip',Vector(base)+a*.230*scale,.130*scale,.110*scale,.017*scale,'Aluminum',col,parent,a,40)
    cylinder('Thruster valve body',Vector(base)-a*.05*scale,.064*scale,.105*scale,'Aluminum',col,parent,a,28)
    return ob

def build_systems():
    c='05 | Attitude control';p=MODULE['Attitude_Control_System']
    # Two optical star trackers on zenith: housing, baffles and recessed glass.
    for x,y,ax in [(-.75,.25,(-.35,-.36,.87)),(.76,.47,(.25,.36,.90))]:
        box('Star tracker mount',(x,y,2.733),(.36,.35,.14),'Titanium',c,p,.02)
        base=Vector((x,y,2.82));axis=Vector(ax).normalized()
        cylinder('Star tracker optical housing',base,.144,.25,'Aluminum',c,p,axis,40)
        ring('Star tracker light baffle',base+axis*.163,.159,.113,.103,'Titanium',c,p,axis,40)
        cylinder('Recessed optical lens',base+axis*.132,.109,.013,'Optical_Glass',c,p,axis,40,radius=0)
        for off in [-.08,.08]:
            bolt('Star tracker foot bolt',(x+off,y-.13,2.813),c,p,scale=.55)
    # Coarse sun sensors and magnetometer heads are restrained engineering shapes.
    for x in [-1.17,1.17]:
        box('Coarse sun sensor',(x,-.40,2.77),(.21,.23,.17),'Radiator_White',c,p,.015)
        box('Sun sensor upper window',(x,-.40,2.859),(.14,.14,.009),'Optical_Glass',c,p,.003)
    cable('Attitude deck harness',[(-.76,.30,2.70),(-.32,.55,2.69),(.52,.55,2.69),(.76,.47,2.71)],.012,'Cable_Black',c,p)
    p=MODULE['Reaction_Wheel_Module']
    box('Reaction wheel isolator tray',(0,0,.92),(1.54,1.26,.065),'Aluminum',c,p,.015)
    for x,y,axis in [(-.43,-.30,(0,0,1)),(.43,-.30,(.56,0,.83)),(0,.37,(0,.60,.80))]:
        center=Vector((x,y,1.11));a=Vector(axis)
        cylinder('Reaction wheel sealed can',center,.242,.27,'Titanium',c,p,a,40)
        ring('Wheel lid flange',center+a*.145,.247,.188,.035,'Aluminum',c,p,a,40)
        cylinder('Wheel lid',center+a*.163,.184,.020,'Radiator_White',c,p,a,32)
        cylinder('Wheel motor end cap',center-a*.176,.095,.065,'Aluminum',c,p,a,28)
    c='06 | Propulsion';p=MODULE['Thruster_Module']
    for x in [-1.39,1.39]:
        for y in [-.79,.79]:
            box('RCS cluster bracket',(x,y,.75),(.21,.29,.30),'Aluminum',c,p,.018)
            nozzle('Reaction control thruster',(x,y-.12,.78),(x*.38,-.83,-.13),c,p,.8)
            nozzle('Nadir reaction control thruster',(x,y,.60),(0,0,-1),c,p,.72)
            cable('RCS feed line',[(x*.89,y,.65),(x*.92,y,.89),(x,y,.99),(x,y-.05,.85)],.012,'Copper',c,p)
    for x in [-.48,.48]:
        cylinder('Propellant tank',(x,.43,1.51),.30,.65,'MLI_Silver',c,p,n=48)
        cylinder('Tank upper dome',(x,.43,1.86),.29,.14,'Aluminum',c,p,n=40,r2=.15)
        cylinder('Tank lower dome',(x,.43,1.16),.15,.14,'Aluminum',c,p,n=40,r2=.29)
        for z in [1.28,1.74]:
            ring('Propellant tank mounting band',(x,.43,z),.318,.29,.045,'Titanium',c,p,n=40)
    c='07 | Power and communication';p=MODULE['Battery_Module']
    box('Battery tray',(0,-.12,1.47),(1.56,1.29,.08),'Aluminum',c,p,.015)
    for ix in range(6):
        x=-.64+ix*.255
        box('Battery pack',(x,-.12,1.65),(.23,1.06,.27),'Graphite',c,p,.023)
        for y in [-.50,.26]:
            box('Battery containment strap',(x,y,1.80),(.232,.045,.025),'Aluminum',c,p,.004)
        box('Battery bus bar',(x,-.69,1.72),(.17,.06,.045),'Copper',c,p,.004)
    p=MODULE['Communication_Antenna']
    # A modest high-gain reflector with a true concave paraboloid and feed tripod.
    dish=empty('High gain antenna gimbal',c,p,loc=(.09,-.17,2.79))
    dish.rotation_euler=(radians(25),radians(-15),0)
    cylinder('High gain mounting stalk',(0,0,-.028),.077,.25,'Titanium',c,dish,n=32)
    n=64;nr=12;r=.286;v=[];uv=[]
    for j in range(nr+1):
        rr=r*j/nr
        for i in range(n):
            a=i*2*pi/n;zz=.13*(rr/r)**2
            v.append((rr*cos(a),rr*sin(a),zz));uv.append((i/n,j/nr))
    f=[(j*n+i,j*n+(i+1)%n,(j+1)*n+(i+1)%n,(j+1)*n+i) for j in range(nr) for i in range(n)]
    reflector=mesh('Communication paraboloid',v,f,'MLI_Silver',c,dish,True,uv)
    m=reflector.modifiers.new('Reflector shell','SOLIDIFY');m.thickness=.009
    ring('Reflector rolled rim',(0,0,.13),.292,.278,.014,'Aluminum',c,dish,n=64)
    for a in [0,2*pi/3,4*pi/3]:
        rod('Communication feed tripod',(.26*cos(a),.26*sin(a),.11),(0,0,.35),.009,'Titanium',c,dish)
    cylinder('Communication feed horn',(0,0,.32),.035,.09,'Gold_Frame',c,dish,n=24,r2=.062)
    # Low-gain antenna and TT&C radome.
    box('TT&C radome',(1.03,.69,2.81),(.33,.35,.25),'Radiator_White',c,p,.07)
    cylinder('Low gain antenna base',(-1.07,.72,2.76),.072,.15,'Titanium',c,p,n=24)
    rod('Low gain monopole',(-1.07,.72,2.82),(-1.07,.72,3.20),.010,'Aluminum',c,p,n=12)
    print('BUILD spacecraft subsystems completed',flush=True)

def fcurves(action):
    # Blender 4.4+ slotted actions.
    if hasattr(action,'fcurves'):
        return list(action.fcurves)
    return [f for layer in action.layers for strip in layer.strips for bag in strip.channelbags for f in bag.fcurves]

def push_action(ob,track_name,start):
    action=ob.animation_data.action
    action.name=ob.name+' | '+track_name
    for f in fcurves(action):
        for k in f.keyframe_points:
            enum_set(k,'interpolation','LINEAR' if track_name=='Orbit_360' else 'BEZIER')
    slot=ob.animation_data.action_slot if hasattr(ob.animation_data,'action_slot') else None
    track=ob.animation_data.nla_tracks.new();track.name=track_name
    strip=track.strips.new(track_name,start,action)
    if slot is not None and hasattr(strip,'action_slot'): strip.action_slot=slot
    enum_set(strip,'extrapolation','NOTHING' if track_name=='Orbit_360' else 'HOLD')
    ob.animation_data.action=None

def animate():
    SC.render.fps=24
    ROOT.rotation_euler=(0,0,0)
    for k in range(9):
        ROOT.rotation_euler.z=2*pi*k/8
        ROOT.keyframe_insert(data_path='rotation_euler',index=2,frame=1+30*k)
    push_action(ROOT,'Orbit_360',1)
    ROOT.rotation_euler=(0,0,0)
    for name,ob in MODULE.items():
        base=Vector(ob['assembled_location_m']);delta=Vector(ob['explode_vector_m'])
        for fr,factor in [(301,0),(325,0),(385,1),(421,1),(481,0),(493,0)]:
            ob.location=base+delta*factor
            ob.keyframe_insert(data_path='location',frame=fr)
        push_action(ob,'Exploded_Assembly',301)
        ob.location=base
    SC.frame_start=1;SC.frame_end=493
    for name,fr in [('ROTATING DISPLAY',1),('EXPLODED ASSEMBLY',301),('FULL EXPLODED',397),('REASSEMBLED',493)]:
        SC.timeline_markers.new(name,frame=fr)
    SC.frame_set(1)

def camera(name,position,target,lens=52,ortho=None):
    data=bpy.data.cameras.new(name)
    ob=link(bpy.data.objects.new(name,data),'90 | Exhibition',None,False)
    ob.location=position
    ob.rotation_euler=(Vector(target)-ob.location).to_track_quat('-Z','Y').to_euler()
    data.lens=lens;data.clip_end=2000
    if ortho:
        enum_set(data,'type','ORTHO');data.ortho_scale=ortho
    return ob

def area(name,pos,target,energy,size,color):
    data=bpy.data.lights.new(name,'AREA')
    data.energy=energy;data.shape=data.shape;data.size=size;data.color=color
    ob=link(bpy.data.objects.new(name,data),'90 | Exhibition',None,False)
    ob.location=pos;ob.rotation_euler=(Vector(target)-ob.location).to_track_quat('-Z','Y').to_euler()
    return ob

def sphere(name,pos,r,mat,col,n=128,m=64):
    v=[];uv=[]
    for j in range(m+1):
        lat=pi*j/m
        for i in range(n+1):
            lon=2*pi*i/n
            v.append((r*sin(lat)*cos(lon),r*sin(lat)*sin(lon),r*cos(lat)))
            uv.append((i/n,1-j/m))
    f=[(j*(n+1)+i,(j+1)*(n+1)+i,(j+1)*(n+1)+i+1,j*(n+1)+i+1)
       for j in range(m) for i in range(n)]
    ob=mesh(name,v,f,mat,col,None,True,uv);ob.location=pos
    MODEL.remove(ob)
    return ob

def exhibition():
    hero=camera('Camera_Hero',(8.4,-20.2,10.0),(0,-.74,1.25),52)
    camera('Camera_Exploded',(11,-24,12),(0,-.9,1.1),ortho=19.5)
    camera('Camera_Radar_Detail',(4.4,-6.8,3.85),(1.35,-2.34,.55),70)
    camera('Camera_Bus_Detail',(4.4,-6.1,4.5),(.0,-.1,1.65),70)
    camera('Camera_Front',(0,-28,1.55),(0,-.3,1.55),ortho=14.1)
    camera('Camera_Top',(0,-.5,28),(0,-.5,0),ortho=14.1)
    camera('Camera_Side',(25,-1.1,1.7),(0,-1.1,1.7),ortho=6.0)
    SC.camera=hero
    area('Sunlit key',(0,-7,11),(0,-.2,1.4),6800,6.5,(1,.88,.70))
    area('Cool space fill',(-9,-7,5),(0,-.5,1),3200,7,(.62,.78,1))
    area('Zenith rim',(3,7,10),(0,0,1.5),9200,6,(.78,.86,1))
    area('Earth bounce',(1,-3,-5),(0,-1,1),1900,8,(.31,.52,1))
    world=bpy.data.worlds.new('Deep orbital night');world.use_nodes=True
    bg=next(n for n in world.node_tree.nodes if n.type=='BACKGROUND')
    bg.inputs['Color'].default_value=(.010,.017,.030,1)
    bg.inputs['Strength'].default_value=.30
    SC.world=world
    # Scaled exhibition scenery. The satellite retains true metre dimensions.
    q=hero.rotation_euler.to_quaternion()
    forward=q@Vector((0,0,-1));up=q@Vector((0,1,0));right=q@Vector((1,0,0))
    ec=Vector((0,-.74,1.25))+forward*68-up*49
    ep=os.path.join(OUT,'textures','NASA_BlueMarble.jpg')
    if os.path.isfile(ep):
        im=bpy.data.images.load(ep);im.pack()
        mat=material('Earth_Surface',(.08,.20,.42),0,.68,texture=im)
    else:
        mat=material('Earth_Surface',(.035,.12,.28),0,.68,noise=(6,.2))
    bs=next(n for n in mat.node_tree.nodes if n.type=='BSDF_PRINCIPLED')
    bs.inputs['Emission Color'].default_value=(.015,.065,.13,1)
    bs.inputs['Emission Strength'].default_value=.12
    earth=sphere('Earth | Blue Marble',ec,42,'Earth_Surface','91 | Earth horizon',192,96)
    earth.rotation_euler=(radians(14),radians(-18),radians(-32))
    at=bpy.data.materials.new('Atmospheric limb');at.use_nodes=True
    nd=at.node_tree.nodes;nd.clear();lk=at.node_tree.links
    out=nd.new('ShaderNodeOutputMaterial')
    tr=nd.new('ShaderNodeBsdfTransparent')
    em=nd.new('ShaderNodeEmission');em.inputs['Color'].default_value=(.035,.30,.95,1)
    em.inputs['Strength'].default_value=.90
    fr=nd.new('ShaderNodeFresnel');fr.inputs['IOR'].default_value=1.06
    pw=nd.new('ShaderNodeMath');enum_set(pw,'operation','POWER');pw.inputs[1].default_value=.55
    mx=nd.new('ShaderNodeMixShader')
    lk.new(fr.outputs[0],pw.inputs[0]);lk.new(pw.outputs[0],mx.inputs[0])
    lk.new(tr.outputs[0],mx.inputs[1]);lk.new(em.outputs[0],mx.inputs[2]);lk.new(mx.outputs[0],out.inputs['Surface'])
    MAT['Atmosphere']=at
    sphere('Earth | Atmospheric rim',ec,42.26,'Atmosphere','91 | Earth horizon',160,80)
    star=material('Starlight',(.75,.84,1),0,.9)
    bs=next(n for n in star.node_tree.nodes if n.type=='BSDF_PRINCIPLED')
    bs.inputs['Emission Color'].default_value=(.70,.82,1,1);bs.inputs['Emission Strength'].default_value=2.0
    v=[];f=[];rng=random.Random(812)
    for i in range(560):
        x=rng.uniform(-100,100);y=rng.uniform(-72,72)
        point=Vector(hero.location)+forward*260+right*x+up*y
        rr=rng.uniform(.026,.10)*(2 if i%47==0 else 1)
        idx=len(v)
        v.extend([tuple(point+right*rr),tuple(point+up*rr),tuple(point-right*rr),tuple(point-up*rr)])
        f.append((idx,idx+1,idx+2,idx+3))
    stars=mesh('Orbital star field',v,f,'Starlight','92 | Star field',None)
    MODEL.remove(stars)
    try: SC.render.engine='CYCLES'
    except TypeError: pass
    if hasattr(SC,'cycles'):
        SC.cycles.samples=80
        SC.cycles.use_denoising=True
        SC.cycles.adaptive_threshold=.028
        enum_set(SC.cycles,'device','GPU')
        try:
            pref=bpy.context.preferences.addons['cycles'].preferences
            enum_set(pref,'compute_device_type','OPTIX')
            pref.get_devices()
            for d in pref.devices: d.use=d.type=='OPTIX'
        except Exception as ex: print('GPU setup:',ex,flush=True)
    SC.render.resolution_x=2048;SC.render.resolution_y=1440
    SC.render.resolution_percentage=100
    enum_set(SC.render.image_settings,'file_format','PNG')
    enum_set(SC.render.image_settings,'color_mode','RGBA')
    SC.render.film_transparent=False
    enum_set(SC.view_settings,'view_transform','AgX')
    SC.view_settings.exposure=.2
    SC.render.filepath=os.path.join(OUT,'renders','SAR_Hero.png')

def reference():
    # Packed reference image in its own hidden collection; never exported.
    im=bpy.data.images.load(os.path.join(OUT,'Reference_Blueprint.png'));im.pack()
    ob=bpy.data.objects.new('Reference | provided SAR blueprint',None)
    link(ob,'99 | Reference',None,False)
    enum_set(ob,'empty_display_type','IMAGE');ob.data=im
    ob.empty_display_size=14;ob.location=(0,4,1.6);ob.rotation_euler=(pi/2,0,0)
    COL['99 | Reference'].hide_render=True
    COL['99 | Reference'].hide_viewport=True

def save_report():
    SC.frame_set(1);bpy.context.view_layer.update()
    dg=bpy.context.evaluated_depsgraph_get();points=[];tris=0
    for ob in MODEL:
        if ob.type not in ['MESH','CURVE','FONT']: continue
        ev=ob.evaluated_get(dg)
        me=ev.to_mesh()
        points.extend([ev.matrix_world@v.co for v in me.vertices])
        me.calc_loop_triangles();tris+=len(me.loop_triangles);ev.to_mesh_clear()
    arr=np.array(points);bounds=arr.max(axis=0)-arr.min(axis=0)
    report={'design':'EO-01 SAR research exhibition concept','units':'metres',
      'spacecraft_envelope_m':[round(float(x),3) for x in bounds],
      'bus_structure_m':[3.0,2.0,2.2],'solar_frame_span_m':12.0,
      'tip_sensor_span_m':12.5,'sar_aperture_frame_m':[9.0,1.5],
      'model_objects':len(MODEL),'evaluated_triangles':tris,'rf_modules':54,'pv_cells':480,
      'module_names':list(MODULE),'animation_clips':['Orbit_360','Exploded_Assembly'],
      'timeline':{'Orbit_360':[1,241],'Exploded_Assembly':[301,493],'full_exploded_frame':397},
      'earth_texture_source':'https://science.nasa.gov/earth/earth-observatory/blue-marble-next-generation/base-topography-bathymetry/',
      'notes':['Reference image proportions interpreted using the written dimensions.',
               'Dark RF surface follows the written brief rather than the pale reference illustration.',
               'Exhibition concept, not an RF validated or flight certified design.',
               'Earth is scaled scenery and is omitted from the GLB.']}
    with open(os.path.join(OUT,'Model_Report.json'),'w',encoding='utf-8') as f: json.dump(report,f,indent=2,ensure_ascii=False)
    print('REPORT',json.dumps(report),flush=True)

def main():
    global ROOT
    # This script runs only in a factory-startup background process.
    for ob in list(bpy.data.objects): bpy.data.objects.remove(ob,do_unlink=True)
    SC.name='EO-01 | SAR exhibition assembly'
    enum_set(SC.unit_settings,'system','METRIC');SC.unit_settings.scale_length=1
    for name in ['00 | Controls','01 | Satellite bus','02 | SAR radar array','03 | Deployment mechanism',
         '04 | Solar power system','05 | Attitude control','06 | Propulsion','07 | Power and communication',
         '90 | Exhibition','91 | Earth horizon','92 | Star field','99 | Reference']: collection(name)
    ROOT=empty('SAR_Satellite','00 | Controls')
    ROOT['surface_finish_applied']=True
    ROOT['design']='EO-01 synthetic aperture radar research satellite'
    ROOT['dimensions_m']='Bus 3.0 x 2.0 x 2.2; antenna 9.0 x 1.5; solar span 12.0'
    branches={}
    for name in ['Satellite_Bus','SAR_Antenna','Solar_Array','Attitude_Control','Propulsion_System','Communication_System']:
        branches[name]=empty(name,'00 | Controls',ROOT)
    empty('Bus_Structure','01 | Satellite bus',branches['Satellite_Bus'],explode=(0,.45,2.1))
    empty('Battery_Module','07 | Power and communication',branches['Satellite_Bus'],explode=(2.5,.1,.8))
    pos=(0,-2.65,.61)
    for name,delta in [('SAR_Antenna_Panel',(0,-.5,-2.3)),('Support_Truss',(0,-.5,-3.6))]:
        ob=empty(name,'02 | SAR radar array',branches['SAR_Antenna'],pos,delta)
        ob.rotation_euler=(radians(22),0,0)
    empty('SAR_Payload_Module','02 | SAR radar array',branches['SAR_Antenna'],explode=(0,-.25,-1.0))
    empty('Antenna_Deployment_Mechanism','03 | Deployment mechanism',branches['SAR_Antenna'],explode=(0,-.35,-.65))
    for side,delta in [('Left',(-1.8,0,2.8)),('Right',(1.8,0,2.8))]:
        empty('Solar_Array_'+side,'04 | Solar power system',branches['Solar_Array'],explode=delta)
    empty('Attitude_Control_System','05 | Attitude control',branches['Attitude_Control'],explode=(0,0,3.2))
    empty('Reaction_Wheel_Module','05 | Attitude control',branches['Attitude_Control'],explode=(-2.4,-.1,.15))
    empty('Thruster_Module','06 | Propulsion',branches['Propulsion_System'],explode=(0,.6,-1.5))
    empty('Communication_Antenna','07 | Power and communication',branches['Communication_System'],explode=(0,-.1,3.45))
    make_materials();build_bus();build_radar();build_deployment();build_solar();build_systems()
    animate();exhibition();reference();save_report()
    bpy.ops.file.pack_all()
    bpy.context.preferences.filepaths.save_version=0
    # Open a clean, uncluttered material viewport when loaded interactively.
    for scr in bpy.data.screens:
        for ar in scr.areas:
            if ar.type=='VIEW_3D':
                enum_set(ar.spaces.active.region_3d,'view_perspective','CAMERA')
                enum_set(ar.spaces.active.shading,'type','MATERIAL')
                ar.spaces.active.overlay.show_overlays=False
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT,'SAR_Satellite.blend'),compress=True)
    SC.render.resolution_percentage=65
    SC.cycles.samples=32
    SC.render.filepath=os.path.join(OUT,'renders','SAR_Preview.png')
    bpy.ops.render.render(write_still=True)
    print('BUILD_COMPLETE',flush=True)

if __name__=='__main__': main()
