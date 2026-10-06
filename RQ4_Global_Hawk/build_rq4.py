"""RQ-4 portfolio model. Run inside Blender, including through Blender MCP.
Dimensions follow the supplied brief. Internal equipment is illustrative.
All modelling is local; no downloaded meshes or paid generator services.
"""
import bpy, math, os, json, shutil
from mathutils import Vector, Matrix
from math import sin, cos, pi, sqrt

OUT = os.path.dirname(os.path.abspath(__file__))
os.makedirs(OUT, exist_ok=True)
os.makedirs(os.path.join(OUT, 'references'), exist_ok=True)

def enum_set(ob, prop, value):
    items = [i.identifier for i in ob.bl_rna.properties[prop].enum_items]
    if value not in items:
        raise ValueError('%s: %s not in %s' % (prop, value, items))
    setattr(ob, prop, value)

def param_enum(ob, fn, prop, value):
    items = [i.identifier for i in ob.bl_rna.functions[fn].parameters[prop].enum_items]
    if value not in items:
        raise ValueError('%s: %s not in %s' % (prop, value, items))
    return value

# Keep the user's existing file and unsaved work recoverable.
previous_path = bpy.data.filepath
if bpy.data.is_dirty or not previous_path:
    backup = os.path.join(OUT, 'previous_scene_backup.blend')
    bpy.ops.wm.save_as_mainfile(filepath=backup, copy=True, check_existing=False)
elif os.path.isfile(previous_path):
    backup_dir = os.path.join(OUT, '_previous_project')
    os.makedirs(backup_dir, exist_ok=True)
    shutil.copy2(previous_path, os.path.join(backup_dir, os.path.basename(previous_path)))

SC = bpy.data.scenes.new('RQ-4 | Global Hawk Research Display')
bpy.context.window.scene = SC
enum_set(SC.unit_settings, 'system', 'METRIC')
SC.unit_settings.scale_length = 1.0
SC.render.fps = 30
SC.frame_start = 1
SC.frame_end = 480
SC['Model_Length_m'] = 14.5
SC['Model_Wingspan_m'] = 39.9
SC['Reference_Height_m'] = 4.7
SC['Model_Purpose'] = 'Reference-based university aerospace portfolio display'
SC['Internal_Equipment'] = 'Illustrative visualization; not an engineering reconstruction'

model_collection = bpy.data.collections.new('RQ4 | Aircraft Assemblies')
studio_collection = bpy.data.collections.new('RQ4 | Exhibition Studio')
SC.collection.children.link(model_collection)
SC.collection.children.link(studio_collection)

def empty(name, parent=None, coll=model_collection):
    ob = bpy.data.objects.new(name, None)
    coll.objects.link(ob)
    enum_set(ob, 'empty_display_type', 'PLAIN_AXES')
    ob.empty_display_size = .25
    ob['RQ4_Canonical_Name'] = name
    if parent: ob.parent = parent
    return ob

ROOT = empty('RQ4_Global_Hawk')
groups = {}
for name in ['Main_Fuselage', 'Main_Wings', 'V_Tail', 'Engine_Module',
             'EO_IR_Turret', 'SAR_Payload', 'Communication_Antenna',
             'Landing_Gear', 'Control_Surface', 'Avionics_Core']:
    groups[name] = empty(name, ROOT)
upper = empty('Fuselage_Upper_Shell', groups['Main_Fuselage'])
left_wing = empty('Wing_Port', groups['Main_Wings'])
right_wing = empty('Wing_Starboard', groups['Main_Wings'])
left_tail = empty('Tail_Port', groups['V_Tail'])
right_tail = empty('Tail_Starboard', groups['V_Tail'])
gear_nose = empty('Gear_Nose', groups['Landing_Gear'])
gear_left = empty('Gear_Main_Port', groups['Landing_Gear'])
gear_right = empty('Gear_Main_Starboard', groups['Landing_Gear'])

def material(name, color, metal=0, rough=.45, coat=0, grain=False, emission=0):
    m = bpy.data.materials.new('RQ4 | ' + name)
    m.use_nodes = True
    m['RQ4_Canonical_Name'] = 'RQ4 | ' + name
    m.diffuse_color = (*color, 1)
    bs = next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
    bs.inputs[0].default_value = (*color, 1)
    bs.inputs[1].default_value = metal
    bs.inputs[2].default_value = rough
    bs.inputs[20].default_value = coat
    bs.inputs[21].default_value = .24
    if emission:
        bs.inputs[28].default_value = (*color, 1)
        bs.inputs[29].default_value = emission
    if grain:
        noise = m.node_tree.nodes.new('ShaderNodeTexNoise')
        noise.inputs[2].default_value = 175
        noise.inputs[3].default_value = 2.0
        bump = m.node_tree.nodes.new('ShaderNodeBump')
        bump.inputs[0].default_value = .12
        bump.inputs[1].default_value = .002
        m.node_tree.links.new(noise.outputs[0], bump.inputs[3])
        m.node_tree.links.new(bump.outputs[0], bs.inputs[6])
    return m

M = {}
M['body'] = material('matte aerospace gray', (.40,.425,.44), .16,.43,.16,True)
M['wing'] = material('coated composite wing', (.46,.485,.50), .13,.40,.18,True)
M['radome'] = material('radar transparent fairing', (.34,.365,.38), .02,.50,.10,True)
M['seam'] = material('panel joint graphite', (.075,.09,.105), .22,.53)
M['rubber'] = material('landing tire rubber', (.018,.022,.027), .0,.73,0,True)
M['steel'] = material('machined titanium', (.43,.47,.51), .87,.24)
M['alloy'] = material('satin aluminum', (.58,.62,.65), .72,.34)
M['chrome'] = material('hydraulic piston', (.68,.72,.75), .96,.15)
M['darkmetal'] = material('engine interior', (.055,.071,.082), .76,.35)
M['heat'] = material('heat resistant exhaust', (.22,.235,.25), .88,.36)
M['black'] = material('flat black stencil', (.029,.039,.050), .0,.66)
M['light'] = material('identification gray', (.63,.67,.69), .12,.50)
M['blueglass'] = material('coated EO lens sapphire', (.027,.115,.205), .54,.105,.70)
M['purpleglass'] = material('IR optical coating', (.092,.042,.18), .55,.12,.65)
M['germanium'] = material('infrared optical window', (.046,.060,.083), .64,.16,.42)
M['gold'] = material('antenna and connector alloy', (.45,.31,.115), .72,.31)
M['pcb'] = material('avionics boards', (.024,.096,.092), .15,.53)
M['red'] = material('port navigation lamp', (.72,.025,.02), .2,.18,.35,3)
M['green'] = material('starboard navigation lamp', (.017,.56,.17), .2,.18,.35,3)
M['white'] = material('landing lamp', (.70,.82,.88), .15,.20,.40,2)
M['orange'] = material('maintenance caution', (.68,.30,.06), .05,.54)
M['floor'] = material('museum graphite floor', (.018,.026,.034), .28,.42)
M['platform'] = material('display platform', (.029,.041,.051), .30,.39)
M['guide'] = material('subtle blue gray guide', (.052,.12,.15), .33,.52)

