"""Editable J-20 reference model. Run stages in a live Blender MCP session.

Coordinates: X = length (nose at -X), Y = span, Z = up. Visual proportions
are reconstructed from the two supplied illustrations, not engineering data.
"""
import bpy
import bmesh
import math
import os
import json
from mathutils import Vector, Quaternion
from math import sin, cos, pi, sqrt

OUT = r'E:\blender建模\J20'
os.makedirs(OUT, exist_ok=True)
SCN = None
ROOT = None
C = {}
M = {}
HULL = None
PROFILES = [
    (-10.25,.006,2.225,2.215),(-9.95,.23,2.33,2.08),
    (-9.35,.50,2.46,1.99),(-8.65,.73,2.57,1.91),
    (-7.8,.90,2.64,1.84),(-6.85,1.02,2.69,1.80),
    (-5.85,1.18,2.72,1.75),(-4.85,1.36,2.74,1.71),
    (-3.85,1.53,2.74,1.70),(-2.5,1.65,2.72,1.68),
    (-1.2,1.79,2.70,1.68),(0,1.92,2.68,1.67),
    (1.6,2.05,2.64,1.65),(3.3,2.04,2.59,1.60),
    (4.9,1.99,2.56,1.55),(6.3,1.87,2.48,1.50),
    (7.5,1.77,2.40,1.58),(8.4,1.61,2.31,1.68),
    (9.12,1.52,2.25,1.74)
]

def enum_set(item, prop, value):
    vals = [x.identifier for x in item.bl_rna.properties[prop].enum_items]
    if value in vals:
        setattr(item, prop, value)

def collection(name):
    c = bpy.data.collections.new('J20 | ' + name)
    SCN.collection.children.link(c)
    C[name] = c
    return c

def mesh(name, verts, faces, mat='skin', group='Airframe', smooth=False):
    data = bpy.data.meshes.new('J20 • '+name)
    data.from_pydata(verts, [], faces)
    data.update()
    bm = bmesh.new()
    bm.from_mesh(data)
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    bm.to_mesh(data)
    bm.free()
    ob = bpy.data.objects.new('J20 | '+name, data)
    C[group].objects.link(ob)
    if mat:
        data.materials.append(M[mat])
    for p in data.polygons:
        p.use_smooth = smooth
    if ROOT and group not in ('Studio','References'):
        ob.parent = ROOT
    return ob

def line(name, points, radius=.008, mat='seam', group='Surface details', close=False):
    data = bpy.data.curves.new('J20 • '+name, 'CURVE')
    enum_set(data, 'dimensions', '3D')
    data.bevel_depth = radius
    data.bevel_resolution = 2
    s = data.splines.new('POLY')
    s.points.add(len(points)-1)
    for v,p in zip(s.points,points):
        v.co = (*p,1)
    s.use_cyclic_u = close
    ob = bpy.data.objects.new('J20 | '+name,data)
    C[group].objects.link(ob)
    data.materials.append(M[mat])
    ob.parent = ROOT
    return ob

def bevel(ob, width=.025, segments=2):
    mod = ob.modifiers.new('Manufactured edge radius','BEVEL')
    mod.width = width
    mod.segments = segments
    enum_set(mod, 'limit_method','ANGLE')
    return mod

def material(key, label, color, metal=0, rough=.5, transmission=0):
    m = bpy.data.materials.new('J20 • '+label)
    m.use_nodes = True
    m.diffuse_color = (*color,1)
    bs = next(n for n in m.node_tree.nodes if n.type=='BSDF_PRINCIPLED')
    bs.inputs[0].default_value = (*color,1)
    bs.inputs[1].default_value = metal
    bs.inputs[2].default_value = rough
    bs.inputs[19].default_value = transmission
    M[key] = m
    return m

