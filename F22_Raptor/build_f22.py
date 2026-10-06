"""Reference-based F-22 portfolio aircraft. Executed in the live Blender MCP.
Coordinate convention: metres; X starboard, Y aft, Z up; gear contact Z=0.
Internal systems are visual approximations rather than engineering CAD.
"""
import bpy, bmesh, math, os, json, random
from mathutils import Vector, Matrix
from mathutils.geometry import tessellate_polygon
from mathutils.bvhtree import BVHTree
from math import pi, sin, cos, sqrt

OUT = os.path.dirname(os.path.abspath(__file__))
os.makedirs(OUT, exist_ok=True)
SC = None
COL = {}
MAT = {}
ROOT = None
GROUP = {}
WING_BVH = {}

def enum(obj, prop, value):
    valid = [i.identifier for i in obj.bl_rna.properties[prop].enum_items]
    if value not in valid:
        raise ValueError(f'{prop}: {value!r} not in {valid}')
    setattr(obj, prop, value)

def new_mod(ob, name, kind):
    valid = [i.identifier for i in bpy.types.Modifier.bl_rna.properties['type'].enum_items]
    return ob.modifiers.new(name, next(v for v in valid if v == kind))

def material(name, color, metallic=0, roughness=.5, coat=0, transmission=0, emission=None, micro=False):
    m = bpy.data.materials.new('F22 | ' + name)
    m.use_nodes = True
    m.diffuse_color = (*color, 1)
    bs = next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
    values = {0:(*color,1), 1:metallic, 2:roughness, 3:1.46, 19:transmission, 20:coat, 21:.11}
    for index, value in values.items(): bs.inputs[index].default_value = value
    if emission:
        bs.inputs[28].default_value = (*color,1)
        bs.inputs[29].default_value = emission
    if micro:
        noise = m.node_tree.nodes.new('ShaderNodeTexNoise')
        enum(noise, 'noise_dimensions', '3D')
        noise.inputs[2].default_value = 210
        noise.inputs[3].default_value = 2
        bump = m.node_tree.nodes.new('ShaderNodeBump')
        bump.inputs[0].default_value = .14
        bump.inputs[1].default_value = .00028
        m.node_tree.links.new(noise.outputs[0], bump.inputs[3])
        m.node_tree.links.new(bump.outputs[0], bs.inputs[6])
    MAT[name] = m
    return m

def link(ob, coll='aircraft', parent=None):
    COL[coll].objects.link(ob)
    if parent is not None:
        ob.parent = parent
        ob.matrix_parent_inverse = parent.matrix_world.inverted()
    return ob

def empty(name, parent=None, coll='aircraft', location=(0,0,0)):
    ob = link(bpy.data.objects.new(name,None),coll,parent)
    ob.location = location
    enum(ob, 'empty_display_type', 'PLAIN_AXES')
    ob.empty_display_size = .25
    if any(location): bpy.context.view_layer.update()
    return ob

def mesh(name, verts, faces, mat=None, parent=None, coll='aircraft', smooth=False, bevel=0):
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts, [], faces)
    me.update()
    bm = bmesh.new(); bm.from_mesh(me)
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces)); bm.to_mesh(me); bm.free()
    ob = link(bpy.data.objects.new(name, me),coll,parent or (ROOT if coll in ['aircraft','details','systems'] else None))
    if mat: me.materials.append(MAT[mat] if isinstance(mat,str) else mat)
    for p in me.polygons: p.use_smooth = smooth
    if bevel:
        mod = new_mod(ob, 'Precision edge radii', 'BEVEL')
        mod.width = bevel; mod.segments = 2
        enum(mod, 'limit_method', 'ANGLE')
        mod.angle_limit = .52
        mod = new_mod(ob, 'Area-weighted surface normals', 'WEIGHTED_NORMAL')
        mod.keep_sharp = True; mod.weight = 45
    return ob

def box(name, center, dimensions, mat, parent=None, coll='aircraft', bevel=.014):
    a,b,c = [d*.5 for d in dimensions]
    v = [(sx*a,sy*b,sz*c) for sz in [-1,1] for sy in [-1,1] for sx in [-1,1]]
    f = [(0,2,3,1),(4,5,7,6),(0,1,5,4),(2,6,7,3),(0,4,6,2),(1,3,7,5)]
    ob=mesh(name,v,f,mat,parent,coll,bevel=bevel);ob.location=center
    return ob