def modifier(ob, name, kind):
    return ob.modifiers.new(name, param_enum(ob.modifiers,'new','type',kind))

def mesh(name, verts, faces, mat, parent=None, smooth=True, coll=model_collection):
    me = bpy.data.meshes.new('RQ4 mesh | ' + name)
    me.from_pydata(verts, [], faces)
    me.update()
    ob = bpy.data.objects.new(name, me)
    coll.objects.link(ob)
    if mat: me.materials.append(mat)
    if parent: ob.parent = parent
    for f in me.polygons: f.use_smooth = smooth
    return ob

def bevel(ob, width=.02, segments=3):
    b = modifier(ob, 'Manufactured edge radius', 'BEVEL')
    b.width = width; b.segments = segments
    enum_set(b, 'limit_method', 'ANGLE')
    w = modifier(ob, 'Face normals', 'WEIGHTED_NORMAL')
    w.keep_sharp = True
    return ob

def smooth_aero(ob):
    """Keep planar end caps out of the smooth aerodynamic surface normals."""
    me=ob.data; me.update()
    acc=[Vector((0,0,0)) for _ in me.vertices]
    for p in list(me.polygons)[:-2]:
        for vi in p.vertices:acc[vi]+=p.normal*p.area
    acc=[v.normalized() if v.length else Vector((0,0,1)) for v in acc]
    normals=[]
    for p in me.polygons:
        cap=p.index>=len(me.polygons)-2
        p.use_smooth=not cap
        for li in p.loop_indices:normals.append(tuple(p.normal if cap else acc[me.loops[li].vertex_index]))
    me.normals_split_custom_set(normals)
    return ob

def box(name, loc, dim, mat, parent, radius=.015, coll=model_collection):
    dx,dy,dz = [d/2 for d in dim]
    vs = [(x,y,z) for x in [-dx,dx] for y in [-dy,dy] for z in [-dz,dz]]
    fs = [(0,4,6,2),(1,3,7,5),(0,1,5,4),(2,6,7,3),(0,2,3,1),(4,5,7,6)]
    ob = mesh(name,vs,fs,mat,parent,False,coll)
    ob.location = loc
    if radius: bevel(ob,min(radius,min(dim)*.24))
    return ob

def sphere(name, loc, scale, mat, parent, seg=48, rings=24):
    vs=[(0,0,1)]
    for j in range(1,rings):
        a=pi*j/rings
        for i in range(seg):
            b=2*pi*i/seg
            vs.append((sin(a)*cos(b),sin(a)*sin(b),cos(a)))
    vs.append((0,0,-1)); end=len(vs)-1
    fs=[]
    for i in range(seg): fs.append((0,1+i,1+(i+1)%seg))
    for j in range(rings-2):
        a=1+j*seg; b=a+seg
        for i in range(seg):
            ni=(i+1)%seg
            fs.append((a+i,b+i,b+ni,a+ni))
    a=1+(rings-2)*seg
    for i in range(seg): fs.append((a+i,end,a+(i+1)%seg))
    ob=mesh(name,vs,fs,mat,parent)
    ob.location=loc; ob.scale=scale
    return ob

def cylinder(name, a, b, radius, mat, parent, r2=None, seg=48, caps=True):
    a=Vector(a); b=Vector(b); axis=b-a
    r2=radius if r2 is None else r2
    vs=[]
    for z,r in [(0,radius),(axis.length,r2)]:
        vs += [(r*cos(2*pi*i/seg),r*sin(2*pi*i/seg),z) for i in range(seg)]
    fs=[(i,(i+1)%seg,seg+(i+1)%seg,seg+i) for i in range(seg)]
    if caps: fs += [tuple(reversed(range(seg))),tuple(range(seg,seg*2))]
    ob=mesh(name,vs,fs,mat,parent)
    ob.location=a; ob.rotation_euler=axis.to_track_quat('Z','Y').to_euler()
    for poly in list(ob.data.polygons)[seg:]: poly.use_smooth=False
    return ob

def torus(name, loc, major, minor, mat, parent, normal=(0,0,1), seg=64, cross=12, coll=model_collection):
    vs=[]; fs=[]
    for i in range(seg):
        a=2*pi*i/seg
        for j in range(cross):
            b=2*pi*j/cross; r=major+minor*cos(b)
            vs.append((r*cos(a),r*sin(a),minor*sin(b)))
    for i in range(seg):
        for j in range(cross):
            fs.append((i*cross+j,((i+1)%seg)*cross+j,((i+1)%seg)*cross+(j+1)%cross,i*cross+(j+1)%cross))
    ob=mesh(name,vs,fs,mat,parent,True,coll)
    ob.location=loc; ob.rotation_euler=Vector(normal).to_track_quat('Z','Y').to_euler()
    return ob

def line(name, points, radius, mat, parent=None, cyclic=False, coll=model_collection):
    cu=bpy.data.curves.new('RQ4 curve | '+name,param_enum(bpy.data.curves,'new','type','CURVE'))
    enum_set(cu,'dimensions','3D'); cu.bevel_depth=radius; cu.bevel_resolution=2
    sp=cu.splines.new(param_enum(cu.splines,'new','type','POLY'))
    sp.points.add(len(points)-1)
    for p,v in zip(sp.points,points): p.co=(*v,1)
    sp.use_cyclic_u=cyclic
    ob=bpy.data.objects.new(name,cu); coll.objects.link(ob)
    if parent: ob.parent=parent
    cu.materials.append(mat)
    return ob

font=None
for fp in [r'C:\Windows\Fonts\bahnschrift.ttf',r'C:\Windows\Fonts\arial.ttf']:
    if os.path.exists(fp):
        font=bpy.data.fonts.load(fp); break

def text(name, body, loc, size, mat, parent, right=(1,0,0), up=(0,1,0), coll=model_collection):
    cu=bpy.data.curves.new('RQ4 text | '+name,param_enum(bpy.data.curves,'new','type','FONT'))
    cu.body=body; cu.size=size; cu.extrude=.0003; cu.resolution_u=6
    if font: cu.font=font
    enum_set(cu,'align_x','CENTER')
    enum_set(cu,'align_y','CENTER')
    ob=bpy.data.objects.new(name,cu); coll.objects.link(ob); ob.location=loc
    x=Vector(right).normalized(); y=Vector(up).normalized(); z=x.cross(y).normalized()
    ob.rotation_euler=Matrix((x,y,z)).transposed().to_euler()
    if parent: ob.parent=parent
    cu.materials.append(mat)
    return ob