def init():
    global SCN, ROOT
    SCN = bpy.data.scenes.new('J20 | Reference exterior model')
    bpy.context.window.scene = SCN
    for n in ['Airframe','Wings & control surfaces','Cockpit','Intakes',
              'Engines','Landing gear','Surface details','Studio','References']:
        collection(n)
    ROOT = bpy.data.objects.new('J20 | AIRCRAFT ROOT',None)
    C['Airframe'].objects.link(ROOT)
    enum_set(ROOT,'empty_display_type','PLAIN_AXES')
    ROOT.empty_display_size=.65
    ROOT['description']='歼-20：根据用户两张设计参考图重建的外观模型'
    ROOT['axes']='X longitudinal, nose -X; Y span; Z up'
    ROOT['proportions']='Visual reconstruction: approximately 20.4 × 12.9 × 5.0 model units'
    ROOT['landing_gear']='Extended; parts separated in Landing gear collection'
    material('skin','Cool gray polygon camouflage',(.28,.32,.36),.22,.52)
    material('edge','Edge coating',(.25,.28,.30),.25,.48)
    material('radome','Radar nose dielectric gray',(.21,.245,.275),.08,.6)
    material('seam','Recessed panel shadow',(.065,.083,.10),.10,.65)
    material('seal','Canopy seals',(.025,.033,.039),.05,.42)
    material('glass','Smoked gold blue canopy',(.24,.30,.31),.12,.10,.68)
    bs = next(n for n in M['glass'].node_tree.nodes if n.type=='BSDF_PRINCIPLED')
    bs.inputs[3].default_value=1.46
    bs.inputs[20].default_value=.38
    material('dark','Duct and exhaust interior',(.012,.018,.024),.1,.79)
    material('nozzle','Titanium nozzle petals',(.23,.25,.27),.86,.3)
    material('nozzle_alt','Heat discolored nozzle petals',(.15,.17,.20),.80,.38)
    material('steel','Brushed steel mechanisms',(.30,.34,.36),.82,.26)
    material('chrome','Hydraulic polished steel',(.65,.68,.70),.92,.15)
    material('gear','Landing gear light gray',(.43,.48,.50),.50,.32)
    material('rubber','Tire rubber',(.016,.02,.023),0,.76)
    material('seat','Cockpit charcoal upholstery',(.045,.055,.063),.0,.82)
    material('screen','Cockpit displays',(.02,.11,.10),.20,.19)
    material('sensor','Optical sensor glass',(.035,.085,.095),.60,.11)
    material('nav_red','Port navigation lens',(.38,.012,.018),.2,.19)
    material('nav_green','Starboard navigation lens',(.016,.28,.15),.2,.19)
    material('ground','Studio floor',(.105,.13,.16),.1,.67)
    # A common object coordinate source keeps the camouflage continuous across parts.
    nt=M['skin'].node_tree
    bs=next(n for n in nt.nodes if n.type=='BSDF_PRINCIPLED')
    tc=nt.nodes.new('ShaderNodeTexCoord'); tc.object=ROOT; tc.location=(-760,120)
    vor=nt.nodes.new('ShaderNodeTexVoronoi'); vor.location=(-570,180)
    enum_set(vor,'voronoi_dimensions','3D'); enum_set(vor,'feature','F1')
    vor.inputs[2].default_value=.62; vor.inputs[8].default_value=.94
    bw=nt.nodes.new('ShaderNodeRGBToBW'); bw.location=(-365,180)
    ramp=nt.nodes.new('ShaderNodeValToRGB'); ramp.location=(-180,180)
    enum_set(ramp.color_ramp,'interpolation','CONSTANT')
    ramp.color_ramp.elements.remove(ramp.color_ramp.elements[1])
    cols=[(.205,.24,.275,1),(.25,.288,.324,1),(.295,.333,.369,1),(.335,.37,.405,1)]
    for i,(pos,col) in enumerate(zip([0,.38,.52,.64],cols)):
        e=ramp.color_ramp.elements[0] if i==0 else ramp.color_ramp.elements.new(pos)
        e.position=pos; e.color=col
    nt.links.new(tc.outputs[3],vor.inputs[0])
    nt.links.new(vor.outputs[1],bw.inputs[0])
    nt.links.new(bw.outputs[0],ramp.inputs[0])
    nt.links.new(ramp.outputs[0],bs.inputs[0])
    noise=nt.nodes.new('ShaderNodeTexNoise'); noise.location=(-550,-220)
    noise.inputs[2].default_value=85; noise.inputs[3].default_value=2
    bump=nt.nodes.new('ShaderNodeBump'); bump.location=(-160,-160)
    bump.inputs[0].default_value=.045; bump.inputs[1].default_value=.012
    nt.links.new(tc.outputs[3],noise.inputs[0])
    nt.links.new(noise.outputs[0],bump.inputs[3])
    nt.links.new(bump.outputs[0],bs.inputs[6])
    enum_set(SCN.unit_settings,'system','METRIC')
    SCN.unit_settings.scale_length=1
    SCN.render.engine='CYCLES'
    SCN.cycles.samples=48
    SCN.cycles.use_denoising=True
    SCN.render.resolution_x=1600; SCN.render.resolution_y=1050
    SCN.render.resolution_percentage=100
    SCN.render.image_settings.file_format='PNG'
    SCN.render.film_transparent=False
    # Query view-transform choices in this actual scene rather than guessing.
    enum_set(SCN.view_settings,'view_transform','AgX')
    enum_set(SCN.view_settings,'look','AgX - Medium High Contrast')
    SCN.view_settings.exposure=.3
    print('Initialized J20 scene. Blender binary:',bpy.app.binary_path)

def profile(x):
    if x<=PROFILES[0][0]: return PROFILES[0][1:]
    for a,b in zip(PROFILES[:-1],PROFILES[1:]):
        if x<=b[0]:
            t=(x-a[0])/(b[0]-a[0])
            return tuple(a[i]*(1-t)+b[i]*t for i in (1,2,3))
    return PROFILES[-1][1:]