def prism(name, outline, thickness, mat, parent=None, normal=(0,0,1), coll='aircraft', bevel=.005):
    n = Vector(normal).normalized()*thickness*.5
    v = [tuple(Vector(p)-n) for p in outline]+[tuple(Vector(p)+n) for p in outline]
    k = len(outline)
    f = [tuple(range(k-1,-1,-1)),tuple(range(k,2*k))]+[(i,(i+1)%k,(i+1)%k+k,i+k) for i in range(k)]
    return mesh(name,v,f,mat,parent,coll,bevel=bevel)

def surface(name, points, mat, parent=None, coll='details'):
    return mesh(name,points,[tuple(range(len(points)))],mat,parent,coll)

def line(name, points, radius=.005, mat='panel seam', parent=None, closed=False, coll='details', resolution=1):
    ids = [i.identifier for i in bpy.data.curves.bl_rna.functions['new'].parameters['type'].enum_items]
    cu = bpy.data.curves.new(name,next(x for x in ids if x=='CURVE'))
    enum(cu,'dimensions','3D')
    cu.resolution_u = 8; cu.bevel_depth = radius; cu.bevel_resolution = resolution
    ids = [i.identifier for i in cu.splines.bl_rna.functions['new'].parameters['type'].enum_items]
    sp = cu.splines.new(next(x for x in ids if x=='POLY'))
    sp.points.add(len(points)-1)
    for p,co in zip(sp.points,points): p.co=(*co,1)
    sp.use_cyclic_u = closed
    cu.materials.append(MAT[mat])
    return link(bpy.data.objects.new(name,cu),coll,parent or (ROOT if coll in ['aircraft','details','systems'] else None))

def cylinder(name,a,b,r,mat,parent=None,coll='aircraft',segments=24,r2=None):
    a,b=Vector(a),Vector(b);d=(b-a).normalized()
    u=d.cross(Vector((0,0,1)))
    if u.length<.01: u=d.cross(Vector((0,1,0)))
    u.normalize();v=d.cross(u).normalized();r2=r if r2 is None else r2
    vs=[tuple(p+rr*(cos(2*pi*i/segments)*u+sin(2*pi*i/segments)*v)) for p,rr in [(a,r),(b,r2)] for i in range(segments)]
    fs=[tuple(range(segments-1,-1,-1)),tuple(range(segments,segments*2))]
    fs += [(i,(i+1)%segments,(i+1)%segments+segments,i+segments) for i in range(segments)]
    return mesh(name,vs,fs,mat,parent,coll,smooth=True,bevel=.003)

def torus(name,center,major,minor,mat,parent=None,normal=(1,0,0),coll='aircraft',segments=48,sides=12):
    c=Vector(center);d=Vector(normal).normalized();u=d.cross(Vector((0,0,1)))
    if u.length<.01:u=d.cross(Vector((0,1,0)))
    u.normalize();v=d.cross(u)
    vs=[]
    for i in range(segments):
        n=u*cos(2*pi*i/segments)+v*sin(2*pi*i/segments)
        for j in range(sides):vs.append(tuple(c+n*(major+minor*cos(2*pi*j/sides))+d*minor*sin(2*pi*j/sides)))
    fs=[(i*sides+j,((i+1)%segments)*sides+j,((i+1)%segments)*sides+(j+1)%sides,i*sides+(j+1)%sides) for i in range(segments) for j in range(sides)]
    return mesh(name,vs,fs,mat,parent,coll,smooth=True)

def boolean_cut(ob,cutter):
    bpy.context.view_layer.objects.active=ob
    mod=new_mod(ob,'Recessed system aperture','BOOLEAN')
    enum(mod,'operation','DIFFERENCE');enum(mod,'solver','EXACT');mod.object=cutter
    bpy.ops.object.modifier_apply(modifier=mod.name)
    bpy.data.objects.remove(cutter,do_unlink=True)

def interp(table,y,index):
    if y<=table[0][0]:return table[0][index]
    if y>=table[-1][0]:return table[-1][index]
    for a,b in zip(table,table[1:]):
        if a[0]<=y<=b[0]:
            t=(y-a[0])/(b[0]-a[0]);return a[index]*(1-t)+b[index]*t

