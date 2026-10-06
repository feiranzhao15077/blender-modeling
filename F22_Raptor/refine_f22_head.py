"""Reference-driven revision of the existing F-22 forebody in the live Blender scene.

The nose and cockpit are visual reconstructions, not an engineering definition.
Keeps existing systems, assembly parents, rear geometry and animation controls.
"""
import bpy, math, os, sys, importlib.util, json
from mathutils import Vector
from mathutils.bvhtree import BVHTree

OUT = os.path.dirname(os.path.abspath(__file__))

def foundation():
    if 'f22build' not in sys.modules:
        spec = importlib.util.spec_from_file_location('f22build', os.path.join(OUT, 'build_f22.py'))
        module = importlib.util.module_from_spec(spec)
        sys.modules['f22build'] = module
        spec.loader.exec_module(module)
    b = sys.modules['f22build']
    b.SC = bpy.data.scenes['F-22 | Aerospace Laboratory']
    if bpy.context.window: bpy.context.window.scene = b.SC
    b.COL = {k: bpy.data.collections[v] for k, v in {
        'aircraft':'F22 | 00 Modular Airframe', 'details':'F22 | 01 Surface Details',
        'systems':'F22 | 02 Internal Systems', 'studio':'F22 | 03 Laboratory Stage',
        'reference':'F22 | 04 Blueprint Reference'}.items()}
    b.MAT = {m.name.removeprefix('F22 | '):m for m in bpy.data.materials if m.name.startswith('F22 | ')}
    b.ROOT = bpy.data.objects['F22_Raptor']
    b.GROUP = {k:bpy.data.objects['F22_'+k] for k in ['Nose_Radome','Cockpit_Canopy','Main_Fuselage',
        'Left_Wing','Right_Wing','Vertical_Tails','Horizontal_Stabilators','Engine_Left','Engine_Right',
        'Exhaust_Nozzles','Weapon_Bays','Landing_Gear','Sensors_and_Markings']}
    return b

B = foundation()
HEAD = [(-9.45,.003,1.911,1.902,1.906),(-9.08,.185,2.040,1.750,1.900),
    (-8.56,.383,2.205,1.535,1.922),(-7.97,.590,2.340,1.405,1.951),
    (-7.43,.726,2.445,1.300,1.965),(-6.92,.828,2.500,1.246,1.985),
    (-6.55,.897,2.524,1.208,2.015),(-6.06,.982,2.535,1.175,2.043),
    (-5.48,1.065,2.518,1.155,2.071),(-4.88,1.125,2.480,1.150,2.076),
    (-4.35,1.190,2.442,1.150,2.074),(-3.65,1.205,2.360,1.160,2.060)]
GLASS = [(-6.69,.006,.008),(-6.48,.185,.185),(-6.18,.360,.400),
    (-5.84,.460,.550),(-5.40,.505,.660),(-5.04,.516,.700),
    (-4.66,.495,.680),(-4.30,.458,.615),(-3.96,.348,.425),(-3.61,.009,.010)]

def cubic(table, y, col):
    """Monotonic cubic Hermite interpolation prevents overshoot at a pointed nose."""
    if y <= table[0][0]: return table[0][col]
    if y >= table[-1][0]: return table[-1][col]
    h = [b[0]-a[0] for a,b in zip(table,table[1:])]
    d = [(b[col]-a[col])/hh for a,b,hh in zip(table,table[1:],h)]
    slopes = [d[0]]
    for i in range(1,len(table)-1):
        if d[i-1]*d[i] <= 0: slopes.append(0.)
        else:
            w1,w2 = 2*h[i]+h[i-1],h[i]+2*h[i-1]
            slopes.append((w1+w2)/(w1/d[i-1]+w2/d[i]))
    slopes.append(d[-1])
    for i,(a,b) in enumerate(zip(table,table[1:])):
        if a[0] <= y <= b[0]:
            t = (y-a[0])/h[i]
            return (2*t**3-3*t*t+1)*a[col] + (t**3-2*t*t+t)*h[i]*slopes[i] + \
                (-2*t**3+3*t*t)*b[col] + (t**3-t*t)*h[i]*slopes[i+1]

def blend(y):
    t = max(0., min(1., (y+4.10)/.80))
    return t*t*(3-2*t)

def width(y):
    t = blend(y)
    return cubic(HEAD,y,1)*(1-t) + B.interp(B.STATIONS,y,1)*t