# Longitudinal engineering stations, in metres: y, half-width, belly, crown.
stations=[(-7.25,.008,2.14,2.17),(-7.10,.30,1.80,2.76),(-6.75,.67,1.59,3.21),
 (-6.20,.91,1.48,3.49),(-5.50,1.00,1.43,3.60),(-4.80,.985,1.40,3.48),
 (-4.00,.90,1.40,3.18),(-3.00,.84,1.42,2.97),(-2.00,.82,1.43,2.90),
 (0.00,.75,1.40,2.83),(1.50,.72,1.43,2.78),(3.00,.65,1.52,2.72),
 (4.50,.52,1.65,2.63),(5.80,.34,1.87,2.50),(6.80,.16,2.10,2.39),
 (7.25,.005,2.235,2.25)]

def profile(y):
    j=next((i for i in range(len(stations)-1) if stations[i][0]<=y<=stations[i+1][0]),len(stations)-2)
    a=stations[j]; b=stations[j+1]; t=max(0,min(1,(y-a[0])/(b[0]-a[0])))
    vals=[]
    for k in range(1,4):
        p=stations[max(0,j-1)]; n=stations[min(len(stations)-1,j+2)]
        m0=(b[k]-p[k])/(b[0]-p[0]) if b[0]!=p[0] else 0
        m1=(n[k]-a[k])/(n[0]-a[0]) if n[0]!=a[0] else 0
        d=b[0]-a[0]
        vals.append((2*t**3-3*t*t+1)*a[k]+(t**3-2*t*t+t)*d*m0+(-2*t**3+3*t*t)*b[k]+(t**3-t*t)*d*m1)
    vals[0]=max(.004,vals[0])
    return vals

def hullpt(y,a,offset=.0):
    w,bot,top=profile(y); mid=(bot+top)/2; h=(top-bot)/2
    return ((w+offset)*cos(a),y,mid+(h+offset)*sin(a))

for name,start,finish,parent in [('Fuselage | lower aerodynamic shell',pi,2*pi,groups['Main_Fuselage']),
                                 ('Fuselage | removable crown and SATCOM radome',0,pi,upper)]:
    ns=152; nt=48; vs=[]; fs=[]
    for j in range(ns+1):
        y=-7.25+14.5*j/ns
        for i in range(nt+1): vs.append(hullpt(y,start+(finish-start)*i/nt))
    for j in range(ns):
        for i in range(nt):
            a=j*(nt+1)+i; b=a+nt+1
            fs.append((a,b,b+1,a+1))
    ob=mesh(name,vs,fs,M['body'],parent)
    so=modifier(ob,'Composite shell thickness','SOLIDIFY'); so.thickness=.015
    ob['Component']='Upper shell' if parent==upper else 'Lower shell'

# Radome boundary, crown panels and small access features.
for y,label in [(-6.73,'nose cap'),(-3.82,'SATCOM aft boundary'),(3.85,'aft service bay')]:
    line('Panel ring | '+label,[hullpt(y,2*pi*i/128,.002) for i in range(128)],.003,M['seam'],upper if y<0 else groups['Main_Fuselage'],True)
for sign in [-1,1]:
    a=0 if sign==1 else pi
    line('Longitudinal shell joint', [hullpt(-7.05+13.95*j/120,a,.003) for j in range(121)],.003,M['seam'],groups['Main_Fuselage'])
    for ya,yb,z in [(-3.4,-2.4,2.38),(-1.9,-.85,2.38),(1.8,2.70,2.25)]:
        pts=[]
        for yy,zz in [(ya,z-.18),(yb,z-.18),(yb,z+.18),(ya,z+.18),(ya,z-.18)]:
            w,bot,top=profile(yy); mid=(bot+top)/2; h=(top-bot)/2
            xx=sign*w*sqrt(max(.02,1-((zz-mid)/h)**2))
            pts.append((xx+sign*.003,yy,zz))
        line('Service hatch | fuselage',pts,.003,M['seam'],groups['Main_Fuselage'])
        for yy in [ya+.10,yb-.10]:
            w,bot,top=profile(yy); mid=(bot+top)/2; h=(top-bot)/2
            xx=sign*w*sqrt(max(.02,1-((z-mid)/h)**2))
            cylinder('Flush hatch fastener',(xx,yy,z),(xx+sign*.005,yy,z),.012,M['steel'],groups['Main_Fuselage'],seg=12)
    text('Fuselage | USAF designation','U.S. AIR FORCE',(sign*.807,-1.85,2.51),.195,M['black'],groups['Main_Fuselage'],right=(0,sign,0),up=(0,0,1))
    text('Fuselage | airframe stencil','RQ-4  /  86010',(sign*.78,-1.85,2.20),.09,M['black'],groups['Main_Fuselage'],right=(0,sign,0),up=(0,0,1))
    text('Fuselage | payload warning','SENSOR BAY',(sign*.82,-3.0,2.15),.055,M['orange'],groups['Main_Fuselage'],right=(0,sign,0),up=(0,0,1))

# Wings: thin NACA-derived section, almost straight trailing edge and slight dihedral.
wing_st=[(.58,-1.20,3.05,1.97),(1.4,-1.04,2.89,1.99),(2.8,-.72,2.53,2.04),
         (7.8,-.19,1.96,2.16),(13.0,.24,1.47,2.29),(18.8,.72,.88,2.42),(19.95,.88,.69,2.44)]
def wing_values(x):
    j=next((i for i in range(len(wing_st)-1) if wing_st[i][0]<=x<=wing_st[i+1][0]),len(wing_st)-2)
    a=wing_st[j]; b=wing_st[j+1]; t=(x-a[0])/(b[0]-a[0])
    return [a[k]+(b[k]-a[k])*t for k in range(1,4)]
def foil(u,t=.11):
    return 5*t*(.2969*sqrt(max(0,u))-.126*u-.3516*u*u+.2843*u**3-.1036*u**4)
def wingpt(sign,x,u,top=True,offset=0):
    le,ch,z=wing_values(x); thick=.117-.027*x/19.95
    camber=.014*ch*sin(pi*u)
    return (sign*x,le+ch*u,z+camber+(1 if top else -1)*ch*foil(u,thick)+offset)