def catmull(table,y,index):
    if y<=table[0][0]:return table[0][index]
    if y>=table[-1][0]:return table[-1][index]
    for i,(a,b) in enumerate(zip(table,table[1:])):
        if a[0]<=y<=b[0]:
            t=(y-a[0])/(b[0]-a[0]);p0=table[max(0,i-1)][index];p1=a[index];p2=b[index];p3=table[min(len(table)-1,i+2)][index]
            return .5*((2*p1)+(-p0+p2)*t+(2*p0-5*p1+4*p2-p3)*t*t+(-p0+3*p1-3*p2+p3)*t*t*t)

STATIONS=[(-9.45,.012,1.91,1.89,1.9),(-8.9,.28,2.00,1.72,1.86),(-8.1,.54,2.12,1.49,1.87),(-7.35,.73,2.31,1.33,1.94),(-6.65,.88,2.44,1.25,2.02),(-5.65,.94,2.47,1.18,2.07),(-4.6,1.04,2.42,1.14,2.08),(-3.65,1.18,2.36,1.16,2.06),(-3.0,1.61,2.32,1.19,2.01),(-2.15,1.96,2.33,1.2,2.00),(-.8,2.20,2.35,1.22,2.05),(1.2,2.23,2.32,1.26,2.05),(3.7,2.22,2.31,1.36,2.08),(5.7,2.14,2.28,1.49,2.06),(7.45,1.91,2.21,1.64,2.06),(8.25,1.7,2.16,1.75,2.02)]
def width(y): return interp(STATIONS,y,1)
def body_top(x,y):
    w=width(y); q=min(1,abs(x)/max(w,.001));t=interp(STATIONS,y,2);edge=interp(STATIONS,y,4)
    z=t+(edge-t)*q**3
    blend=max(0,min(1,(y+1.8)/2))*max(0,min(1,(8.5-y)/1.0))
    z+= .39*blend*math.exp(-((q-.49)/.225)**2)
    return z
def body_bottom(x,y):
    q=min(1,abs(x)/max(width(y),.001));b=interp(STATIONS,y,3);edge=interp(STATIONS,y,4)
    return b+(edge-b)*max(0,(q-.66)/.34)**1.5

def hull(name,y0,y1,parent,mat,samples=64):
    xs=[0,.2,.4,.52,.66,.8,.91,1]
    vs=[];rings=[]
    for i in range(samples):
        y=y0+(y1-y0)*i/(samples-1);w=width(y)
        ring=[(w*q,y,body_top(w*q,y)) for q in xs]
        ring += [(w*q,y,body_bottom(w*q,y)) for q in [1,.91,.8,.66,.4,0,-.4,-.66,-.8,-.91,-1]]
        ring += [(w*q,y,body_top(w*q,y)) for q in [-1,-.91,-.8,-.66,-.52,-.4,-.2]]
        rings.append(ring);vs.extend(ring)
    n=len(rings[0]);fs=[]
    for i in range(samples-1):
        for j in range(n):fs.append((i*n+j,i*n+(j+1)%n,(i+1)*n+(j+1)%n,(i+1)*n+j))
    fs += [tuple(range(n-1,-1,-1)),tuple((samples-1)*n+j for j in range(n))]
    return mesh(name,vs,fs,mat,parent,smooth=True)

def wing_point(side,f,u,offset=0):
    x=1.43+5.37*f
    leading=-2.15+5.03*f
    trailing=5.33-1.08*f
    y=leading+(trailing-leading)*u
    z=2.12-.14*f
    profile=max(0,4*sqrt(max(0,u))*(1-u))
    z+=.105*(1-.78*f)*profile+offset
    return (side*x,y,z)