def skin(x,y,upper=True):
    q = min(1., abs(x)/max(width(y),.001))
    top,keel,chine = [cubic(HEAD,y,k) for k in [2,3,4]]
    z = top+(chine-top)*q**2.20 if upper else keel+(chine-keel)*q**1.70
    oldtop,oldkeel,oldchine = [B.interp(B.STATIONS,y,k) for k in [2,3,4]]
    old = oldtop+(oldchine-oldtop)*q**3 if upper else oldkeel+(oldchine-oldkeel)*max(0.,(q-.66)/.34)**1.5
    if upper:
        nacelle = max(0.,min(1.,(y+1.8)/2))*max(0.,min(1.,(8.5-y)/1.0))
        old += .39*nacelle*math.exp(-((q-.49)/.225)**2)
    t = blend(y)
    return z*(1-t)+old*t

def cp(y):
    w = max(.004,cubic(GLASS,y,1))
    return w,skin(w,y)+.018,max(.006,cubic(GLASS,y,2))

def remove(names=(), prefixes=()):
    for ob in list(B.SC.objects):
        if ob.name in names or ob.name.startswith(prefixes): bpy.data.objects.remove(ob,do_unlink=True)

def hull(name,ys,parent,mat):
    count=64;verts=[];faces=[]
    for y in ys:
        w=width(y)
        for j in range(count):
            a=2*math.pi*j/count;x=w*math.cos(a)
            verts.append((x,y,skin(x,y,j<=count//2)))
    for i in range(len(ys)-1):
        for j in range(count):
            faces.append((i*count+j,i*count+(j+1)%count,(i+1)*count+(j+1)%count,(i+1)*count+j))
    faces.extend([tuple(range(count-1,-1,-1)),tuple((len(ys)-1)*count+j for j in range(count))])
    ob=B.mesh(name,verts,faces,mat,parent,smooth=True)
    for e in ob.data.edges:
        a,b=e.vertices
        if a%count in [0,count//2] and b%count==a%count:e.use_edge_sharp=True
    ob['head_revision']='reference_02'
    return ob

def footprint(name,inset,z0,z1,material,parent,coll='systems'):
    count=100;outline=[]
    for side,steps in [(1,range(count)),(-1,range(count-1,-1,-1))]:
        for i in steps:
            y=GLASS[0][0]+(GLASS[-1][0]-GLASS[0][0])*i/(count-1)
            outline.append((side*max(.001,cp(y)[0]-inset),y))
    n=len(outline)
    verts=[(x,y,z) for z in [z0,z1] for x,y in outline]
    faces=[tuple(range(n-1,-1,-1)),tuple(range(n,2*n))]
    faces += [(i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n)]
    return B.mesh(name,verts,faces,material,parent,coll)

def surface_point(side,q,y,upper=True,lift=.0005):
    x=side*q*width(y)
    return Vector((x,y,skin(x,y,upper)+ (lift if upper else -lift)))

def outline_curve(name,side,outline,parent,upper=True,radius=.0015,material='panel seam'):
    pts=[]
    for a,b in zip(outline,outline[1:]+outline[:1]):
        for i in range(15):
            t=i/15;q=a[0]*(1-t)+b[0]*t;y=a[1]*(1-t)+b[1]*t
            pts.append(tuple(surface_point(side,q,y,upper,.0003)))
    return B.line(name,pts,radius,material,parent,closed=True,resolution=1)

def fastener(name,side,q,y,parent):
    c=surface_point(side,q,y,lift=.0009);x=c.x;d=.002
    dzdx=(skin(x+d,y)-skin(x-d,y))/(2*d);dzdy=(skin(x,y+d)-skin(x,y-d))/(2*d)
    normal=Vector((-dzdx,-dzdy,1)).normalized()
    u=normal.cross(Vector((0,1,0))).normalized();v=normal.cross(u)
    vertices=[tuple(c+.007*(u*math.cos(2*math.pi*j/16)+v*math.sin(2*math.pi*j/16))) for j in range(16)]
    return B.surface(name,vertices,'stencil gray',parent)

def camera(name,position,target,lens=55,ortho=None):
    ob=bpy.data.objects.get('F22_Camera_'+name)
    if not ob:
        ob=B.link(bpy.data.objects.new('F22_Camera_'+name,bpy.data.cameras.new('F22 Camera | '+name)),'studio')
    ob.location=position;ob.rotation_euler=(Vector(target)-ob.location).to_track_quat('-Z','Y').to_euler()
    ob.data.lens=lens;ob.data.clip_start=.03;ob.data.clip_end=240
    if ortho:B.enum(ob.data,'type','ORTHO');ob.data.ortho_scale=ortho
    return ob

def refine(save=True,backup=True):
    B.SC.frame_set(1);bpy.context.view_layer.update()
    if backup:
        folder=os.path.join(OUT,'revisions');os.makedirs(folder,exist_ok=True)
        path=os.path.join(folder,'F22_Raptor_before_head_v2.blend')
        if not os.path.exists(path):bpy.ops.wm.save_as_mainfile(filepath=path,copy=True,compress=True,check_existing=False)
    remove(names=['F22 | Faceted radar-transparent nose','F22 | Blended twin-engine fuselage',
        'F22 | One-piece gold optical canopy','F22 | Cockpit recessed tub'],
        prefixes=('F22 | Radome sawtooth','F22 | Nose chine ','F22 | Forward access panel ',
        'F22 | Canopy perimeter structural rail ','F22 | Canopy black optical gasket ',
        'F22 | Canopy-to-fuselage sill ','F22 | Flush nose sensor window ','F22 | Head v2 '))
    nose_parent=B.GROUP['Nose_Radome'];body_parent=B.GROUP['Main_Fuselage'];canopy_parent=B.GROUP['Cockpit_Canopy']
    noseys=sorted(set([-9.45+2.55*i/64 for i in range(65)]+[s[0] for s in HEAD if -9.45<s[0]<-6.9]))
    bodyys=sorted(set([-6.9+3.6*i/76 for i in range(77)]+[-3.3+11.55*i/100 for i in range(1,101)]+
        [s[0] for s in B.STATIONS if -6.9<s[0]<8.25]))
    nose=hull('F22 | Faceted radar-transparent nose',noseys,nose_parent,'radome')
    body=hull('F22 | Blended twin-engine fuselage',bodyys,body_parent,'RAM gray')
    cut=footprint('Head cockpit footprint cutter',.012,2.15,3.75,'intake interior',canopy_parent)
    B.boolean_cut(body,cut)
    cuts=[((0,-5.85,1.19),(.52,1.5,.8)),((0,-.2,1.08),(1.86,5,1.66))]
    for side in [-1,1]:
        cuts += [((side*1.51,2.8,1.16),(.7,1.8,.88)),((side*1.48,-2.52,1.70),(1.10,2.70,.87)),
            ((side*2.06,-.63,1.70),(.62,2.62,.58))]
    for i,(center,dimensions) in enumerate(cuts):
        B.boolean_cut(body,B.box('Head system cavity cutter '+str(i),center,dimensions,'intake interior',bevel=0))
    # Gold glass is one continuous shell. Its foot follows the skin instead of a floating plate.
    rows=121;cols=49;verts=[];faces=[]
    for i in range(rows):
        y=GLASS[0][0]+(GLASS[-1][0]-GLASS[0][0])*i/(rows-1);w,base,h=cp(y)
        for j in range(cols):
            a=math.pi*j/(cols-1);verts.append((w*math.cos(a),y,base+h*math.sin(a)))
    for i in range(rows-1):
        for j in range(cols-1):faces.append((i*cols+j,i*cols+j+1,(i+1)*cols+j+1,(i+1)*cols+j))
    glass=B.mesh('F22 | One-piece gold optical canopy',verts,faces,'canopy gold',canopy_parent,smooth=True)
    mod=B.new_mod(glass,'Optical shell thickness','SOLIDIFY');mod.thickness=.008
    # A recessed, tapered tub and narrow collar share the glass footprint.
    floor=footprint('F22 | Cockpit recessed tub',.030,2.175,2.215,'cockpit charcoal',canopy_parent)
    for side in [-1,1]:
        strip=[];wall=[];rail=[];gasket=[];outer_seam=[]
        for i in range(rows):
            t=i/(rows-1);y=GLASS[0][0]+(GLASS[-1][0]-GLASS[0][0])*t;w,base,h=cp(y)
            collar=.055*math.sin(math.pi*t)**.45+.010
            for j in range(7):
                r=j/6;x=side*(w-.008+collar*r)
                z=(base-.004)*(1-r)+skin(x,y)*r+.0004
                strip.append((x,y,z))
            wall.extend([(side*max(.001,w-.029),y,2.215),(side*max(.001,w-.029),y,base-.024)])
            rail.append((side*(w+.010),y,base-.003))
            gasket.append((side*(w-.003),y,base+.001))
            outer_seam.append((side*(w-.008+collar),y,skin(side*(w-.008+collar),y)+.0004))
        faces=[(i*7+j,i*7+j+1,(i+1)*7+j+1,(i+1)*7+j) for i in range(rows-1) for j in range(6)]
        B.mesh('F22 | Head v2 integrated canopy collar '+str(side),strip,faces,'RAM gray',canopy_parent,smooth=True)
        faces=[(2*i,2*i+1,2*i+3,2*i+2) for i in range(rows-1)]
        B.mesh('F22 | Head v2 cockpit sidewall '+str(side),wall,faces,'cockpit charcoal',canopy_parent,'systems')
        B.line('F22 | Head v2 titanium canopy edging '+str(side),rail,.011,'RAM gray',canopy_parent)
        B.line('F22 | Head v2 recessed glass gasket '+str(side),gasket,.004,'canopy seal',canopy_parent)
        B.line('F22 | Head v2 flush frame joint '+str(side),outer_seam,.0016,'panel seam',canopy_parent)
    # A fine wrapped radome seam, and true sharp mesh chines with a narrow surface seal.
    pts=[]
    for i in range(128):
        a=2*math.pi*i/128;x=width(-6.9)*math.cos(a);upper=math.sin(a)>=0
        pts.append((x,-6.9,skin(x,-6.9,upper)+(.0006 if upper else -.0006)))
    B.line('F22 | Head v2 curved radome service joint',pts,.0022,'panel seam',nose_parent,closed=True)
    for side in [-1,1]:
        verts=[];count=90
        for i in range(count):
            t=i/(count-1);y=-9.12+5.29*t;w=width(y);tape=.009+.012*math.sin(math.pi*t)
            for x in [side*(w-tape),side*w]:verts.append((x,y,skin(x,y)+.0006))
        B.mesh('F22 | Head v2 geometric chine seal '+str(side),verts,
            [(2*i,2*i+1,2*i+3,2*i+2) for i in range(count-1)],'RAM gray',body_parent,smooth=True)
        panels=[[(.29,-7.49),(.60,-7.35),(.69,-6.98),(.57,-6.88),(.28,-7.08)],
            [(.62,-6.55),(.84,-6.43),(.89,-5.88),(.70,-5.66),(.60,-5.88)],
            [(.63,-5.54),(.88,-5.32),(.90,-4.64),(.75,-4.47),(.59,-4.69)],
            [(.55,-4.37),(.78,-4.24),(.82,-3.96),(.68,-3.80),(.52,-4.01)]]
        for j,outline in enumerate(panels):
            par=nose_parent if j==0 else body_parent
            outline_curve('F22 | Head v2 flush access panel '+str((side,j)),side,outline,par)
            if j in [1,2]:
                for k,(q,y) in enumerate(outline[1:4]):fastener('F22 | Head v2 quarter-turn fastener '+str((side,j,k)),side,q,y,par)
        lower=[(.24,-7.48),(.61,-7.23),(.59,-6.57),(.34,-6.42),(.20,-6.78)]
        outline_curve('F22 | Head v2 lower service panel '+str(side),side,lower,body_parent,upper=False)
        outline=[(.790,-6.52),(.842,-6.44),(.842,-6.26),(.758,-6.33)]
        projection=lambda q,y:tuple(surface_point(side,q,y,lift=.0008))
        B.projected_patch('F22 | Head v2 flush sensor aperture '+str(side),outline,projection,'cockpit charcoal',B.GROUP['Sensors_and_Markings'],steps=6)
        outline_curve('F22 | Head v2 sensor perimeter '+str(side),side,outline,B.GROUP['Sensors_and_Markings'],radius=.0012)
        for y in [-6.43,-6.08,-5.65,-5.16,-4.68,-4.29,-4.0]:
            w=cp(y)[0];q=(w+.034)/width(y)
            fastener('F22 | Head v2 frame flush fastener '+str((side,y)),side,q,y,canopy_parent)
    # Lower the exposed guides so the narrower aft canopy has clean interior clearance.
    for side in [-1,1]:
        ob=bpy.data.objects.get('F22 | Ejection seat guide rail '+str(side))
        if ob:bpy.data.objects.remove(ob,do_unlink=True)
        B.cylinder('F22 | Ejection seat guide rail '+str(side),(side*.29,-4.37,2.36),(side*.29,-4.37,2.834),.024,'aluminum',canopy_parent,'systems')
    # Preserve inlet openings while reducing the old raised light-colored lip wires.
    for ob in B.SC.objects:
        if ob.type=='CURVE' and ob.name.startswith(('F22 | Intake ramp edge ','F22 | Inlet lower lip ')):
            ob.data.bevel_depth=.003
    shader=next(n for n in B.MAT['canopy gold'].node_tree.nodes if n.type=='BSDF_PRINCIPLED')
    shader.inputs[0].default_value=(.30,.205,.071,1);shader.inputs[1].default_value=.015
    shader.inputs[2].default_value=.085;shader.inputs[19].default_value=.96;shader.inputs[20].default_value=.25
    B.MAT['canopy gold'].diffuse_color=(.30,.205,.071,1)
    # Keep the emitting plane in front of the whole nose; an intersecting area light
    # creates a hard lighting boundary across an otherwise continuous surface.
    under=bpy.data.objects.get('F22 | Studio underbelly detail fill')
    if under:
        under.location=(0,-12,.4)
        under.rotation_euler=(Vector((0,-5,1.30))-under.location).to_track_quat('-Z','Y').to_euler()
        under.data.energy=440
    hero=camera('Head_Detail',(6.7,-12.8,5.8),(0,-6.04,2.05),lens=55)
    camera('Head_Side',(17,-6.18,2.45),(0,-6.18,2.25),ortho=7.15)
    camera('Head_Front',(0,-20,3.35),(0,-5.20,2.05),lens=85)
    camera('Head_Top',(0,-6.1,18),(0,-6.1,2.0),ortho=7.05)
    bpy.context.view_layer.update()
    # Resample existing forebody decals against the new skin where applicable.
    tree=BVHTree.FromObject(body,bpy.context.evaluated_depsgraph_get())
    for ob in B.SC.objects:
        if ob.type=='CURVE' and ob.name.startswith('F22 | Dorsal access joint '):
            for sp in ob.data.splines:
                for p in sp.points:
                    if p.co.y < -3.3:
                        hit=tree.ray_cast(Vector((p.co.x,p.co.y,7)),Vector((0,0,-1)))[0]
                        if hit:p.co=(p.co.x,p.co.y,hit.z+.0006,1)
    ref=r'C:\Users\15077\AppData\Local\Temp\codex-clipboard-e9b9bdc4-1454-4baf-b56a-5de472768aec.png'
    if os.path.isfile(ref) and not bpy.data.images.get('F22 | Head detail reference 02'):
        im=bpy.data.images.load(ref,check_existing=True);im.name='F22 | Head detail reference 02';im.pack()
    B.SC['head_revision']='02: fuller pointed radome, structural chines, skin-following canopy and flush panels'
    B.SC['head_reference']='User-supplied F22 head detail image, visual reference'
    B.SC.camera=hero;B.SC.render.resolution_x=1920;B.SC.render.resolution_y=1280;B.viewport(hero)
    if save:bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT,'F22_Raptor.blend'),compress=True,check_existing=False)
    report={'revision':2,'nose_tip':[0,-9.45,1.906],'radome_join_y':-6.9,'canopy_length':3.08,
        'canopy_max_width':1.032,'canopy_max_height':max(cp(-6.69+3.08*i/120)[1]+cp(-6.69+3.08*i/120)[2] for i in range(121)),
        'forebody_mesh_vertices':len(nose.data.vertices)+len(body.data.vertices),'canopy_vertices':len(glass.data.vertices),
        'cameras':['Head_Detail','Head_Side','Head_Front','Head_Top'],'backup':'revisions/F22_Raptor_before_head_v2.blend'}
    with open(os.path.join(OUT,'head_revision.json'),'w',encoding='utf8') as f:json.dump(report,f,ensure_ascii=False,indent=2)
    manifest_path=os.path.join(OUT,'model_manifest.json')
    if os.path.isfile(manifest_path):
        with open(manifest_path,encoding='utf8') as f:manifest=json.load(f)
        manifest.update(sceneObjects=len(B.SC.objects),cameraCount=len([o for o in B.SC.objects if o.type=='CAMERA']),
            headRevision=2,headRevisionFile='head_revision.json')
        with open(manifest_path,'w',encoding='utf8') as f:json.dump(manifest,f,ensure_ascii=False,indent=2)
    print('F22_HEAD_REFINED '+json.dumps(report,ensure_ascii=False))

if __name__=='__main__':refine()