def aero_band(name,sign,a,b,u0,u1,parent,mat,nt=44,ns=None):
    ns=ns or max(4,int((b-a)*2.2)); vs=[]; fs=[]
    us=[u0+(u1-u0)*(.5-.5*cos(pi*j/nt)) for j in range(nt+1)]
    perimeter=[(u,True) for u in us]+[(u,False) for u in reversed(us)]
    n=len(perimeter)
    for j in range(ns+1):
        x=a+(b-a)*j/ns
        vs.extend(wingpt(sign,x,u,top) for u,top in perimeter)
    for j in range(ns):
        for i in range(n):
            fs.append((j*n+i,(j+1)*n+i,(j+1)*n+(i+1)%n,j*n+(i+1)%n))
    fs.extend([tuple(reversed(range(n))),tuple(ns*n+i for i in range(n))])
    ob=mesh(name,vs,fs,mat,parent)
    if sign==-1:
        for f in ob.data.polygons: f.flip()
    return smooth_aero(ob)

for sign,parent in [(-1,left_wing),(1,right_wing)]:
    side='port' if sign<0 else 'starboard'
    bands=[(.58,2.7,1),(2.7,7.8,.752),(7.8,10.2,1),(10.2,18.8,.782),(18.8,19.95,1)]
    for n,(a,b,cut) in enumerate(bands):
        aero_band('Wing | %s composite section %02d'%(side,n+1),sign,a,b,0,cut,parent,M['wing'])
        if cut<1:
            ctrl=empty(('Flap_' if a<8 else 'Aileron_')+side,parent)
            ctrl['System']='Control_Surface'
            aero_band(('Flap | ' if a<8 else 'Aileron | ')+side,sign,a+.012,b-.012,cut+.009,1,ctrl,M['body'])
            line('Control hinge | '+side,[wingpt(sign,a+(b-a)*j/30,cut,True,.004) for j in range(31)],.003,M['seam'],parent)
            for x in [a+.3,(a+b)/2,b-.3]:
                p=wingpt(sign,x,cut+.08,False,-.035)
                fair=sphere('Wing | actuator fairing',p,(.075,.27,.073),M['body'],parent,seg=24,rings=12)
    sphere('Wing root | blended aerodynamic fillet',(sign*.74,.18,1.98),(.51,1.78,.285),M['body'],parent)
    for x in [3.0,7.8,13.0,18.8]:
        line('Wing | span station seam',[wingpt(sign,x,.03+.92*j/48,True,.003) for j in range(49)],.0025,M['seam'],parent)
    # Inspection hatch follows the real curved upper surface.
    for x in [3.9,9.2,15.0]:
        pts=[wingpt(sign,xx,uu,True,.005) for xx,uu in [(x-.16,.45),(x+.16,.45),(x+.16,.59),(x-.16,.59),(x-.16,.45)]]
        line('Wing | flush inspection cover',pts,.0025,M['seam'],parent)
    p=wingpt(sign,19.91,.20,True,.035)
    sphere('Navigation light | '+side,p,(.046,.095,.038),M['red' if sign<0 else 'green'],parent,seg=24,rings=12)
    text('Wing | RQ4 upper stencil','USAF',(sign*11.5,.83,2.48),.63,M['black'],parent,right=(sign,0,0),up=(0,sign,0))
    # Tip reinforcement strip, physically thin and restrained.
    line('Wing | tip seam',[wingpt(sign,19.68,u,True,.002) for u in [.06+j*.9/30 for j in range(31)]],.0028,M['seam'],parent)

# Two outward-canted tail surfaces. The trailing portion is a separate ruddervator.
def tail_basis(sign):
    span=Vector((sign*1.90,0,2.29)).normalized()
    normal=Vector((sign*span.z,0,-abs(span.x)))
    return span,normal
def tailpt(sign,t,u,top=True):
    le=4.76+1.13*t; ch=1.97-.98*t
    span,normal=tail_basis(sign)
    p=Vector((sign*(.37+1.90*t),le+ch*u,2.38+2.29*t))
    return tuple(p+normal*((1 if top else -1)*ch*foil(u,.075)))
def tailband(name,sign,a,b,u0,u1,parent,mat):
    ns=14; nt=38; vs=[]; fs=[]
    us=[u0+(u1-u0)*(.5-.5*cos(pi*j/nt)) for j in range(nt+1)]
    per=[(u,True) for u in us]+[(u,False) for u in reversed(us)]; n=len(per)
    for j in range(ns+1):
        t=a+(b-a)*j/ns
        vs.extend(tailpt(sign,t,u,top) for u,top in per)
    for j in range(ns):
        for i in range(n): fs.append((j*n+i,(j+1)*n+i,(j+1)*n+(i+1)%n,j*n+(i+1)%n))
    fs.extend([tuple(reversed(range(n))),tuple(ns*n+i for i in range(n))])
    ob=mesh(name,vs,fs,mat,parent)
    # Winding correction is made from the geometric basis, not visual guesses.
    if sign>0:
        for p in ob.data.polygons:p.flip()
    return smooth_aero(ob)
for sign,parent in [(-1,left_tail),(1,right_tail)]:
    side='port' if sign<0 else 'starboard'
    tailband('V-tail | '+side,sign,0,1,0,.716,parent,M['wing'])
    tailband('Ruddervator | '+side,sign,.015,.99,.727,1,parent,M['body'])
    span,norm=tail_basis(sign)
    line('Tail | control hinge',[tuple(Vector(tailpt(sign,j/36,.715))+norm*.003) for j in range(37)],.003,M['seam'],parent)
    line('Tail | tip band',[tuple(Vector(tailpt(sign,.944,j/32))+norm*.003) for j in range(33)],.009,M['orange'],parent)
    text('Tail | base code','BB',tuple(Vector(tailpt(sign,.65,.41))+norm*.045),.40,M['black'],parent,right=(0,-sign,0),up=tuple(span))
    text('Tail | serial','86010',tuple(Vector(tailpt(sign,.47,.46))+norm*.047),.14,M['black'],parent,right=(0,-sign,0),up=tuple(span))
    text('Tail | research insignia','HALE',tuple(Vector(tailpt(sign,.84,.43))+norm*.030),.105,M['black'],parent,right=(0,-sign,0),up=tuple(span))
    sphere('Tail | root fairing',(sign*.41,5.67,2.44),(.27,.83,.29),M['body'],parent)

# Engine nacelle is an open surface of revolution, with a real intake duct.
EP=groups['Engine_Module']; ez=3.26
engine_profile=[(1.16,.492),(1.20,.532),(1.34,.577),(1.72,.604),(2.60,.595),
                (3.65,.551),(4.60,.46),(5.12,.365),(5.39,.30)]
def revolvey(name,profile,mat,parent,z=ez,seg=96):
    vs=[]; fs=[]
    for y,r in profile:
        vs.extend((r*cos(2*pi*i/seg),y,z+r*sin(2*pi*i/seg)) for i in range(seg))
    for j in range(len(profile)-1):
        for i in range(seg):fs.append((j*seg+i,(j+1)*seg+i,(j+1)*seg+(i+1)%seg,j*seg+(i+1)%seg))
    return mesh(name,vs,fs,mat,parent)