def wing_mesh(name,side,f0,f1,u0,u1,mat,parent):
    spans=[f0+(f1-f0)*i/16 for i in range(17)]
    chord=[u0+(u1-u0)*t for t in [0,.02,.04,.07,.10,.16,.24,.36,.5,.65,.78,.88,.94,1]]
    vs=[];k=len(chord);n=len(spans)
    for lower in [False,True]:
        for f in spans:
            for u in chord:
                p=list(wing_point(side,f,u));shape=max(0,4*sqrt(max(0,u))*(1-u))
                if lower:p[2]-=.19*(1-.78*f)*shape+.009
                vs.append(tuple(p))
    fs=[]
    for off in [0,n*k]:
        fs += [(off+i*k+j,off+i*k+j+1,off+(i+1)*k+j+1,off+(i+1)*k+j) for i in range(n-1) for j in range(k-1)]
    perimeter=list(range(k))+[i*k+k-1 for i in range(1,n)]+[(n-1)*k+j for j in range(k-2,-1,-1)]+[i*k for i in range(n-2,0,-1)]
    for a,b in zip(perimeter,perimeter[1:]+perimeter[:1]):fs.append((a,b,b+n*k,a+n*k))
    return mesh(name,vs,fs,mat,parent,smooth=True,bevel=.005)

def wing_patch(name,side,outline,mat,parent,offset=.006):
    if side not in WING_BVH:
        bpy.context.view_layer.update();deps=bpy.context.evaluated_depsgraph_get()
        gn='Left_Wing' if side==-1 else 'Right_Wing'
        names=['F22 | '+gn+' main composite surface','F22 | '+gn+' flaperon','F22 | '+gn+' aileron']
        WING_BVH[side]=[BVHTree.FromObject(bpy.data.objects[n],deps) for n in names]
    def project(f,u):
        x,y,z=wing_point(side,f,u)
        heights=[]
        for tree in WING_BVH[side]:
            hit=tree.ray_cast(Vector((x,y,6)),Vector((0,0,-1)))
            if hit[0] is not None:heights.append(hit[0].z)
        return (x,y,max(heights)+max(.006,offset) if heights else z+offset)
    return projected_patch(name,outline,project,mat,parent,steps=12)

def projected_patch(name,outline,project,mat,parent,steps=9):
    polygon=[Vector((a,b,0)) for a,b in outline]
    triangles=tessellate_polygon([polygon])
    verts=[];faces=[]
    for tri in triangles:
        v0,v1,v2=[polygon[v] if isinstance(v,int) else v for v in tri];indices={}
        for i in range(steps+1):
            for j in range(steps+1-i):
                p=v0+(v1-v0)*(i/steps)+(v2-v0)*(j/steps)
                indices[i,j]=len(verts);verts.append(project(p.x,p.y))
        for i in range(steps):
            for j in range(steps-i):
                faces.append((indices[i,j],indices[i+1,j],indices[i,j+1]))
                if i+j<steps-1:faces.append((indices[i+1,j],indices[i+1,j+1],indices[i,j+1]))
    return mesh(name,verts,faces,mat,parent,'details')

