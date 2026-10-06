"""Third visual revision: wide aft shell, canted tails and genuine open 2D nozzles.

Uses the supplied rear-view illustration for silhouette and relative proportions.
Image dimension annotations are approximate visual cues, not manufacturing data.
"""
import bpy, os, sys, math, json, importlib.util
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree

OUT=os.path.dirname(os.path.abspath(__file__))
def load(module,filename):
    if module in sys.modules:return sys.modules[module]
    spec=importlib.util.spec_from_file_location(module,os.path.join(OUT,filename))
    m=importlib.util.module_from_spec(spec);sys.modules[module]=m;spec.loader.exec_module(m)
    return m
H=load('f22head','refine_f22_head.py')
B=H.foundation()
CX=.99
NOZZLE_WIDTH=1.52
NOZZLE_TOP_ROOT=2.45
NOZZLE_BOTTOM_ROOT=1.70
NOZZLE_TOP_TIP=2.32
NOZZLE_BOTTOM_TIP=1.80
CANT=math.radians(26)
GEAR_X=1.90
AFT=[(-.4,2.21,2.38,1.24,2.06),(1.9,2.44,2.47,1.33,2.16),
     (3.8,2.52,2.49,1.45,2.16),(5.55,2.40,2.48,1.53,2.14),
     (6.75,2.17,2.44,1.56,2.12),(7.55,1.97,2.39,1.64,2.10),
     (8.25,1.84,2.34,1.69,2.08)]

def ease(t):
    t=max(0.,min(1.,t));return t*t*(3-2*t)
def mix(y):return ease((y-.2)/2.2)
def width(y):
    t=mix(y);return H.width(y)*(1-t)+H.cubic(AFT,y,1)*t
def skin(x,y,upper=True):
    t=mix(y)
    old=H.skin(x*H.width(y)/max(width(y),.001),y,upper)
    q=min(1.,abs(x)/max(width(y),.001))
    top,keel,edge=[H.cubic(AFT,y,k) for k in [2,3,4]]
    bump=math.exp(-((abs(x)-CX)/.63)**4)
    if upper:
        new=edge+(top-edge)*(1-q**4.2)+.105*bump-.034*math.exp(-(x/.36)**2)
        new-=.15*ease((y-6.8)/1.45)*math.exp(-(x/.34)**2)
    else:
        # Align breakpoints with the ring vertices so the underside has actual facets.
        values=[0,.3826834324,.7071067812,.9238795325,1.]
        table=[(v,keel+(edge-keel)*v**2.65-.115*math.exp(-((v*width(y)-CX)/.69)**4)) for v in values]
        new=B.interp(table,q,1)
        new+=.10*ease((y-6.8)/1.45)*math.exp(-(x/.34)**2)
    return old*(1-t)+new*t

def belongs(ob,parent):
    p=ob.parent
    while p:
        if p==parent:return True
        p=p.parent
    return False

def rest_matrix(ob):
    if 'aft_base_matrix' not in ob:
        ob['aft_base_matrix']=[v for row in ob.matrix_world for v in row]
    raw=list(ob['aft_base_matrix']);return Matrix([raw[i:i+4] for i in range(0,16,4)])