sphere('Engine | fuselage pylon',(0,3.28,2.81),(.34,1.62,.45),M['body'],EP)
revolvey('Engine | outer composite nacelle',engine_profile,M['body'],EP)
revolvey('Engine | rolled titanium intake lip',[(1.34,.578),(1.20,.533),(1.15,.493),(1.18,.452),(1.32,.443)],M['steel'],EP)
revolvey('Engine | deep intake duct',[(1.30,.443),(1.55,.420),(1.85,.382),(2.10,.360)],M['darkmetal'],EP)
cylinder('Engine | fan backplate',(0,2.09,ez),(0,2.12,ez),.359,M['darkmetal'],EP)
cylinder('Engine | spinner',(0,1.65,ez),(0,2.11,ez),.016,M['steel'],EP,r2=.13)
for i in range(30):
    a=2*pi*i/30
    vs=[]
    for r,ang,y in [(.125,a+.16,1.99),(.351,a-.075,2.045),(.351,a+.065,2.075),(.125,a+.25,2.055)]:
        vs.append((r*cos(ang),y,ez+r*sin(ang)))
    mesh('Engine | swept fan blade %02d'%i,vs,[(0,1,2,3)],M['steel'],EP,False)
revolvey('Engine | exhaust nozzle',[(4.97,.387),(5.24,.32),(5.43,.297),(5.44,.254),(5.13,.265),(4.97,.287)],M['heat'],EP)
cylinder('Engine | exhaust inner cone',(0,4.97,ez),(0,5.29,ez),.19,M['darkmetal'],EP,r2=.08)
for y,r in [(2.58,.596),(3.97,.522),(4.72,.439)]:
    torus('Engine | nacelle panel joint',(0,y,ez),r,.003,M['seam'],EP,normal=(0,1,0),seg=96,cross=8)
    for i in range(10):
        a=2*pi*i/10
        p=Vector((r*cos(a),y,ez+r*sin(a))); n=Vector((cos(a),0,sin(a)))
        cylinder('Engine | flush service fastener',p,p+n*.008,.011,M['steel'],EP,seg=12)
for sign in [-1,1]:
    text('Engine | service stencil','F137  /  NO STEP',(sign*.578,2.78,3.29),.076,M['black'],EP,right=(0,sign,0),up=(0,0,1))

# Gimballed EO/IR turret: spherical housing, bearing and three coated windows.
TP=groups['EO_IR_Turret']; tc=Vector((0,-5.91,1.245)); tr=.438
cylinder('EOIR | mounting pedestal',(0,-5.91,1.48),(0,-5.91,1.71),.25,M['body'],TP)
torus('EOIR | azimuth bearing',(0,-5.91,1.50),.279,.038,M['steel'],TP)
sphere('EOIR | gimbal outer housing',tuple(tc),(.438,.438,.438),M['radome'],TP,seg=64,rings=32)
torus('EOIR | equatorial bearing seam',tuple(tc),.437,.004,M['seam'],TP,normal=(1,0,0))
for name,dx,dz,r,mat in [('EO visible',-.19,-.068,.145,M['blueglass']),('IR imager',.182,-.086,.137,M['purpleglass']),('auxiliary camera',.01,.185,.075,M['germanium'])]:
    dy=-sqrt(tr*tr-dx*dx-dz*dz); n=Vector((dx,dy,dz)).normalized()
    p=tc+n*(tr+.009)
    cylinder('EOIR | '+name+' dark aperture',p-n*.015,p+n*.017,r*1.04,M['black'],TP,seg=64)
    torus('EOIR | '+name+' retaining ring',tuple(p+n*.019),r,.013,M['steel'],TP,normal=tuple(n))
    cylinder('EOIR | '+name+' optical window',p+n*.020,p+n*.025,r*.90,mat,TP,seg=64)
    torus('EOIR | '+name+' inner optic',tuple(p+n*.027),r*.64,.004,M['darkmetal'],TP,normal=tuple(n),seg=48,cross=8)
    glint=sphere('EOIR | '+name+' lens surface',tuple(p+n*.027),(r*.83,r*.83,.012),mat,TP,seg=40,rings=16)
    glint.rotation_euler=n.to_track_quat('Z','Y').to_euler()
for sign in [-1,1]:
    cylinder('EOIR | elevation trunnion',(sign*.39,-5.91,1.245),(sign*.48,-5.91,1.245),.091,M['steel'],TP,seg=36)

# Belly SAR module. The radome and antenna remain separately editable.
SP=groups['SAR_Payload']
box('SAR | microwave antenna enclosure',(0,-1.94,1.39),(.90,2.68,.24),M['alloy'],SP,.07)
box('SAR | low gloss antenna cover',(0,-1.94,1.20),(.96,2.88,.16),M['radome'],SP,.055)
box('SAR | cover perimeter gasket',(0,-1.94,1.284),(.90,2.79,.012),M['seam'],SP,.003)
for y in [-3.1,-.8]:
    for x in [-.46,.46]:
        cylinder('SAR | captive cover bolt',(x,y,1.185),(x,y,1.176),.020,M['steel'],SP,seg=12)
# Gold slotted-array face is revealed in the exploded inspection position.
array=empty('SAR_Slotted_Array',SP)
box('SAR | waveguide array backing',(0,-1.94,1.47),(.74,2.34,.050),M['darkmetal'],array,.01)
for col in range(4):
    for row in range(12):
        x=-.274+col*.183; y=-3.015+row*.195
        box('SAR | waveguide radiating tile',(x,y,1.505),(.164,.175,.026),M['gold'],array,.005)
        box('SAR | waveguide slot',(x,y,1.521),(.010,.095,.0025),M['seam'],array,.001)
for y in [-3.10,-.78]:
    cylinder('SAR | support bracket',(0,y,1.45),(0,y,1.81),.050,M['alloy'],SP,seg=24)

# Internal modular avionics are schematic, intentionally sparse.
AP=groups['Avionics_Core']
for y in [-4.45,-3.0,-1.5,0,1.5,3.0]:
    w,bot,top=profile(y); hw=w*.75
    pts=[(-hw,y,1.70),(-hw,y,2.18),(0,y,2.47),(hw,y,2.18),(hw,y,1.70)]
    line('Avionics | transverse alloy frame',pts,.031,M['alloy'],AP)
for sign in [-1,1]:
    cylinder('Avionics | longitudinal frame rail',(sign*.47,-4.4,1.80),(sign*.47,3.0,1.80),.030,M['alloy'],AP,seg=20)