def init():
    global SC, ROOT
    previous=bpy.context.scene
    if bpy.data.is_dirty:
        backup=os.path.join(OUT,'previous_project_backup.blend')
        bpy.ops.wm.save_as_mainfile(filepath=backup,copy=True,compress=True,check_existing=False)
    SC=bpy.data.scenes.new('F-22 | Aerospace Laboratory')
    bpy.context.window.scene=SC
    enum(SC.unit_settings,'system','METRIC');SC.unit_settings.scale_length=1
    SC.render.fps=30;SC.frame_start=1;SC.frame_end=660
    for key,name in [('aircraft','F22 | 00 Modular Airframe'),('details','F22 | 01 Surface Details'),('systems','F22 | 02 Internal Systems'),('studio','F22 | 03 Laboratory Stage'),('reference','F22 | 04 Blueprint Reference')]:
        coll=bpy.data.collections.new(name);SC.collection.children.link(coll);COL[key]=coll
    ROOT=empty('F22_Raptor')
    ROOT['Length_m']=18.9;ROOT['Wingspan_m']=13.6;ROOT['Height_m']=5.1
    ROOT['Purpose']='Aerospace research portfolio / visual exhibition'
    ROOT['Geometry_basis']='User-provided multi-view image; public exterior dimensions'
    ROOT['Internal_systems']='Illustrative layout; not engineering CAD'
    ROOT['Source_dimensions']='https://www.jble.af.mil/About-Us/Fact-Sheets/show/Article/104506/f-22-raptor/'
    for name in ['Nose_Radome','Cockpit_Canopy','Main_Fuselage','Left_Wing','Right_Wing','Vertical_Tails','Horizontal_Stabilators','Engine_Left','Engine_Right','Exhaust_Nozzles','Weapon_Bays','Landing_Gear','Sensors_and_Markings']:
        GROUP[name]=empty('F22_'+name,ROOT)
    material('RAM gray',(.265,.294,.325),.05,.53,micro=True)
    material('RAM light',(.32,.348,.375),.025,.57,micro=True)
    material('RAM dark',(.18,.205,.232),.045,.54,micro=True)
    material('radome',(.245,.270,.287),0,.62,micro=True)
    material('edge seal',(.36,.385,.398),0,.56)
    material('panel seam',(.047,.059,.071),.05,.72)
    material('stencil gray',(.095,.117,.135),0,.66)
    material('canopy gold',(.245,.162,.048),.28,.12,coat=.8,transmission=.55)
    material('canopy seal',(.035,.042,.049),.05,.61)
    material('cockpit charcoal',(.016,.022,.027),.08,.52)
    material('seat fabric',(.046,.066,.06),0,.87)
    material('aluminum',(.47,.52,.55),.82,.3)
    material('hydraulic chrome',(.55,.60,.64),.95,.16)
    material('titanium',(.255,.267,.279),.85,.36)
    material('heat discolored alloy',(.22,.175,.14),.76,.43)
    material('nozzle ceramic',(.050,.062,.074),.55,.49)
    material('intake interior',(.009,.014,.019),.05,.89)
    material('tire rubber',(.013,.016,.019),0,.82)
    material('bay liner',(.50,.52,.49),.16,.6)
    material('cable graphite',(.024,.031,.035),.1,.57)
    material('hazard amber',(.65,.37,.04),.1,.57)
    material('instrument teal',(.012,.22,.16),.1,.3,emission=1.5)
    material('port red',(.48,.012,.008),.05,.28,emission=2.0)
    material('starboard green',(.005,.3,.1),.05,.28,emission=2.0)
    material('white light',(.75,.87,1),.1,.22,emission=4)
    material('lab floor',(.014,.020,.028),.18,.47)
    material('lab platform',(.027,.038,.051),.25,.47)
    material('lab accent',(.025,.16,.22),.25,.4,emission=1.7)
    material('lab lettering',(.34,.54,.63),.05,.58,emission=.25)
    # Pack the supplied reference into the project without putting it in renders.
    path=r'C:\Users\15077\AppData\Local\Temp\codex-clipboard-88b689e8-279e-446c-a2e5-68b2ab663157.png'
    img=bpy.data.images.load(path,check_existing=True);img.pack()
    ref=empty('F22 | Supplied blueprint',None,'reference',(0,18,6))
    enum(ref,'empty_display_type','IMAGE');ref.data=img;ref.empty_display_size=18
    ref.rotation_euler=(pi/2,0,0);ref.hide_render=True;ref.hide_set(True)
    COL['reference'].hide_render=True
    print('F22_INIT: separate scene created; previous project preserved')