def hull_surface(x, f, upper=True, lift=.0):
    w,t,b=profile(x); mid=(t+b)/2; r=abs(f)
    if upper:
        z=t-.19*(r/.8)**2 if r<=.8 else (t-.19)*(1-(r-.8)/.2)+(mid+.06)*(r-.8)/.2
    else:
        z=b+.08*(r/.75)**2 if r<=.75 else (b+.08)*(1-(r-.75)/.25)+(mid-.035)*(r-.75)/.25
    return (x,f*w,z+(lift if upper else -lift))

TOP_F=[-1,-.96,-.86,-.70,-.50,-.25,0,.25,.50,.70,.86,.96,1]
BOT_F=[.96,.80,.55,.25,0,-.25,-.55,-.80,-.96]
def hull_ring(x):
    return [hull_surface(x,f) for f in TOP_F]+[hull_surface(x,f,False) for f in BOT_F]

def loft(name, rings, mat='skin', group='Airframe', cap=True, smooth=True):
    n=len(rings[0]); verts=[v for r in rings for v in r]; faces=[]
    for j in range(len(rings)-1):
        for i in range(n): faces.append((j*n+i,j*n+(i+1)%n,(j+1)*n+(i+1)%n,(j+1)*n+i))
    if cap:
        faces.extend([tuple(reversed(range(n))),tuple((len(rings)-1)*n+i for i in range(n))])
    return mesh(name,verts,faces,mat,group,smooth)

def box(name, center, size, mat='gear', group='Landing gear', edge=0):
    cx,cy,cz=center; dx,dy,dz=[s/2 for s in size]
    v=[(cx+x*dx,cy+y*dy,cz+z*dz) for x,y,z in [(-1,-1,-1),(1,-1,-1),(1,1,-1),(-1,1,-1),(-1,-1,1),(1,-1,1),(1,1,1),(-1,1,1)]]
    ob=mesh(name,v,[(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)],mat,group)
    if edge: bevel(ob,edge,3)
    return ob

def cut(ob,cutter,label):
    mod=ob.modifiers.new(label,'BOOLEAN')
    enum_set(mod,'operation','DIFFERENCE'); enum_set(mod,'solver','EXACT')
    mod.object=cutter
    bpy.context.view_layer.objects.active=ob
    with bpy.context.temp_override(object=ob,active_object=ob):
        bpy.ops.object.modifier_apply(modifier=mod.name)
    bpy.data.objects.remove(cutter,do_unlink=True)

def cylinder(name, a,b,rad, mat='steel', group='Landing gear', sides=24, rad2=None, cap=True):
    a,b=Vector(a),Vector(b); direction=(b-a).normalized()
    seed=Vector((0,1,0)) if abs(direction.y)<.9 else Vector((0,0,1))
    u=direction.cross(seed).normalized(); v=direction.cross(u).normalized()
    r2=rad if rad2 is None else rad2
    rings=[[tuple(p+r*(u*cos(2*pi*i/sides)+v*sin(2*pi*i/sides))) for i in range(sides)] for p,r in [(a,rad),(b,r2)]]
    return loft(name,rings,mat,group,cap,True)

def plate(name, p, thickness=.04, mat='skin', group='Wings & control surfaces', normal=(0,0,1), bulge=0):
    normal=Vector(normal).normalized(); n=len(p)
    verts=[tuple(Vector(v)+normal*thickness*.5) for v in p]+[tuple(Vector(v)-normal*thickness*.5) for v in p]
    if bulge:
        c=sum((Vector(v) for v in p),Vector())/n
        verts.extend([tuple(c+normal*bulge),tuple(c-normal*bulge)])
        faces=[]
        for i in range(n):
            j=(i+1)%n
            faces.extend([(i,j,2*n),(n+j,n+i,2*n+1),(i,n+i,n+j,j)])
    else:
        faces=[tuple(range(n)),tuple(reversed(range(n,2*n)))]
        faces += [(i,n+i,n+(i+1)%n,(i+1)%n) for i in range(n)]
    ob=mesh(name,verts,faces,mat,group,False)
    bevel(ob,.012,2)
    return ob

def wing_bounds(y):
    t=(y-1.12)/(6.45-1.12)
    return -2.85+6.05*t, 7.03-2.62*t, 2.60-.20*t, .17-.135*t

def wing_pt(y,c,sgn=1,lift=0):
    le,te,z,h=wing_bounds(y)
    return (le+(te-le)*c,sgn*y,z+h*(sin(pi*c)**.72)+lift)