box('Avionics | equipment tray',(0,-1.8,1.825),(.94,5.85,.058),M['alloy'],AP,.012)
for idx,y in enumerate([-3.85,-2.45,-.98,.55]):
    box('Avionics | line replaceable unit %02d'%(idx+1),(0,y,2.08),(.77,.90,.40),M['darkmetal'],AP,.022)
    box('Avionics | removable module lid',(0,y,2.29),(.78,.91,.025),M['alloy'],AP,.007)
    for k in range(5):
        box('Avionics | cooling fin',(-.29+k*.145,y,2.315),(.025,.68,.037),M['steel'],AP,.005)
    for sign in [-1,1]:
        cylinder('Avionics | RF connector',(sign*.386,y-.20,2.07),(sign*.429,y-.20,2.07),.024,M['gold'],AP,seg=20)
    box('Avionics | printed circuit board',(0,y,1.874),(.71,.78,.014),M['pcb'],AP,.003)
for sign in [-1,1]:
    line('Avionics | shielded data harness',[(sign*.44,-4.25,1.97),(sign*.54,-3.40,1.98),(sign*.53,-.55,1.98),(sign*.38,1.15,2.14)],.017,M['black'],AP)

# Communications: low profile dorsal blister and realistic swept blade antennas.
CP=groups['Communication_Antenna']
sphere('SATCOM | flush dorsal dielectric fairing',(0,-4.82,3.405),(.56,1.18,.20),M['radome'],upper)
def blade_antenna(name,y,z,height,parent):
    vs=[(-.022,y-.14,z),(.022,y-.14,z),(-.016,y-.05,z+height),(.016,y-.05,z+height),
        (-.014,y+.18,z+height*.91),(.014,y+.18,z+height*.91),(-.028,y+.22,z),(.028,y+.22,z)]
    return bevel(mesh(name,vs,[(0,1,3,2),(2,3,5,4),(4,5,7,6),(0,6,7,1),(0,2,4,6),(1,7,5,3)],M['radome'],parent,False),.012,2)
blade_antenna('Antenna | dorsal UHF',-.05,2.84,.34,CP)
blade_antenna('Antenna | dorsal datalink',.73,2.81,.24,CP)
blade_antenna('Antenna | belly telemetry',3.60,1.55,-.27,CP)
box('Antenna | conformal fuselage patch',(0,-2.5,2.916),(.36,.65,.018),M['radome'],upper,.006)
sphere('Aircraft | dorsal anti-collision beacon',(0,-.60,2.872),(.053,.089,.050),M['red'],CP,seg=24,rings=12)

# Landing gear. Nose single wheel and two main two-wheel bogies.
def wheel(name,center,radius,width,parent):
    cx,cy,cz=center
    # A revolved tire profile gives flattened tread and rounded shoulders.
    prof=[(-width*.50,radius*.63),(-width*.49,radius*.84),(-width*.34,radius*.98),
          (-width*.18,radius),(width*.18,radius),(width*.34,radius*.98),(width*.49,radius*.84),(width*.50,radius*.63)]
    seg=64; vs=[]; fs=[]
    for xx,r in prof:
        vs.extend((cx+xx,cy+r*cos(2*pi*i/seg),cz+r*sin(2*pi*i/seg)) for i in range(seg))
    for j in range(len(prof)-1):
        for i in range(seg):fs.append((j*seg+i,j*seg+(i+1)%seg,(j+1)*seg+(i+1)%seg,(j+1)*seg+i))
    mesh(name+' | pneumatic tire',vs,fs,M['rubber'],parent)
    for xx in [-width*.15,0,width*.15]:
        torus(name+' | tread channel',(cx+xx,cy,cz),radius-.003,.004,M['seam'],parent,normal=(1,0,0),seg=64,cross=8)
    for sign in [-1,1]:
        x=cx+sign*width*.49
        cylinder(name+' | wheel rim',(x-sign*.032,cy,cz),(x+sign*.005,cy,cz),radius*.64,M['alloy'],parent,seg=64)
        torus(name+' | rim bead',(x+sign*.009,cy,cz),radius*.56,.018,M['steel'],parent,normal=(1,0,0),seg=48)
        cylinder(name+' | axle hub',(x,cy,cz),(x+sign*.045,cy,cz),radius*.23,M['steel'],parent,seg=32)
        for k in range(8):
            a=k*2*pi/8; yy=cy+radius*.40*cos(a); zz=cz+radius*.40*sin(a)
            cylinder(name+' | rim ventilation recess',(x+sign*.006,yy,zz),(x+sign*.008,yy,zz),radius*.080,M['darkmetal'],parent,seg=16)
        for k in range(6):
            a=k*pi/3; yy=cy+radius*.17*cos(a); zz=cz+radius*.17*sin(a)
            cylinder(name+' | hub bolt',(x+sign*.048,yy,zz),(x+sign*.054,yy,zz),.012,M['chrome'],parent,seg=8)

wheel('Nose gear',(0,-4.73,.285),.285,.185,gear_nose)
cylinder('Nose gear | telescopic outer strut',(0,-4.60,1.53),(0,-4.60,.77),.072,M['alloy'],gear_nose)
cylinder('Nose gear | exposed chrome piston',(0,-4.60,.84),(0,-4.60,.39),.043,M['chrome'],gear_nose)
cylinder('Nose gear | steering collar',(0,-4.60,1.16),(0,-4.60,1.27),.090,M['steel'],gear_nose)
for sign in [-1,1]:
    cylinder('Nose gear | wheel fork',(sign*.123,-4.60,.63),(sign*.123,-4.73,.285),.028,M['alloy'],gear_nose)
    cylinder('Nose gear | fork axle',(0,-4.73,.285),(sign*.153,-4.73,.285),.037,M['steel'],gear_nose)
cylinder('Nose gear | drag brace',(0,-4.13,1.38),(0,-4.60,.91),.035,M['alloy'],gear_nose)
line('Nose gear | hydraulic hose',[(.08,-4.56,1.29),(.12,-4.52,.93),(.12,-4.55,.63),(.14,-4.68,.37)],.009,M['rubber'],gear_nose)
sphere('Nose gear | taxi lamp',(0,-4.68,1.01),(.065,.043,.065),M['white'],gear_nose,seg=24,rings=12)
for sign in [-1,1]:
    door=box('Nose gear | open bay door',(sign*.235,-4.67,1.30),(.020,.78,.33),M['body'],gear_nose,.009)
    door.rotation_euler.y=sign*.27