def airframe():
    fus=GROUP['Main_Fuselage'];nose=GROUP['Nose_Radome']
    hull('F22 | Faceted radar-transparent nose',-9.45,-6.65,nose,'radome',36)
    body=hull('F22 | Blended twin-engine fuselage',-6.65,8.25,fus,'RAM gray',100)
    boolean_cut(body,box('Cockpit aperture cutter',(0,-5.12,2.70),(1.00,2.85,1.00),'intake interior',bevel=0))
    # A real recess remains above closed, separately animated doors.
    boolean_cut(body,box('Main bay recess cutter',(0,-.2,.9),(1.86,5.0,1.26),'intake interior',bevel=0))
    for side in [-1,1]:
        boolean_cut(body,box('Main gear well cutter',(side*1.51,2.8,1.16),(.7,1.8,.88),'intake interior',bevel=0))
    boolean_cut(body,box('Nose gear well cutter',(0,-5.85,1.19),(.52,1.5,.8),'intake interior',bevel=0))
    # Nose seam follows the faceted cross-section with a stealth sawtooth.
    pts=[]
    for i in range(65):
        a=2*pi*i/64;y=-6.65+.065*cos(8*a);w=width(y);x=w*cos(a)
        z=body_top(x,y) if sin(a)>=0 else body_bottom(x,y)
        pts.append((x,y,z+(.004 if sin(a)>=0 else -.004)))
    line('F22 | Radome sawtooth service joint',pts,.006,'panel seam',nose,True)
    for side in [-1,1]:
        # Chine edges and aligned removable nose panels.
        pts=[(side*width(y)*.94,y,body_top(side*width(y)*.94,y)+.004) for y in [-8.8,-8,-7.2,-6.7,-5.8,-4.9,-4.05,-3.5]]
        line('F22 | Nose chine '+str(side),pts,.006,'edge seal',nose)
        for yy in [-7.60,-6.02,-4.34]:
            outline=[(.58,yy-.20),(.82,yy+.00),(.81,yy+.54),(.59,yy+.73),(.43,yy+.5),(.43,yy+.06)]
            pp=[(side*width(y)*q,y,body_top(side*width(y)*q,y)+.008) for q,y in outline]
            line('F22 | Forward access panel '+str((side,yy)),pp,.004,'panel seam',fus,True)
    for side,groupname in [(-1,'Left_Wing'),(1,'Right_Wing')]:
        parent=GROUP[groupname]
        wing_mesh('F22 | '+groupname+' main composite surface',side,0,1,0,.775,'RAM gray',parent)
        flap=empty('F22 | '+groupname+' inboard flaperon',parent)
        aileron=empty('F22 | '+groupname+' outboard aileron',parent)
        wing_mesh('F22 | '+groupname+' flaperon',side,.02,.52,.785,1,'RAM light',flap)
        wing_mesh('F22 | '+groupname+' aileron',side,.535,.994,.785,1,'RAM gray',aileron)
        wing_patch('F22 | Leading-edge RAM tape '+groupname,side,[(0,.012),(1,.012),(1,.052),(0,.040)],'edge seal',parent)
        wing_patch('F22 | Wing tip RAM tape '+groupname,side,[(.983,.055),(1,.055),(1,.767),(.983,.767)],'edge seal',parent)
        wing_patch('F22 | Trailing-edge tape '+groupname,side,[(.02,.97),(.994,.97),(.994,.995),(.02,.995)],'edge seal',parent)
        patches=[([(0,.13),(.28,.10),(.42,.30),(.38,.48),(.13,.51),(0,.42)],'RAM dark'),
                 ([(.37,.32),(.58,.25),(.73,.43),(.66,.62),(.44,.56)],'RAM light'),
                 ([(.65,.16),(.94,.19),(.98,.42),(.84,.48),(.75,.36)],'RAM dark'),
                 ([(.10,.57),(.30,.58),(.41,.73),(.26,.77),(.12,.73)],'RAM light'),
                 ([(.46,.64),(.73,.66),(.92,.75),(.81,.88),(.66,.87),(.57,.76)],'RAM dark')]
        for j,(outline,mat) in enumerate(patches):wing_patch('F22 | Angular camouflage '+groupname+' '+str(j),side,outline,mat,parent,.004)
        for j,outline in enumerate([[(.14,.21),(.26,.18),(.32,.29),(.26,.39),(.14,.36)],[(.46,.37),(.57,.35),(.62,.46),(.56,.55),(.45,.53)],[(.76,.50),(.86,.47),(.91,.62),(.83,.69),(.76,.62)]]):
            pp=[wing_point(side,f,u,.009) for f,u in outline]
            line('F22 | Wing aligned inspection panel '+str((side,j)),pp,.004,'panel seam',parent,True)
            # Four almost flush fasteners per service panel.
            for k,(f,u) in enumerate(outline[:4]):
                x,y,z=wing_point(side,f,u,.010)
                cylinder('F22 | Wing quarter-turn fastener '+str((side,j,k)),(x,y,z),(x,y,z+.002),.012,'titanium',parent,'details',12)
        line('F22 | Wing spar seam '+groupname,[wing_point(side,f,.60,.007) for f in [.04,.14,.3,.5,.7,.9,.985]],.003,'panel seam',parent)
        line('F22 | Flaperon hinge line '+groupname,[wing_point(side,f,.780,.002) for f in [.015,.2,.4,.6,.8,.995]],.005,'panel seam',parent)
        # Horizontal stabilators retain the signature clipped diamond outline.
        outline=[(side*1.22,5.14,2.09),(side*4.16,7.62,1.94),(side*4.1,8.43,1.93),(side*3.2,9.45,1.96),(side*1.12,8.87,2.11)]
        stab=prism('F22 | All-moving stabilator '+str(side),outline,.095,'RAM gray',GROUP['Horizontal_Stabilators'],bevel=.012)
        line('F22 | Stabilator aligned joint '+str(side),[(side*1.50,6.00,2.147),(side*3.80,7.96,1.996),(side*3.14,9.08,2.015),(side*1.44,8.57,2.16)],.004,'panel seam',GROUP['Horizontal_Stabilators'],True)
        patch=[(side*1.4,6.1,2.142),(side*3.36,7.78,2.037),(side*2.84,8.65,2.086),(side*1.48,8.30,2.152)]
        surface('F22 | Stabilator tonal coating '+str(side),patch,'RAM dark',GROUP['Horizontal_Stabilators'])
        # Canted fins: exact top height 5.1m, outward cant ~20 degrees.
        def finpoint(y,z,out=0):return (side*(1.43+(z-2.43)*.364+out),y,z)
        finoutline=[finpoint(4.36,2.43),finpoint(6.30,5.1),finpoint(7.95,4.96),finpoint(8.5,2.43)]
        prism('F22 | Canted vertical stabilizer '+str(side),finoutline,.075,'RAM dark',GROUP['Vertical_Tails'],normal=(side*.94,0,-.342),bevel=.009)
        pp=[finpoint(4.53,2.62,.048),finpoint(6.38,4.95,.048),finpoint(7.80,4.84,.048),finpoint(8.32,2.60,.048)]
        surface('F22 | Vertical fin coating field '+str(side),pp,'RAM gray',GROUP['Vertical_Tails'])
        rudder=[finpoint(7.58,4.89,.054),finpoint(7.98,4.83,.054),finpoint(8.36,2.63,.054),finpoint(7.82,2.63,.054)]
        line('F22 | Rudder service outline '+str(side),rudder,.007,'panel seam',GROUP['Vertical_Tails'],True)
        line('F22 | Fin leading-edge seal '+str(side),[finpoint(4.40,2.49,.048),finpoint(6.31,5.04,.048),finpoint(7.92,4.91,.048)],.02,'edge seal',GROUP['Vertical_Tails'])
    print('F22_AIRFRAME: radome, recessed fuselage, wings, flaperons, stabilators, canted tails')