def hull():
    ys=sorted(set([-6.9+9.3*i/160 for i in range(161)]+[2.4+5.85*i/90 for i in range(1,91)]+
        [s[0] for s in B.STATIONS if -6.9<s[0]<8.25]+[s[0] for s in AFT if -6.9<s[0]<8.25]))
    n=64;verts=[];faces=[]
    for y in ys:
        for j in range(n):
            a=2*math.pi*j/n;x=width(y)*math.cos(a)
            verts.append((x,y,skin(x,y,j<=n//2)))
    for i in range(len(ys)-1):
        for j in range(n):faces.append((i*n+j,i*n+(j+1)%n,(i+1)*n+(j+1)%n,(i+1)*n+j))
    faces += [tuple(range(n-1,-1,-1)),tuple((len(ys)-1)*n+j for j in range(n))]
    ob=B.mesh('F22 | Blended twin-engine fuselage',verts,faces,'RAM gray',B.GROUP['Main_Fuselage'],smooth=True)
    for e in ob.data.edges:
        a,b=e.vertices
        if a%n==b%n and (a%n in [0,32] or (a%n in [36,40,44,48,52,56,60] and verts[a][1]>3.6)):
            e.use_edge_sharp=True
    B.boolean_cut(ob,H.footprint('Aft cockpit opening cutter',.012,2.15,3.75,'intake interior',B.GROUP['Cockpit_Canopy']))
    cuts=[((0,-5.85,1.19),(.52,1.5,.8)),((0,-.2,1.08),(1.86,5.,1.66))]
    for side in [-1,1]:
        cuts += [((side*GEAR_X,2.8,1.32),(.76,1.80,1.64)),
                 ((side*1.48,-2.52,1.70),(1.10,2.70,.87)),
                 ((side*2.06,-.63,1.70),(.62,2.62,.58)),
                 ((side*CX,7.71,2.055),(1.56,3.32,.66))]
    for i,(c,d) in enumerate(cuts):B.boolean_cut(ob,B.box('Aft cavity cutter '+str(i),c,d,'intake interior',bevel=0))
    ob['aft_revision']=4
    return ob

def project_decals(body):
    bpy.context.view_layer.update();tree=BVHTree.FromObject(body,bpy.context.evaluated_depsgraph_get())
    for ob in B.SC.objects:
        if not ob.name.startswith(('F22 | Dorsal access joint ','F22 | Engine maintenance RAM patch ')):continue
        if ob.type=='MESH':
            for v in ob.data.vertices:
                if v.co.y>-.1:
                    hit=tree.ray_cast(Vector((v.co.x,v.co.y,7)),Vector((0,0,-1)))[0]
                    if hit:v.co.z=hit.z+.0011
        elif ob.type=='CURVE':
            ob.data.bevel_depth=.0015
            for sp in ob.data.splines:
                for p in sp.points:
                    if p.co.y>-.1:
                        hit=tree.ray_cast(Vector((p.co.x,p.co.y,7)),Vector((0,0,-1)))[0]
                        if hit:p.co=(p.co.x,p.co.y,hit.z+.0004,1)

def tails_and_wings():
    fin=B.GROUP['Vertical_Tails']
    for ob in B.SC.objects:
        if not belongs(ob,fin):continue
        original=rest_matrix(ob)
        centre=original@Vector(sum((Vector(p) for p in ob.bound_box),Vector())/8) if ob.type!='EMPTY' else original.translation
        side=1 if centre.x>0 else -1
        shear=side*(math.tan(CANT)-.364)
        transform=Matrix.Identity(4);transform[0][2]=shear
        transform[0][3]=side*(1.69-1.43)-shear*2.43
        ob.matrix_world=transform@original
        if ob.type=='CURVE' and ob.data.bevel_depth:
            ob.data.bevel_depth=min(ob.data.bevel_depth,.005 if 'leading-edge' in ob.name else .002)
        # Shorten the lower trailing corner to keep it on the smaller aft housing.
        if not ob.get('aft_compact_tail_foot'):
            if ob.type=='MESH':
                for v in ob.data.vertices:
                    if v.co.z<3.0 and v.co.y>8.23:
                        v.co.y=min(v.co.y,8.23+max(0.,v.co.z-2.43)*.10)
            elif ob.type=='CURVE' and ob.data.splines:
                for sp in ob.data.splines:
                    for p in sp.points:
                        if p.co.z<3.0 and p.co.y>8.23:
                            p.co.y=min(p.co.y,8.23+max(0.,p.co.z-2.43)*.10)
            ob['aft_compact_tail_foot']=True
        ob['aft_tail_cant_degrees']=26
    wing_groups=[B.GROUP['Left_Wing'],B.GROUP['Right_Wing']]
    for ob in B.SC.objects:
        if ob.type not in ['MESH','CURVE']:continue
        wing=any(belongs(ob,g) for g in wing_groups) or ob.name.startswith(('F22 | Wing navigation light ','F22 | Low visibility national '))
        if not wing or ob.get('aft_level_wing'):continue
        if ob.type=='MESH':
            matrix=ob.matrix_world.copy();inv=matrix.inverted()
            for v in ob.data.vertices:
                p=matrix@v.co;f=max(0.,min(1.,(abs(p.x)-1.43)/5.37))
                if any(k in ob.name for k in ['main composite surface','flaperon','aileron']):
                    leading=-2.15+5.03*f;trailing=5.33-1.08*f;u=max(0.,min(1.,(p.y-leading)/(trailing-leading)))
                    oldtop=B.wing_point(1,f,u)[2]
                    if p.z<oldtop-.003:p.z+=(oldtop-p.z)*.28
                p.z+=.14*f;v.co=inv@p
        else:
            for sp in ob.data.splines:
                for p in sp.points:
                    f=max(0.,min(1.,(abs(p.co.x)-1.43)/5.37));p.co.z+=.14*f
        ob['aft_level_wing']=True
    # Replace slab-like stabilators with tapered, thin, closed airfoil surfaces.
    for ob in list(B.SC.objects):
        if belongs(ob,B.GROUP['Horizontal_Stabilators']):bpy.data.objects.remove(ob,do_unlink=True)
    for side in [-1,1]:
        verts=[];faces=[];n=33;k=31
        for lower in [False,True]:
            for i in range(n):
                f=i/(n-1);x=side*(2.25+2.18*f)
                leading=5.12+2.53*f
                trailing=9.06+.39*f/.52 if f<=.52 else 9.45-1.13*(f-.52)/.48
                for j in range(k):
                    u=j/(k-1);y=leading+(trailing-leading)*u
                    profile=math.sin(math.pi*u)**.72*(1-.76*f)
                    z=2.115+(.049*profile+.003 if not lower else -.045*profile-.003)
                    verts.append((x,y,z))
        for offset in [0,n*k]:
            faces.extend([(offset+i*k+j,offset+i*k+j+1,offset+(i+1)*k+j+1,offset+(i+1)*k+j) for i in range(n-1) for j in range(k-1)])
        edge=list(range(k))+[i*k+k-1 for i in range(1,n)]+[(n-1)*k+j for j in range(k-2,-1,-1)]+[i*k for i in range(n-2,0,-1)]
        faces.extend([(a,b,b+n*k,a+n*k) for a,b in zip(edge,edge[1:]+edge[:1])])
        B.mesh('F22 | Aft v3 thin stabilator '+str(side),verts,faces,'RAM gray',B.GROUP['Horizontal_Stabilators'],smooth=True)
        outline=[(side*2.44,6.50),(side*3.82,7.75),(side*3.35,9.05),(side*2.43,8.86)]
        def project(x,y):
            f=(abs(x)-2.25)/2.18;lead=5.12+2.53*f
            trail=9.06+.39*f/.52 if f<=.52 else 9.45-1.13*(f-.52)/.48
            u=max(0.,min(1.,(y-lead)/(trail-lead)))
            return (x,y,2.119+.049*math.sin(math.pi*u)**.72*(1-.76*f))
        B.projected_patch('F22 | Aft v3 stabilator tonal field '+str(side),outline,project,'RAM dark',B.GROUP['Horizontal_Stabilators'],steps=12)

def ring(cx,y,w,bottom,top,corner=.12):
    l,r=cx-w/2,cx+w/2;d=(top-bottom)*corner;dx=w*corner
    return [(l+dx,y,top),(r-dx,y,top),(r,y,top-d),(r,y,bottom+d),
            (r-dx,y,bottom),(l+dx,y,bottom),(l,y,bottom+d),(l,y,top-d)]

def loft(name,rings,mat,parent,coll='aircraft',smooth=False):
    n=len(rings[0]);verts=[p for r in rings for p in r]
    faces=[(i*n+j,i*n+(j+1)%n,(i+1)*n+(j+1)%n,(i+1)*n+j) for i in range(len(rings)-1) for j in range(n)]
    return B.mesh(name,verts,faces,mat,parent,coll,smooth=smooth)

def nozzles():
    # A separate, darker metal keeps the narrow lips visually subordinate to the skin.
    metal=bpy.data.materials.get('F22 | Exhaust titanium')
    if not metal:
        metal=B.MAT['titanium'].copy();metal.name='F22 | Exhaust titanium'
    shader=next(n for n in metal.node_tree.nodes if n.type=='BSDF_PRINCIPLED')
    shader.inputs[0].default_value=(.18,.195,.21,1);shader.inputs[1].default_value=.78
    shader.inputs[2].default_value=.38;metal.diffuse_color=(.18,.195,.21,1)
    B.MAT['Exhaust titanium']=metal
    old_actions={o.name:o.animation_data.action for o in B.SC.objects if o.type=='EMPTY' and '2D nozzle' in o.name and o.animation_data}
    prefixes=('F22 | F119 angular exhaust shroud ','F22 | Exhaust shroud RAM zigzag ',
        'F22 | Rectangular ceramic nozzle tunnel ','F22 | Dark recessed afterburner face ',
        'F22 | Internal flameholder ','F22 | Afterburner internal spoke ',
        'F22 | Exhaust liner cooling rib ','F22 | Serrated ','F22 | Petal heat stripe ',
        'F22 | Rectangular nozzle side cheek ','F22 | Nozzle hydraulic ','F22 | Aft v3 ')
    # Stabilators and their coating were created above; leave those intact.
    for ob in list(B.SC.objects):
        match=ob.name.startswith(prefixes) and not belongs(ob,B.GROUP['Horizontal_Stabilators'])
        if match or (ob.type=='EMPTY' and '2D nozzle' in ob.name):bpy.data.objects.remove(ob,do_unlink=True)
    rigs=[]
    for side in [-1,1]:
        cx=side*CX;engine=B.GROUP['Engine_Left' if side==-1 else 'Engine_Right'];par=B.GROUP['Exhaust_Nozzles']
        rings=[]
        for i in range(27):
            t=i/26;y=5.65+2.10*t
            section=ring(cx,y,1.75-.10*ease(t),1.60+.095*t,2.47+.016*math.sin(math.pi*t),.115)
            join=ease(t/.35)
            section=[(x,yy,skin(x,yy,j in [0,1,2,7])*(1-join)+z*join) for j,(x,yy,z) in enumerate(section)]
            rings.append(section)
        fair=loft('F22 | Aft v3 integrated nacelle fairing '+str(side),rings,'RAM gray',engine)
        fair['aft_shell_blend']='multi-station faceted skin'
        B.line('F22 | Aft v3 nacelle service seam '+str(side),ring(cx,6.92,1.69,1.657,2.485,.115),.0014,'panel seam',engine,closed=True)
        # Ceramic duct is open from a recessed dark plane through to the rectangular outlet.
        duct=[]
        for i in range(30):
            t=i/29;y=6.07+3.0*t
            duct.append(ring(cx,y,1.416+.030*t,1.783+.012*t,2.323-.015*t,.028))
        loft('F22 | Aft v3 rectangular ceramic liner '+str(side),duct,'nozzle ceramic',par,'systems')
        B.surface('F22 | Aft v3 recessed exhaust shadow plane '+str(side),duct[0],'intake interior',engine,'systems')
        for j in range(11):
            y=6.50+j*.225
            B.line('F22 | Aft v3 liner cooling frame '+str((side,j)),ring(cx,y,1.424,1.800,2.300,.028),.0045,'heat discolored alloy',par,closed=True,coll='systems')
        for j in range(8):
            x=cx-.61+j*1.22/7
            B.line('F22 | Aft v3 internal vertical cooling rib '+str((side,j)),[(x,6.35,1.805),(x,6.35,2.295)],.009,'nozzle ceramic',engine,coll='systems')
        for upper in [False,True]:
            rootz=NOZZLE_TOP_ROOT if upper else NOZZLE_BOTTOM_ROOT
            tipz=NOZZLE_TOP_TIP if upper else NOZZLE_BOTTOM_TIP
            name='F22 | 2D nozzle '+('upper' if upper else 'lower')+' hinge '+str(side)
            rig=B.empty(name,par,location=(cx,7.72,rootz));rigs.append((rig,upper))
            if name in old_actions:rig.animation_data_create();rig.animation_data.action=old_actions[name]
            else:
                for frame,angle in [(1,0),(465,0),(491,-.10),(541,-.10),(591,0),(660,0)]:
                    rig.rotation_euler.x=angle;rig.keyframe_insert(data_path='rotation_euler',frame=frame)
            for j in range(11):
                x0=cx-NOZZLE_WIDTH/2+j*NOZZLE_WIDTH/11+.0025
                x1=cx-NOZZLE_WIDTH/2+(j+1)*NOZZLE_WIDTH/11-.0025
                ytip=9.095+(.020 if j%2 else -.020)
                outline=[(x0,7.69,rootz),(x1,7.69,rootz),(x1,8.55,rootz*.45+tipz*.55),
                    (x1,ytip-.040,tipz),((x0+x1)/2,ytip+.070,tipz),(x0,ytip-.040,tipz),(x0,8.55,rootz*.45+tipz*.55)]
                mat='Exhaust titanium'
                B.prism('F22 | Aft v3 '+('upper' if upper else 'lower')+' vectoring petal '+str((side,j)),outline,.026,mat,rig,bevel=.0015)
                iz=tipz+(-.017 if upper else .017)
                tooth=[(x0+.022,8.72,iz),(x1-.022,8.72,iz),(x1-.022,9.055,iz),((x0+x1)/2,8.985,iz),(x0+.022,9.055,iz)]
                B.prism('F22 | Aft v3 serrated inner lip '+str((side,upper,j)),tooth,.012,'nozzle ceramic',rig,coll='systems',bevel=.001)
                stripe=[(x0+.018,7.87,rootz+(.014 if upper else -.014)),(x0+.018,8.55,rootz*.45+tipz*.55+(.014 if upper else -.014))]
                B.line('F22 | Aft v3 petal cooling joint '+str((side,upper,j)),stripe,.0017,'nozzle ceramic',rig)
            # Discrete actuators visually connect the articulated flap to the root structure.
            for j in [-1,1]:
                x=cx+j*.57;z=rootz+(.032 if upper else -.032)
                B.cylinder('F22 | Aft v3 vector actuator casing '+str((side,upper,j)),(x,7.42,z),(x,7.96,z),.027,'titanium',engine,'systems')
                B.cylinder('F22 | Aft v3 vector actuator ram '+str((side,upper,j)),(x,7.96,z),(x,8.25,z+(-.032 if upper else .032)),.012,'hydraulic chrome',rig,'systems')
        for flank in [-1,1]:
            x=cx+flank*.783
            outline=[(x,7.68,1.69),(x,9.15,1.794),(x,9.15,2.33),(x,7.68,2.46)]
            B.prism('F22 | Aft v3 stationary side cheek '+str((side,flank)),outline,.028,'Exhaust titanium',par,normal=(1,0,0),bevel=.002)
            innerx=cx+flank*.731
            pp=[(innerx,7.74,1.783),(innerx,9.075,1.795),(innerx,9.075,2.308),(innerx,7.74,2.323)]
            B.surface('F22 | Aft v3 sidewall thermal liner '+str((side,flank)),pp,'nozzle ceramic',par,'systems')
    if 'f22systems' in sys.modules:sys.modules['f22systems'].NOZZLE_RIGS=rigs

def gear():
    parent=B.GROUP['Landing_Gear'];new_doors=[]
    for side in [-1,1]:
        rig=bpy.data.objects['F22 | Main landing gear retract pivot '+str(side)]
        children=[o for o in B.SC.objects if belongs(o,rig)]
        original=rest_matrix(rig);translate=Matrix.Translation((side*(GEAR_X-1.51),0,0));rig.matrix_world=translate@original
        bpy.context.view_layer.update()
        for ob in children:
            if ob.get('aft_gear_top') or ob.type not in ['MESH','CURVE']:continue
            matrix=ob.matrix_world.copy();inv=matrix.inverted()
            if ob.type=='MESH':
                for v in ob.data.vertices:
                    p=matrix@v.co;p.z+=.38*max(0.,min(1.,(p.z-1.12)/.51))**2;v.co=inv@p
            else:
                for sp in ob.data.splines:
                    for p in sp.points:
                        w=matrix@Vector(p.co[:3]);w.z+=.38*max(0.,min(1.,(w.z-1.12)/.51))**2;p.co=(*(inv@w),1)
            ob['aft_gear_top']=True
        for ob in B.SC.objects:
            if ob.name.startswith(('F22 | Main gear well roof '+str(side),'F22 | Main gear well rib ('+str(side)+', ')):
                ob.matrix_world=Matrix.Translation((side*(GEAR_X-1.51),0,.53))@rest_matrix(ob)
        name='F22 | Main gear door hinge '+str(side);old=bpy.data.objects[name]
        action=old.animation_data.action if old.animation_data else None
        for ob in list(B.SC.objects):
            if belongs(ob,old):bpy.data.objects.remove(ob,do_unlink=True)
        bpy.data.objects.remove(old,do_unlink=True)
        hinge_x=side*2.245;hinge_z=skin(hinge_x,2.8,False)-.01
        door=B.empty(name,parent,location=(hinge_x,2.8,hinge_z))
        if action:door.animation_data_create();door.animation_data.action=action
        outline=[(side*x,y,skin(side*x,y,False)-.006) for x,y in [(2.235,1.92),(1.525,2.06),(1.525,3.55),(2.235,3.70)]]
        B.prism('F22 | Main gear hinged well door '+str(side),outline,.024,'RAM gray',door,bevel=.003)
        for j in range(4):
            y=2.18+j*.38
            pp=[(side*x,yy,skin(side*x,yy,False)+.015) for x,yy in [(1.61,y),(2.15,y),(2.15,y+.032),(1.61,y+.032)]]
            B.prism('F22 | Main gear door stiffener '+str((side,j)),pp,.021,'bay liner',door,coll='systems',bevel=.001)
        new_doors.append((door,side,1.27))
        B.cylinder('F22 | Aft v3 gear trunnion support '+str(side),(side*GEAR_X,2.65,2.115),(side*GEAR_X,2.66,2.015),.092,'aluminum',parent,'systems')
    if 'f22systems' in sys.modules:
        s=sys.modules['f22systems'];s.GEAR_DOORS=[(bpy.data.objects['F22 | Nose gear door hinge '+str(side)],side,1.30) for side in [-1,1]]+new_doors

def fin_root_blends():
    for side in [-1,1]:
        verts=[];rows=55;cols=11
        for i in range(rows):
            y=5.7+2.55*i/(rows-1);longitudinal=ease((y-5.7)/.55)
            for j in range(cols):
                t=j/(cols-1);x=side*(1.56+.26*t)
                base=skin(x,y);ridge=math.sin(math.pi*t)**1.6
                z=base+max(0.,2.438-base)*ridge*longitudinal+.0007
                verts.append((x,y,z))
        faces=[(i*cols+j,i*cols+j+1,(i+1)*cols+j+1,(i+1)*cols+j) for i in range(rows-1) for j in range(cols-1)]
        B.mesh('F22 | Aft v3 blended fin root '+str(side),verts,faces,'RAM gray',B.GROUP['Main_Fuselage'],smooth=True)

def refine(save=True,backup=True):
    B.SC.frame_set(1);bpy.context.view_layer.update()
    if backup:
        folder=os.path.join(OUT,'revisions');os.makedirs(folder,exist_ok=True)
        path=os.path.join(folder,'F22_Raptor_before_nozzle_v4.blend')
        if not os.path.isfile(path):bpy.ops.wm.save_as_mainfile(filepath=path,copy=True,compress=True,check_existing=False)
    ob=bpy.data.objects.get('F22 | Blended twin-engine fuselage')
    if ob:bpy.data.objects.remove(ob,do_unlink=True)
    body=hull();project_decals(body);tails_and_wings();nozzles();gear();fin_root_blends()
    # Body joins the flat nozzle roofs through restrained coating fields, not raised plates.
    for side in [-1,1]:
        outline=[(side*.35,4.50),(side*.72,4.92),(side*.70,6.38),(side*.32,6.69)]
        B.projected_patch('F22 | Aft v3 central spine coating '+str(side),outline,
            lambda x,y:(x,y,skin(x,y)+.001),'RAM dark',B.GROUP['Main_Fuselage'],steps=14)
    H.camera('Rear',(-10.5,18.,8.5),(0,3.7,2.4),lens=50)
    H.camera('Nozzles',(5.5,14.9,3.9),(0,8.21,2.10),lens=58)
    rear=H.camera('Rear_Orthographic',(0,32,2.54),(0,4,2.54),ortho=16.1)
    H.camera('Aft_Detail',(9.5,17,9),(0,5.7,2.5),lens=49)
    H.camera('Aft_Underside',(6.5,15.0,.85),(0,5.75,1.57),lens=55)
    H.camera('Aft_Gear',(0,15,1.3),(0,3.0,.90),lens=80)
    light=bpy.data.objects.get('F22 | Studio aft correction fill')
    if not light:
        ids=[i.identifier for i in bpy.data.lights.bl_rna.functions['new'].parameters['type'].enum_items]
        data=bpy.data.lights.new('F22 Light | aft correction fill',next(x for x in ids if x=='AREA'))
        light=B.link(bpy.data.objects.new('F22 | Studio aft correction fill',data),'studio')
    light.location=(1,17,6.8);light.rotation_euler=(Vector((0,7.4,2.0))-light.location).to_track_quat('-Z','Y').to_euler()
    light.data.energy=1850;light.data.color=(.78,.86,1.0);light.data.size=6
    ref=r'C:\Users\15077\AppData\Local\Temp\codex-clipboard-ca479bcf-cabf-4395-be13-478e690b677a.png'
    if os.path.isfile(ref) and not bpy.data.images.get('F22 | Rear correction reference 03'):
        im=bpy.data.images.load(ref,check_existing=True);im.name='F22 | Rear correction reference 03';im.pack()
    B.SC.frame_set(1);bpy.context.view_layer.update()
    B.SC['aft_revision']='04: compact 2D nozzles, narrow metal lips and tapered aft fairings; 26-degree tails; 3.8m gear track'
    B.SC.camera=rear;B.SC.render.resolution_x=1920;B.SC.render.resolution_y=880;B.viewport(rear)
    for screen in bpy.data.screens:
        for area in screen.areas:
            if area.type=='VIEW_3D':
                sp=area.spaces.active;sp.region_3d.view_rotation=rear.rotation_euler.to_quaternion()
                sp.region_3d.view_location=(0,4,2.54);sp.region_3d.view_distance=24
    if save:bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT,'F22_Raptor.blend'),compress=True,check_existing=False)
    report={'revision':4,'main_gear_track':2*GEAR_X,'tail_cant_degrees':26,'aft_shell_max_width':5.04,
        'engine_visual_center_spacing':2*CX,'nozzle_outer_span':2*(CX+.797),
        'nozzle_exit_width':NOZZLE_WIDTH,'nozzle_exit_height':NOZZLE_TOP_TIP-NOZZLE_BOTTOM_TIP,
        'nozzle_width_reduction_percent':round(100*(1-NOZZLE_WIDTH/1.984),1),
        'nozzle_height_reduction_percent':round(100*(1-(NOZZLE_TOP_TIP-NOZZLE_BOTTOM_TIP)/.825),1),
        'wing_trailing_edge_thickness':.0065,'aft_body_vertices':len(body.data.vertices),
        'reference_dimensions':'Approximate illustration cues; proportions reconstructed visually',
        'cameras':['Rear_Orthographic','Aft_Detail','Aft_Underside','Aft_Gear'],
        'backup':'revisions/F22_Raptor_before_nozzle_v4.blend'}
    with open(os.path.join(OUT,'aft_revision.json'),'w',encoding='utf8') as f:json.dump(report,f,ensure_ascii=False,indent=2)
    path=os.path.join(OUT,'model_manifest.json')
    with open(path,encoding='utf8') as f:manifest=json.load(f)
    manifest.update(sceneObjects=len(B.SC.objects),cameraCount=len([o for o in B.SC.objects if o.type=='CAMERA']),
        materials=len([m for m in bpy.data.materials if m.users]),aftRevision=4,aftRevisionFile='aft_revision.json')
    with open(path,'w',encoding='utf8') as f:json.dump(manifest,f,ensure_ascii=False,indent=2)
    print('F22_AFT_REFINED '+json.dumps(report,ensure_ascii=False))

if __name__=='__main__':refine()