for sign,parent in [(-1,gear_left),(1,gear_right)]:
    x=sign*1.42; y=1.17; r=.39
    wheel('Main gear | inboard',(x-sign*.19,y,r),r,.20,parent)
    wheel('Main gear | outboard',(x+sign*.19,y,r),r,.20,parent)
    cylinder('Main gear | bogie axle',(x-.38,y,r),(x+.38,y,r),.052,M['steel'],parent)
    cylinder('Main gear | outer oleo',(sign*1.22,1.04,1.90),(x,1.12,.93),.091,M['alloy'],parent)
    cylinder('Main gear | chrome piston',(x,1.12,1.04),(x,y,.45),.053,M['chrome'],parent)
    cylinder('Main gear | collar',(x,1.12,.97),(x,1.12,1.065),.116,M['steel'],parent)
    cylinder('Main gear | folding drag link',(sign*.91,.63,1.72),(x,1.12,.89),.043,M['alloy'],parent)
    cylinder('Main gear | torque link upper',(x,1.10,1.03),(x,1.38,.81),.026,M['steel'],parent)
    cylinder('Main gear | torque link lower',(x,1.38,.81),(x,1.17,.62),.026,M['steel'],parent)
    line('Main gear | brake hose',[(sign*1.29,1.045,1.66),(x+sign*.12,1.05,1.0),(x+sign*.13,1.32,.72),(x+sign*.08,1.35,.45)],.011,M['rubber'],parent)
    door=box('Main gear | fairing door',(sign*1.22,1.04,1.23),(.028,.81,.94),M['body'],parent,.018)
    door.rotation_euler.y=sign*.23
    box('Main gear | bay shadow',(sign*1.22,1.0,1.92),(.39,.83,.040),M['darkmetal'],parent,.07)

# Exhibition studio; kept in a distinct collection and excluded from web export.
floor=box('Studio | seamless floor',(0,0,-.16),(200,200,.2),M['floor'],None,.025,studio_collection)
def studio_cylinder(name,r,z,depth,mat):
    ob=cylinder(name,(0,0,z-depth/2),(0,0,z+depth/2),r,mat,None,seg=160)
    model_collection.objects.unlink(ob);studio_collection.objects.link(ob)
    return bevel(ob,.025,3)
studio_cylinder('Studio | circular aircraft display',22.3,-.045,.085,M['platform'])
for r in [21.35,21.48]:
    torus('Studio | circular technical guide',(0,0,.003),r,.011,M['guide'],None,seg=192,cross=8,coll=studio_collection)
for x in [-20,-10,0,10,20]:
    line('Studio | understated span reference',[(x,-8,.006),(x,-7.45,.006)],.012,M['guide'],coll=studio_collection)
line('Studio | datum line',[(-20,-7.8,.006),(20,-7.8,.006)],.008,M['guide'],coll=studio_collection)
text('Studio | aircraft display title','RQ-4',(-11.0,-10.4,.014),1.26,M['light'],None,coll=studio_collection)
text('Studio | aircraft display subtitle','GLOBAL HAWK',(-11.0,-11.65,.014),.42,M['light'],None,coll=studio_collection)
text('Studio | aircraft display dimensions','39.9 m SPAN   /   14.5 m LENGTH',(-11.0,-12.45,.014),.23,M['light'],None,coll=studio_collection)
text('Studio | scientific identification','HIGH ALTITUDE  /  REMOTE SENSING',(-11.0,-13.03,.014),.16,M['guide'],None,coll=studio_collection)

world=bpy.data.worlds.new('RQ4 | dark scientific studio'); SC.world=world; world.use_nodes=True
bg=next(n for n in world.node_tree.nodes if n.type=='BACKGROUND')
bg.inputs[0].default_value=(.055,.076,.11,1); bg.inputs[1].default_value=.30
def area(name,loc,target,power,color,size,shape='DISK',size_y=None):
    lt=bpy.data.lights.new(name,param_enum(bpy.data.lights,'new','type','AREA'))
    lt.energy=power; lt.color=color; lt.size=size
    enum_set(lt,'shape',shape)
    if size_y is not None:lt.size_y=size_y
    ob=bpy.data.objects.new(name,lt); studio_collection.objects.link(ob); ob.location=loc
    ob.rotation_euler=(Vector(target)-Vector(loc)).to_track_quat('-Z','Y').to_euler()
    return ob
area('Studio | large soft key',(-9,-10,15),(0,-1,1.8),8500,(.88,.94,1.0),12)
area('Studio | warm nose fill',(10,-12,8),(0,-4,2),4800,(1.0,.88,.73),10)
area('Studio | long wing strip',(1,7,12),(0,1,1.8),12000,(.65,.80,1.0),30,'RECTANGLE',4)
area('Studio | tail edge',(-5,12,9),(0,4,2.6),7000,(.66,.81,1.0),10)
area('Studio | underbelly fill',(-5,-8,4),(0,-3,1.2),750,(.78,.86,1.0),6)
CAMERAS={}
def camera(name,loc,target,scale,lens=50,ortho=True):
    ca=bpy.data.cameras.new(name); ob=bpy.data.objects.new(name,ca); studio_collection.objects.link(ob)
    ob.location=loc; ob.rotation_euler=(Vector(target)-Vector(loc)).to_track_quat('-Z','Y').to_euler()
    enum_set(ca,'type','ORTHO' if ortho else 'PERSP')
    ca.ortho_scale=scale; ca.lens=lens; ca.clip_end=1000
    ob['RQ4_Canonical_Name']=name;CAMERAS[name]=ob
    return ob
hero=camera('RQ4_Camera_Hero',(-26,-34,20),(0,-.6,1.8),44)
camera('RQ4_Camera_Exploded',(-29,-37,24),(0,0,4.5),51)
camera('RQ4_Camera_EOIR_Closeup',(-3.8,-10.0,2.05),(0,-5.85,1.38),3.25)
camera('RQ4_Camera_Engine_Closeup',(-3.9,-3.45,5.65),(0,2.33,3.29),5.0)
camera('RQ4_Camera_Gear_Closeup',(-4.5,-3.6,1.8),(-1.42,1.17,1.07),3.5)
camera('RQ4_Camera_Top',(0,0,45),(0,0,0),44)
camera('RQ4_Camera_Front',(0,-42,2.37),(0,0,2.37),44)
camera('RQ4_Camera_Side',(-35,0,2.35),(0,0,2.35),17)
SC.camera=hero
try: SC.render.engine='CYCLES'
except TypeError: pass
if hasattr(SC,'cycles'):
    SC.cycles.samples=80; SC.cycles.use_denoising=True
SC.render.resolution_x=1800;SC.render.resolution_y=1200;SC.render.resolution_percentage=100
enum_set(SC.render.image_settings,'file_format','PNG')
enum_set(SC.render.image_settings,'color_mode','RGB')
SC.render.image_settings.color_depth='8' if '8' in [i.identifier for i in SC.render.image_settings.bl_rna.properties['color_depth'].enum_items] else SC.render.image_settings.color_depth
SC.render.filepath=os.path.join(OUT,'RQ4_Hero.png')
transforms=[i.identifier for i in SC.view_settings.bl_rna.properties['view_transform'].enum_items]
if 'AgX' in transforms:SC.view_settings.view_transform='AgX'
SC.view_settings.exposure=.4