CANOPY=[(-6.65,.04,2.38,.035),(-6.38,.29,2.43,.31),(-5.94,.46,2.45,.61),(-5.29,.53,2.43,.79),(-4.76,.53,2.40,.78),(-4.16,.46,2.36,.61),(-3.77,.29,2.34,.30),(-3.55,.035,2.33,.03)]
def cockpit():
    parent=GROUP['Cockpit_Canopy'];vs=[];n=55;k=25
    for i in range(n):
        y=CANOPY[0][0]+(CANOPY[-1][0]-CANOPY[0][0])*i/(n-1)
        w=max(.015,catmull(CANOPY,y,1));base=catmull(CANOPY,y,2);h=max(.01,catmull(CANOPY,y,3))
        for j in range(k):
            a=pi*j/(k-1);vs.append((w*cos(a),y,base+h*sin(a)))
    fs=[(i*k+j,i*k+j+1,(i+1)*k+j+1,(i+1)*k+j) for i in range(n-1) for j in range(k-1)]
    glass=mesh('F22 | One-piece gold optical canopy',vs,fs,'canopy gold',parent,smooth=True)
    sol=new_mod(glass,'Optical shell thickness','SOLIDIFY');sol.thickness=.012
    # Cockpit tub stays below the transparent canopy.
    box('F22 | Cockpit recessed tub',(0,-5.10,2.30),(.84,2.72,.27),'cockpit charcoal',parent,'systems')
    for side in [-1,1]:
        points=[]
        for i in range(55):
            y=-6.65+3.1*i/54;w=max(.015,catmull(CANOPY,y,1));z=catmull(CANOPY,y,2)
            points.append((side*w,y,z+.013))
        line('F22 | Canopy perimeter structural rail '+str(side),points,.031,'RAM light',parent)
        line('F22 | Canopy black optical gasket '+str(side),[(x,y,z+.022) for x,y,z in points],.011,'canopy seal',parent)
    box('F22 | Ejection seat pan',(0,-4.85,2.52),(.55,.60,.11),'seat fabric',parent,'systems',.06)
    back=box('F22 | Ejection seat backrest',(0,-4.49,2.74),(.56,.17,.72),'seat fabric',parent,'systems',.04)
    back.rotation_euler.x=-.17
    box('F22 | Ejection seat headrest',(0,-4.42,3.00),(.32,.23,.19),'cockpit charcoal',parent,'systems',.04)
    for side in [-1,1]:
        cylinder('F22 | Ejection seat guide rail '+str(side),(side*.29,-4.37,2.36),(side*.29,-4.37,3.02),.025,'aluminum',parent,'systems')
        line('F22 | Pilot shoulder harness '+str(side),[(side*.14,-4.57,2.93),(side*.18,-4.60,2.69),(side*.2,-4.84,2.59)],.018,'hazard amber',parent,coll='systems')
        box('F22 | Side avionics console '+str(side),(side*.31,-5.10,2.49),(.17,.90,.13),'cockpit charcoal',parent,'systems')
        for j in range(6):box('F22 | Console switch '+str((side,j)),(side*.32,-5.41+j*.11,2.574),(.03,.026,.015),'aluminum',parent,'systems',.002)
    panel=box('F22 | Main instrument panel',(0,-5.72,2.64),(.73,.13,.40),'cockpit charcoal',parent,'systems',.026)
    for j,x in enumerate([-.23,0,.23]):
        box('F22 | Glass cockpit display bezel '+str(j),(x,-5.637,2.68),(.19,.015,.19),'aluminum',parent,'systems',.01)
        box('F22 | Avionics multifunction display '+str(j),(x,-5.625,2.68),(.161,.008,.16),'instrument teal',parent,'systems',.003)
        for q in range(3):line('F22 | Display symbology '+str((j,q)),[(x-.058,-5.618,2.634+q*.047),(x+.04,-5.618,2.646+q*.047)],.002,'white light',parent,coll='systems')
    prism('F22 | Head-up display combiner',[(-.155,-5.84,2.86),(.155,-5.84,2.86),(.145,-5.92,3.06),(-.145,-5.92,3.06)],.008,'canopy gold',parent,normal=(0,1,.3),coll='systems',bevel=0)
    cylinder('F22 | Flight control stick',(0,-5.1,2.46),(0,-5.16,2.70),.025,'cockpit charcoal',parent,'systems')
    print('F22_COCKPIT: one-piece glass, perimeter seals, seat, harness, displays, HUD')