def build_airframe():
    global HULL
    # Longitudinal interpolation keeps the shape light and fully editable.
    xs=[]
    for a,b in zip(PROFILES[:-1],PROFILES[1:]):
        xs.extend([a[0]+(b[0]-a[0])*t/4 for t in range(4)])
    xs.append(PROFILES[-1][0])
    HULL=loft('Chined blended fuselage', [hull_ring(x) for x in xs])
    HULL.data.materials.append(M['radome'])
    for p in HULL.data.polygons:
        if p.center.x<-8.3: p.material_index=1
    HULL['construction']='Closed symmetric longitudinal loft; discrete chine cross sections'
    # Hollow cockpit under the separate transparent canopy.
    cut(HULL,box('Temporary cockpit cutter',(-6.32,0,2.74),(2.95,1.04,1.35),None,'Cockpit'),'Cockpit opening')
    for side,sgn in [('PORT',-1),('STARBOARD',1)]:
        ys=[1.12,1.55,2.0,2.5,3.1,3.8,4.5,5.2,5.85,6.45]
        cs=[0,.025,.08,.22,.45,.66,.80,.92,1]
        verts=[]
        for upper in [True,False]:
            for y in ys:
                le,te,z,h=wing_bounds(y)
                for c in cs:
                    shape=sin(pi*c)**.72
                    verts.append((le+(te-le)*c,sgn*y,z+(h*shape if upper else -.65*h*shape)))
        ny,nc=len(ys),len(cs); half=ny*nc; faces=[]
        for j in range(ny-1):
            for i in range(nc-1):
                a=j*nc+i; faces.extend([(a,a+1,a+nc+1,a+nc),(half+a+nc,half+a+nc+1,half+a+1,half+a)])
        for j in range(ny-1):
            for i in [0,nc-1]:
                a=j*nc+i; faces.append((a,a+nc,half+a+nc,half+a))
        for j in [0,ny-1]:
            for i in range(nc-1):
                a=j*nc+i; faces.append((a,half+a,half+a+1,a+1))
        w=mesh(side+' main delta wing',verts,faces,'skin','Wings & control surfaces',True)
        w['span_station_max']=6.45
        p=[(-5.42,sgn*1.08,2.77),(-4.03,sgn*3.18,2.67),(-3.35,sgn*3.18,2.66),(-2.80,sgn*1.38,2.70)]
        can=plate(side+' all moving canard',p,.034,bulge=.075)
        can['pivot_axis']='Approximately lateral Y at x=-4.2'
        cylinder(side+' canard pivot housing',(-4.18,sgn*1.04,2.71),(-4.18,sgn*1.50,2.71),.135,'edge','Wings & control surfaces',24)
        # Twin fins lean outward; their upper profile is swept aft.
        p=[(4.88,sgn*1.61,2.52),(7.12,sgn*2.67,5.03),(8.64,sgn*2.79,5.03),(8.56,sgn*1.94,2.48)]
        fin=plate(side+' outward canted vertical tail',p,.028,normal=(0,sgn*.924,-.382),bulge=.10)
        fin['cant_description']='Outward approximately 23 degrees from vertical'
        plate(side+' tail root fairing',[(4.70,sgn*1.25,2.61),(5.23,sgn*2.03,2.57),(8.94,sgn*2.15,2.36),(9.47,sgn*1.79,2.38)],.07,bulge=.10)
        plate(side+' ventral fin',[(5.75,sgn*1.79,1.68),(7.20,sgn*2.36,.95),(8.51,sgn*2.31,1.16),(8.19,sgn*1.77,1.83)],.032,normal=(0,sgn*.87,.49),bulge=.05)
        plate(side+' pointed tail boom',[(7.82,sgn*1.29,2.36),(8.71,sgn*2.14,2.39),(9.75,sgn*2.13,2.23),(10.00,sgn*1.77,2.21),(9.06,sgn*1.34,2.27)],.055,bulge=.075)
    frame_view()
    print('Airframe built:',len(SCN.objects),'objects')

def frame_view():
    target=Vector((0,0,2.0)); eye=Vector((-24,-29,21))
    rot=(target-eye).to_track_quat('-Z','Y')
    for area in bpy.context.screen.areas:
        if area.type=='VIEW_3D':
            sp=area.spaces.active
            enum_set(sp.shading,'type','MATERIAL')
            sp.shading.use_scene_world=False
            sp.shading.use_scene_lights=False
            sp.overlay.show_overlays=False
            enum_set(sp.region_3d,'view_perspective','PERSP')
            sp.region_3d.view_location=target
            sp.region_3d.view_rotation=rot
            sp.region_3d.view_distance=28
            sp.lens=46

if __name__=='__main__':
    init()
    build_airframe()
    for stage in ['j20_details.py','j20_finish.py']:
        with open(os.path.join(OUT,stage),encoding='utf-8') as stream:
            exec(compile(stream.read(),stage,'exec'),globals())
    build_details()
    build_finish()