# Two native animation sequences on the same organised hierarchy.
def key(ob,path,value,frame):
    setattr(ob,path,value);ob.keyframe_insert(data_path=path,frame=frame)
def set_action_interpolation(action,mode):
    curves=[]
    if hasattr(action,'fcurves'):curves.extend(action.fcurves)
    if hasattr(action,'layers'):
        for layer in action.layers:
            for strip in layer.strips:
                if hasattr(strip,'channelbags'):
                    for bag in strip.channelbags:curves.extend(bag.fcurves)
    for fc in curves:
        for k in fc.keyframe_points:enum_set(k,'interpolation',mode)

key(ROOT,'rotation_euler',(0,0,0),1)
key(ROOT,'rotation_euler',(0,0,2*pi),241)
key(ROOT,'rotation_euler',(0,0,2*pi),480)
key(ROOT,'location',(0,0,0),1);key(ROOT,'location',(0,0,0),241)
key(ROOT,'location',(0,0,3.0),301);key(ROOT,'location',(0,0,3.0),385)
key(ROOT,'location',(0,0,0),455);key(ROOT,'location',(0,0,0),480)
ROOT.animation_data.action.name='RQ4 | 360 turntable and exploded assembly'
set_action_interpolation(ROOT.animation_data.action,'LINEAR')
exploded=[(upper,(0,0,2.18)),(left_wing,(-3.3,0,.4)),(right_wing,(3.3,0,.4)),
          (left_tail,(-.75,.20,1.1)),(right_tail,(.75,.20,1.1)),
          (EP,(0,0,3.40)),(TP,(0,-.65,-1.35)),(SP,(0,0,-1.0)),
          (array,(0,0,.32)),(groups['Landing_Gear'],(0,0,-1.63)),
          (AP,(0,0,.20)),(CP,(0,0,2.18))]
for ob,offset in exploded:
    for frame,loc in [(1,(0,0,0)),(241,(0,0,0)),(301,offset),(385,offset),(455,(0,0,0)),(480,(0,0,0))]:key(ob,'location',loc,frame)
    ob.animation_data.action.name='RQ4 | Explode | '+ob.name
    set_action_interpolation(ob.animation_data.action,'BEZIER')
for frame,name,cam in [(1,'01 / 360 DEGREE ROTATION','RQ4_Camera_Hero'),(241,'02 / OPEN STRUCTURE','RQ4_Camera_Hero'),
                        (280,'03 / EXPLODED INSPECTION','RQ4_Camera_Exploded'),(385,'04 / REASSEMBLE','RQ4_Camera_Exploded'),
                        (455,'05 / COMPLETE AIRFRAME','RQ4_Camera_Hero')]:
    mk=SC.timeline_markers.new(name,frame=frame);mk.camera=CAMERAS[cam]
SC.frame_set(1)

# Reference and build provenance travel with the source file.
ref=r'C:\Users\15077\AppData\Local\Temp\codex-clipboard-f8782fa6-504c-4533-a724-809af9ec3566.png'
brief=r'C:\Users\15077\.codex\attachments\bebb8636-9053-40bc-8357-5c60fa43df97\已粘贴的文本.txt'
if os.path.exists(ref):
    rp=os.path.join(OUT,'references','RQ4_design_reference.png');shutil.copy2(ref,rp)
    im=bpy.data.images.load(rp); im.name='RQ4 | User supplied design reference'; im.pack()
if os.path.exists(brief):
    shutil.copy2(brief,os.path.join(OUT,'references','modeling_brief.txt'))
    tx=bpy.data.texts.new('RQ4 | Modeling brief');tx.write(open(brief,encoding='utf-8-sig').read())
note=bpy.data.texts.new('RQ4 | READ ME')
note.write('RQ-4 GLOBAL HAWK / UNIVERSITY RESEARCH DISPLAY\n\n'
 'Units: 1 Blender unit = 1 metre. Length 14.5 m, wing span 39.9 m.\n'
 'Designed from the supplied image and brief; not manufacturer CAD.\n'
 'Internal avionics and SAR tiles are illustrative display components.\n\n'
 'Frames 1-240: 360 degree turntable.\nFrames 241-301: explosion.\n'
 'Frames 301-385: exploded inspection.\nFrames 385-455: reassembly.\n'
 'Named cameras provide EO/IR, engine, landing gear and orthographic views.\n'
 'Aircraft and studio are separate collections. Modular control surfaces are editable.\n')

# Show a useful material-coloured overview in the live Blender viewport.
for screen in bpy.data.screens:
    for ar in screen.areas:
        if ar.type=='VIEW_3D':
            sp=ar.spaces.active
            enum_set(sp.shading,'type','SOLID');enum_set(sp.shading,'color_type','MATERIAL')
            sp.overlay.show_overlays=False
            sp.region_3d.view_location=Vector((0,0,1.9))
            sp.region_3d.view_distance=43
            sp.region_3d.view_rotation=hero.rotation_euler.to_quaternion()
SC['Aircraft_Object_Count']=len(model_collection.objects)
SC['Previous_Project_Path']=previous_path
result={'scene':SC.name,'objects':len(SC.objects),'aircraft_objects':len(model_collection.objects),'materials':len(M),'span':39.9,'length':14.5,'animation_frames':[1,480]}
with open(os.path.join(OUT,'model_manifest.json'),'w',encoding='utf-8') as f:json.dump(result,f,ensure_ascii=False,indent=2)
blend_path=os.path.join(OUT,'RQ4_Global_Hawk.blend')
# A scene-only library write omits the previously opened quadrotor project.
keep={SC,note}
if 'im' in locals():keep.add(im)
if 'tx' in locals():keep.add(tx)
bpy.data.libraries.write(blend_path,keep,fake_user=True,compress=True)
# Reload the isolated file and restore canonical assembly names on repeat builds.
bpy.ops.wm.open_mainfile(filepath=blend_path)
SC=next(iter(bpy.data.scenes));SC.name='RQ-4 | Global Hawk Research Display'
bpy.context.window.scene=SC
for ob in SC.objects:
    if ob.get('RQ4_Canonical_Name'):ob.name=ob['RQ4_Canonical_Name']
for mat in bpy.data.materials:
    if mat.get('RQ4_Canonical_Name'):mat.name=mat['RQ4_Canonical_Name']
for coll in SC.collection.children:
    if coll.name.startswith('RQ4 | Aircraft Assemblies'):coll.name='RQ4 | Aircraft Assemblies'
    elif coll.name.startswith('RQ4 | Exhibition Studio'):coll.name='RQ4 | Exhibition Studio'
SC.frame_set(1);SC.camera=bpy.data.objects['RQ4_Camera_Hero']
bpy.ops.wm.save_as_mainfile(filepath=blend_path,check_existing=False,compress=True)
print('RQ4_BUILD_COMPLETE '+json.dumps(result,ensure_ascii=False))