def viewport(camera=None):
    bpy.context.window.scene=SC
    for screen in bpy.data.screens:
        for area in screen.areas:
            if area.type=='VIEW_3D':
                sp=area.spaces.active
                enum(sp.shading,'type','MATERIAL')
                sp.overlay.show_overlays=False
                sp.region_3d.view_location=(0,0,2)
                sp.region_3d.view_distance=26
                if camera:
                    sp.camera=camera;sp.use_local_camera=False
                    enum(sp.region_3d,'view_perspective','CAMERA')
                    sp.region_3d.view_camera_zoom=0;sp.region_3d.view_camera_offset=(0,0)
                else:
                    enum(sp.region_3d,'view_perspective','PERSP')
                    sp.region_3d.view_rotation=Vector((12,-16,13)).to_track_quat('Z','Y')
                area.tag_redraw()
    bpy.context.view_layer.update()

if __name__=='__main__':
    import sys,importlib.util
    sys.modules['f22build']=sys.modules[__name__]
    def load_script(module,filename):
        spec=importlib.util.spec_from_file_location(module,os.path.join(OUT,filename))
        m=importlib.util.module_from_spec(spec);sys.modules[module]=m;spec.loader.exec_module(m);return m
    init();airframe();cockpit()
    systems=load_script('f22systems','f22_systems.py');systems.run()
    presentation=load_script('f22presentation','f22_presentation.py');presentation.run()
    finish=load_script('f22finish','f22_finish.py');finish.finish()
    head=load_script('f22head','refine_f22_head.py');head.refine(backup=False)
    aft=load_script('f22aft','refine_f22_aft.py');aft.refine(backup=False)
