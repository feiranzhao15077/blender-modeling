"""V2 refinement of the existing J20 scene, driven through Blender MCP.

The supplied reference illustration supplies the visual proportions. This is
an exterior art model, not a certified dimensional or aerodynamic model.
Execute this file in the original builder module's namespace, then call the
three staged functions: optimize_airframe, optimize_mechanics, finalize_v2.
"""
from mathutils import Matrix
from math import tan, radians
import random

V2_OUT=r'E:\blender建模\J20'
V2_PATH=os.path.join(V2_OUT,'J20_优化版.blend')
V2_PREFIX='J20 | '
TARGET=(21.2,13.0,4.5)
V2_PROFILES=[
    (-10.25,.004,2.125,2.115),(-10.0,.145,2.245,2.030),
    (-9.65,.325,2.38,1.935),(-9.10,.535,2.525,1.825),
    (-8.52,.725,2.665,1.715),(-7.89,.850,2.73,1.645),
    (-7.12,.925,2.755,1.615),(-6.12,1.07,2.765,1.575),
    (-5.12,1.27,2.735,1.545),(-4.25,1.47,2.69,1.505),
    (-3.25,1.67,2.625,1.475),(-1.85,1.85,2.565,1.45),
    (-.45,1.99,2.535,1.425),(1.10,2.06,2.520,1.41),
    (2.65,2.05,2.51,1.40),(4.25,1.98,2.49,1.40),
    (5.62,1.87,2.46,1.42),(7.05,1.73,2.405,1.48),
    (8.33,1.59,2.315,1.605),(9.12,1.45,2.225,1.755)
]
PROFILES=V2_PROFILES
TOP_F=[-1,-.97,-.92,-.86,-.77,-.66,-.52,-.35,-.17,0,.17,.35,.52,.66,.77,.86,.92,.97,1]
BOT_F=[.96,.85,.68,.45,.22,0,-.22,-.45,-.68,-.85,-.96]
CP=[(-8.01,.018,.012),(-7.75,.265,.245),(-7.25,.455,.495),
    (-6.67,.555,.620),(-6.05,.545,.570),(-5.52,.455,.37),
    (-5.04,.285,.155),(-4.76,.017,.012)]

def purge_objects(group):
    for ob in list(C[group].objects):
        bpy.data.objects.remove(ob,do_unlink=True)

def remove_named(text):
    ob=SCN.objects.get(V2_PREFIX+text)
    if ob: bpy.data.objects.remove(ob,do_unlink=True)

def hermite_profile(x):
    p=PROFILES
    if x<=p[0][0]: return p[0][1:]
    if x>=p[-1][0]: return p[-1][1:]
    for j in range(len(p)-1):
        a,b=p[j],p[j+1]
        if a[0]<=x<=b[0]:
            h=b[0]-a[0]; t=(x-a[0])/h; vals=[]
            for k in (1,2,3):
                d=(b[k]-a[k])/h
                dl=(a[k]-p[j-1][k])/(a[0]-p[j-1][0]) if j>0 else d
                dr=(p[j+2][k]-b[k])/(p[j+2][0]-b[0]) if j+2<len(p) else d
                m0=2*dl*d/(dl+d) if dl*d>0 else 0
                m1=2*dr*d/(dr+d) if dr*d>0 else 0
                value=(2*t**3-3*t**2+1)*a[k]+(t**3-2*t**2+t)*h*m0+(-2*t**3+3*t**2)*b[k]+(t**3-t**2)*h*m1
                vals.append(value)
            return tuple(vals)

profile=hermite_profile

def hull_surface(x,f,upper=True,lift=0):
    w,t,b=profile(x); mid=(t+b)/2; r=min(abs(f),1)
    k=min(1,(t-b)/.94)
    upper_edge=mid+.18*k
    side_z=max(t-.33*k,upper_edge+.025*k)
    if upper:
        if r<=.66: z=t-.125*k*(r/.66)**2
        elif r<=.90:
            u=(r-.66)/.24
            z=(t-.125*k)*(1-u*u*(3-2*u))+side_z*(u*u*(3-2*u))
        else:
            u=(r-.90)/.10; z=side_z*(1-u)+upper_edge*u
    else:
        if r<=.68: z=b+.07*k*(r/.68)**2
        else:
            u=(r-.68)/.32; z=(b+.07*k)*(1-u)+(mid-.10*k)*u
    return (x,f*w,z+(lift if upper else -lift))

def canopy_pt(x,a,lift=0):
    w,h=canopy_profile(x); y=w*cos(a)
    bodyw=profile(x)[0]
    z=hull_surface(x,y/bodyw,True)[2]+.014+h*sin(a)+lift
    return (x,y,z)

def interp_table(y, rows):
    if y<=rows[0][0]: return rows[0][1:]
    for a,b in zip(rows[:-1],rows[1:]):
        if y<=b[0]:
            t=(y-a[0])/(b[0]-a[0])
            return tuple(a[k]*(1-t)+b[k]*t for k in range(1,len(a)))
    return rows[-1][1:]

WPLAN=[(1.05,-2.62,7.22),(1.80,-1.87,6.97),(2.75,-.78,6.42),
       (3.72,.35,5.91),(4.80,1.56,5.24),(5.70,2.52,4.72),(6.465,3.27,4.26)]
def wing_bounds(y):
    le,te=interp_table(y,WPLAN)
    t=(y-1.05)/(6.465-1.05)
    return le,te,2.28-.068*t,.125-.095*t

def wing_pt(y,c,sgn=1,lift=0,upper=True):
    le,te,z,h=wing_bounds(y); x=le+(te-le)*c
    hshape=(sin(pi*c)**.78)*h
    if upper:
        flat=z+hshape
        w=profile(x)[0]; anchor=min(1.27,w*.60)
        if y<=anchor:
            zz=hull_surface(x,y/w)[2]+.0015
        else:
            az=hull_surface(x,anchor/w)[2]
            extrap=az-.066*(y-anchor)
            u=max(0,min(1,(y-anchor)/(3.3-anchor)))
            u=u*u*(3-2*u)
            zz=extrap*(1-u)+flat*u
    else:
        zz=z-.69*hshape
    return (x,sgn*y,zz+lift)

def airfoil_grid(name,ys,cs,sgn,fill_cells=None,mat='skin',group='Wings & control surfaces',surface_fn=None):
    nc=len(cs); ny=len(ys); n=nc*ny
    fn=surface_fn or (lambda y,c,upper:wing_pt(y,c,sgn,0,upper))
    verts=[fn(y,c,upper) for upper in (True,False) for y in ys for c in cs]
    faces=[]; perimeter={}
    for j in range(ny-1):
        for i in range(nc-1):
            if fill_cells and not fill_cells(j,i): continue
            a=j*nc+i; q=(a,a+1,a+nc+1,a+nc)
            faces.extend([q,tuple(n+k for k in reversed(q))])
            for aa,bb in zip(q,q[1:]+q[:1]):
                key=tuple(sorted((aa,bb)))
                perimeter[key]=perimeter.get(key,0)+1
    for (aa,bb),count in perimeter.items():
        if count==1: faces.append((aa,n+aa,n+bb,bb))
    ob=mesh(name,verts,faces,mat,group,True)
    ob['construction']='Closed airfoil solid, smooth profile; control cutouts are actual geometry'
    return ob

def set_pivot(ob,pivot):
    p=Vector(pivot)
    ob.data.transform(Matrix.Translation(-p))
    ob.location=p
    ob['hinge_origin']=tuple(p)

def hull_v2():
    global HULL
    purge_objects('Airframe')
    C['Airframe'].objects.link(ROOT)
    xs=[]
    for a,b in zip(PROFILES[:-1],PROFILES[1:]): xs += [a[0]+(b[0]-a[0])*i/7 for i in range(7)]
    xs.append(PROFILES[-1][0])
    HULL=loft('Chined blended fuselage',[hull_ring(x) for x in xs])
    HULL.data.materials.append(M['radome'])
    if 'radome_side' not in M:
        material('radome_side','Radome side facet variation',(.185,.215,.239),.04,.57)
    HULL.data.materials.append(M['radome_side'])
    for face in HULL.data.polygons:
        center=sum((HULL.data.vertices[i].co for i in face.vertices),Vector())/len(face.vertices)
        if center.x<-8.34:
            face.material_index=2 if abs(center.y)>profile(center.x)[0]*.64 else 1
    footprint=[(x,w*.955) for x,w,h in CP]+[(x,-w*.955) for x,w,h in reversed(CP)]
    cut(HULL,loft('Temporary shaped cockpit opening',[[(x,y,z) for x,y in footprint] for z in [2.15,3.9]],None,'Cockpit'),'Cockpit compound aperture')
    HULL['revision']='V2 monotone cubic longitudinal curves, fuller nose and blended shoulder chines'

def wings_v2():
    purge_objects('Wings & control surfaces')
    ys=[1.05,1.5,1.85,2.40,3.05,3.72,3.84,4.5,5.2,5.72,6.18,6.465]
    cs=[0,.02,.07,.20,.40,.58,.70,.77,.80,.88,.95,1]
    for side,s in [('PORT',-1),('STARBOARD',1)]:
        def keep(j,i):
            ym=(ys[j]+ys[j+1])/2
            cmin=cs[i]
            return not ((1.85<ym<3.72 and cmin>=.80) or (3.84<ym<6.18 and cmin>=.77))
        airfoil_grid(side+' main delta wing',ys,cs,s,keep)
        for part,yp,cp in [('Inboard flaperon',[1.866,2.4,3.05,3.704],[.804,.88,.95,1]),
                           ('Outboard aileron',[3.856,4.5,5.2,5.72,6.164],[.774,.84,.93,1])]:
            ob=airfoil_grid(side+' '+part,yp,cp,s)
            hinge=[wing_pt(y,cp[0],s) for y in [yp[0],yp[-1]]]
            set_pivot(ob,(Vector(hinge[0])+Vector(hinge[1]))/2)
            ob['control_surface']='Separate volumetric mesh with local hinge origin'
        def can_fn(y,c,upper):
            u=(y-1.11)/(3.48-1.11)
            le=-5.47+1.66*u; te=-2.80-.27*u
            base=2.55-.095*u
            h=(.081-.048*u)*(sin(pi*c)**.75)
            return (le+(te-le)*c,s*y,base+(h if upper else -.63*h))
        can=airfoil_grid(side+' all moving canard',[1.11,1.33,1.70,2.22,2.86,3.48],[0,.025,.08,.25,.55,.82,1],s,surface_fn=can_fn)
        set_pivot(can,(-4.18,s*1.18,2.548))
        # Root fairing conceals the small cylindrical pivot instead of exposing a ball.
        cylinder(side+' canard compact pivot',(-4.18,s*1.12,2.548),(-4.18,s*1.43,2.548),.081,'steel','Wings & control surfaces',24)
        fair=[(-5.03,s*1.02,2.64),(-4.50,s*1.42,2.61),(-3.33,s*1.49,2.55),(-3.12,s*1.13,2.56)]
        plate(side+' blended canard root fairing',fair,.012,'skin','Wings & control surfaces',bulge=.04)
        # 26.5-degree outward cant, with clipped upper corners and thicker root.
        angle=radians(26.5); zbase=2.41
        def finp(x,z,chord_fraction=0):
            return (x,s*(1.58+.21*chord_fraction+(z-zbase)*tan(angle)),z)
        poly=[finp(4.89,zbase),finp(7.05,4.35),finp(7.21,4.487),
              finp(8.57,4.487,1),finp(8.66,4.39,1),finp(8.48,zbase,1)]
        fin=plate(side+' outward canted vertical tail',poly,.021,'skin','Wings & control surfaces',normal=(0,s*cos(angle),-sin(angle)),bulge=.077)
        fin['cant_degrees']=26.5; fin['tip_geometry']='Clipped corners; tapered diamond section'
        # Swept side booms join engine shoulders and fin roots without a flat shelf.
        rings=[]
        for x,cy,w,t,b in [(4.90,1.56,.21,2.49,1.98),(6.10,1.69,.25,2.50,1.88),
                            (7.75,1.83,.29,2.46,1.88),(8.67,1.96,.27,2.34,1.91),
                            (9.48,2.01,.15,2.23,1.99),(9.95,2.02,.003,2.14,2.13)]:
            rings.append([(x,s*(cy-w),2.18),(x,s*(cy-w*.50),t-.015),(x,s*cy,t),
                          (x,s*(cy+w*.62),t-.055),(x,s*(cy+w),2.14),
                          (x,s*(cy+w*.5),b+.03),(x,s*cy,b),(x,s*(cy-w*.5),b+.025)])
        loft(side+' integrated tail boom fairing',rings,'skin','Wings & control surfaces',True,True)
        ventral=[(6.11,s*1.81,1.74),(7.10,s*2.15,.91),(8.40,s*2.19,1.05),(8.37,s*1.86,1.78)]
        plate(side+' ventral fin',ventral,.024,'skin','Wings & control surfaces',normal=(0,s*.91,.414),bulge=.046)

def cockpit_v2():
    purge_objects('Cockpit')
    if 'harness' not in M: material('harness','Seat harness webbing',(.24,.25,.22),.03,.88)
    box('Cockpit deep floor',(-6.40,0,2.22),(2.10,.88,.08),'dark','Cockpit',.018)
    for s in [-1,1]:
        box('Cockpit side console '+str(s),(-6.50,s*.375,2.47),(1.52,.14,.27),'seat','Cockpit',.021)
        for k in range(7):
            box('Console switch '+str(s)+' '+str(k),(-7.00+.13*k,s*.37,2.615),(.044,.037,.017),'gear','Cockpit',.006)
    box('Ejection seat lower structure',(-6.22,0,2.41),(.71,.56,.20),'steel','Cockpit',.034)
    box('Ejection seat cushion',(-6.25,0,2.54),(.69,.51,.16),'seat','Cockpit',.044)
    box('Ejection seat back',(-5.96,0,2.79),(.22,.54,.59),'seat','Cockpit',.044)
    box('Ejection seat headrest',(-5.95,0,3.09),(.28,.32,.19),'seal','Cockpit',.029)
    for s in [-1,1]:
        cylinder('Seat structure rail '+str(s),(-5.87,s*.295,2.34),(-5.87,s*.295,3.08),.018,'steel','Cockpit',16)
        line('Shoulder harness '+str(s),[(-6.08,s*.155,3.02),(-6.14,s*.19,2.78),(-6.49,s*.22,2.63)],.016,'harness','Cockpit')
    box('Main instrument hood',(-7.08,0,2.77),(.29,.75,.29),'seal','Cockpit',.032)
    for k,y in enumerate([-.24,0,.24]):
        box('Cockpit display surround '+str(k),(-6.927,y,2.785),(.014,.206,.16),'steel','Cockpit',.01)
        box('Cockpit active display '+str(k),(-6.915,y,2.788),(.007,.178,.132),'screen','Cockpit',.005)
    cylinder('Control stick',(-6.60,0,2.48),(-6.66,0,2.76),.020,'seal','Cockpit',16)
    plate('HUD combiner glass',[(-7.16,-.155,2.97),(-7.16,.155,2.97),(-7.055,.155,3.11),(-7.055,-.155,3.11)],.005,'glass','Cockpit',normal=(.8,0,-.6))
    xs=[]
    for a,b in zip(CP[:-1],CP[1:]): xs += [a[0]+(b[0]-a[0])*j/7 for j in range(7)]
    xs.append(CP[-1][0]); na=33
    verts=[canopy_pt(x,pi*k/(na-1)) for x in xs for k in range(na)]
    faces=[]
    for j in range(len(xs)-1):
        for k in range(na-1):
            a=j*na+k; faces.append((a,a+1,a+na+1,a+na))
    glass=mesh('Compound curved canopy glass',verts,faces,'glass','Cockpit',True)
    solid=glass.modifiers.new('Laminated canopy shell','SOLIDIFY'); solid.thickness=.004
    glass['revision']='Reduced height; boundary conforms to fuselage surface; low metallic transmission glass'
    for a,side in [(0,'STARBOARD'),(pi,'PORT')]:
        pts=[canopy_pt(x,a,.002) for x in xs]
        line(side+' canopy gasket',pts,.018,'seal','Cockpit')
        line(side+' canopy frame',[(x,y*1.032,z-.008) for x,y,z in pts],.019,'edge','Cockpit')
    line('Windshield bow',[canopy_pt(-7.20,pi*k/48,.005) for k in range(49)],.012,'edge','Cockpit')
    line('Aft canopy bow',[canopy_pt(-5.10,pi*k/48,.005) for k in range(49)],.013,'edge','Cockpit')
    for s in [-1,1]:
        cylinder('Canopy hinge mechanism '+str(s),(-5.15,s*.322,2.726),(-4.95,s*.185,2.742),.017,'steel','Cockpit',16)

def intakes_v2():
    purge_objects('Intakes')
    for side,s in [('PORT',-1),('STARBOARD',1)]:
        # Slanted trapezoidal mouth and inward compression ramp, never a center cone.
        front=[(-4.72,s*1.14,2.425),(-4.27,s*2.045,2.475),
               (-4.095,s*1.945,1.465),(-4.58,s*1.345,1.50)]
        center=sum((Vector(v) for v in front),Vector())/4
        outer=[tuple(center+(Vector(v)-center)*1.095) for v in front]
        rimback=[(x+.075,y,z) for x,y,z in front]
        throat=[(-2.3,s*1.47,2.24),(-2.3,s*1.995,2.31),(-2.3,s*1.925,1.61),(-2.3,s*1.455,1.59)]
        cut(HULL,loft(side+' temporary deep inlet cut',[front,[(-2.25,y,z) for x,y,z in front]],None,'Intakes'),side+' actual inlet depth')
        rear=[(-1.63,s*1.545,2.535),(-1.63,s*2.155,2.365),(-1.63,s*2.08,1.485),(-1.63,s*1.485,1.44)]
        loft(side+' swept DSI external fairing',[outer,rear],'skin','Intakes',False,False)
        mesh(side+' inlet angled lip',outer+front,[(i,(i+1)%4,4+(i+1)%4,4+i) for i in range(4)],'edge','Intakes')
        loft(side+' inlet metallic lip depth',[front,rimback],'radome','Intakes',False,False)
        loft(side+' lined inlet throat',[rimback,throat],'dark','Intakes',False,False)
        mesh(side+' inlet deep shadow',throat,[(0,1,2,3)],'dark','Intakes')
        ramp=[(-5.12,s*1.035,2.47),(-4.71,s*1.26,2.50),(-4.22,s*1.40,2.39),(-3.57,s*1.43,2.31),(-4.12,s*1.17,2.50)]
        plate(side+' shaped diverterless compression ramp',ramp,.010,'skin','Intakes',bulge=.045)
        line(side+' intake edge coating',outer,.006,'radome','Intakes',True)
        p=[(-1.68,s*2.156,2.365),(-.44,s*2.176,2.38),(1.15,s*2.104,2.31),
           (.78,s*2.069,1.60),(-.58,s*2.10,1.465),(-1.62,s*2.08,1.485)]
        plate(side+' swept intake flank',p,.012,'skin','Intakes',normal=(0,s,0),bulge=.018)
        # Short inset on each flank follows the same angled opening language.
        line(side+' intake flank service seam',[(-1.45,s*2.159,2.17),(-.31,s*2.180,2.17),(.04,s*2.161,1.72),(-1.23,s*2.114,1.71)],.004,'seam','Surface details',True)

def material_v2():
    bs=next(n for n in M['glass'].node_tree.nodes if n.type=='BSDF_PRINCIPLED')
    bs.inputs[0].default_value=(.68,.79,.86,1)
    bs.inputs[1].default_value=0
    bs.inputs[2].default_value=.105
    bs.inputs[3].default_value=1.45
    bs.inputs[19].default_value=.965
    bs.inputs[20].default_value=.085
    bs.inputs[30].default_value=165
    bs.inputs[31].default_value=1.32
    M['glass'].diffuse_color=(.20,.31,.38,1)
    colors={
        'radome':((.19,.22,.25),.05,.57),
        'edge':((.21,.245,.27),.23,.51),
        'seam':((.11,.132,.151),.10,.70),
        'dark':((.024,.034,.044),.24,.65),
        'nozzle':((.17,.19,.21),.88,.37),
        'nozzle_alt':((.105,.127,.15),.84,.46),
        'gear':((.37,.405,.432),.56,.32),
        'ground':((.07,.094,.125),.10,.70)
    }
    for key,(color,metal,rough) in colors.items():
        m=M[key]; m.diffuse_color=(*color,1)
        p=next(n for n in m.node_tree.nodes if n.type=='BSDF_PRINCIPLED')
        p.inputs[0].default_value=(*color,1); p.inputs[1].default_value=metal; p.inputs[2].default_value=rough
    m=M['skin']; p=next(n for n in m.node_tree.nodes if n.type=='BSDF_PRINCIPLED')
    p.inputs[1].default_value=.19; p.inputs[2].default_value=.57
    vor=next(n for n in m.node_tree.nodes if n.type=='TEX_VORONOI'); vor.inputs[2].default_value=1.05
    ramp=next(n for n in m.node_tree.nodes if n.type=='VALTORGB')
    cols=[(.184,.215,.243,1),(.232,.260,.285,1),(.268,.296,.320,1),(.309,.335,.355,1)]
    for el,col in zip(sorted(ramp.color_ramp.elements,key=lambda e:e.position),cols): el.color=col
    if 'turbine' not in M: material('turbine','Unlit turbine nickel steel',(.23,.255,.28),.83,.43)
    if 'inner_metal' not in M: material('inner_metal','Dark heat treated liner',(.061,.078,.10),.72,.50)
    if 'burnt' not in M: material('burnt','Oxidized titanium collar',(.15,.142,.134),.82,.47)

def optimize_airframe():
    global ROOT
    SCN.name='J20 | Optimized reference exterior'
    # Unlink the root while replacing only this model's airframe meshes.
    C['Airframe'].objects.unlink(ROOT)
    purge_objects('Surface details')
    hull_v2()
    wings_v2()
    cockpit_v2()
    intakes_v2()
    material_v2()
    bpy.context.view_layer.update()
    print('V2 airframe, compound canopy, volumetric controls and DSI inlets rebuilt:',len(SCN.objects),'objects')

def engines_v2():
    purge_objects('Engines')
    for side,s in [('PORT',-1),('STARBOARD',1)]:
        cy=s*.845; cz=2.025
        # Remove the fuselage's rear cap in each nozzle throat, keeping visible depth.
        cutter=cylinder(side+' temporary open engine cut',(8.48,cy,cz),(9.23,cy,cz),.573,None,'Engines',64)
        cut(HULL,cutter,side+' open exhaust passage')
        rings=[xring(x,cy,cz,r,72,ez) for x,r,ez in [(3.25,.68,.54),(4.02,.78,.65),(4.70,.815,.755),(5.50,.79,.79),(6.60,.745,.855),(7.72,.701,.918),(8.60,.663,.97),(9.21,.648,1)]]
        ob=loft(side+' flowing engine shoulder',rings,'skin','Engines',False,True)
        bm=bmesh.new(); bm.from_mesh(ob.data); bm.verts.ensure_lookup_table()
        bm.faces.new([bm.verts[i] for i in reversed(range(72))])
        bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces)); bm.to_mesh(ob.data); bm.free()
        ob['revision']='Uncapped throat; tapered dorsal engine fairing'
        cylinder(side+' oxidized nozzle collar',(8.97,cy,cz),(9.21,cy,cz),.651,'burnt','Engines',72,cap=False)
        line(side+' collar expansion ring',xring(9.18,cy,cz,.657,96),.012,'nozzle_alt','Engines',True)
        for k in range(24):
            a0=2*pi*k/24+.007; a1=2*pi*(k+1)/24-.007; am=(a0+a1)/2
            spec=[(9.205,.657),(9.425,.666),(9.70,.619),(10.18,.553)]
            outer=[]; inner=[]
            for j,(x,r) in enumerate(spec):
                for a in [a0,am,a1]:
                    xx=x-(.074 if j==3 and a!=am else 0)
                    rr=r+(0.003 if a==am and j>0 else 0)
                    outer.append((xx,cy+rr*cos(a),cz+rr*sin(a)))
                    inner.append((xx,cy+(rr-.012)*cos(a),cz+(rr-.012)*sin(a)))
            verts=outer+inner; n=12; faces=[]
            for j in range(3):
                for i in range(2):
                    q=j*3+i
                    faces.extend([(q,q+1,q+4,q+3),(n+q+3,n+q+4,n+q+1,n+q)])
                for i in [0,2]:
                    q=j*3+i; faces.append((q,q+3,n+q+3,n+q))
            for i in range(2):
                faces.extend([(i,n+i,n+i+1,i+1),(9+i,10+i,n+10+i,n+9+i)])
            petal=mesh(side+' serrated nozzle petal %02d'%(k+1),verts,faces,'nozzle' if k%4 else 'nozzle_alt','Engines',False)
            bevel(petal,.0028,2)
            petal['trailing_edge']='Scalloped triangular petal end'
            pts=[(x,cy+(r+.004)*cos(am),cz+(r+.004)*sin(am)) for x,r in spec[:-1]]
            pts.append((10.145,cy+.566*cos(am),cz+.566*sin(am)))
            line(side+' nozzle petal raised rib %02d'%k,pts,.0055,'nozzle_alt','Engines')
            if k%2==0:
                a=am
                cylinder(side+' nozzle actuator link %02d'%k,(9.08,cy+.682*cos(a),cz+.682*sin(a)),(9.58,cy+.648*cos(a),cz+.648*sin(a)),.011,'steel','Engines',12)
                cylinder(side+' nozzle hinge pin %02d'%k,(9.265,cy+.667*cos(a),cz+.667*sin(a)),(9.30,cy+.667*cos(a),cz+.667*sin(a)),.020,'steel','Engines',12)
        loft(side+' heat treated nozzle lining',[xring(x,cy,cz,r,96) for x,r in [(8.94,.556),(9.23,.607),(9.54,.614),(9.79,.578),(10.16,.531)]],'inner_metal','Engines',False,False)
        for k in range(48):
            a=2*pi*k/48
            pts=[(x,cy+r*cos(a),cz+r*sin(a)) for x,r in [(9.16,.567),(9.48,.592),(9.85,.557),(10.105,.527)]]
            line(side+' internal liner rib %02d'%k,pts,.0035,'nozzle_alt','Engines')
        mesh(side+' deep turbine background',xring(8.95,cy,cz,.554,96),[tuple(range(96))],'dark','Engines')
        line(side+' turbine outer stator ring',xring(9.052,cy,cz,.528,96),.017,'turbine','Engines',True)
        line(side+' turbine central support ring',xring(9.195,cy,cz,.17,64),.011,'nozzle_alt','Engines',True)
        cylinder(side+' turbine spinner',(9.035,cy,cz),(9.37,cy,cz),.162,'turbine','Engines',48,.030)
        for k in range(32):
            a=2*pi*k/32; vertices=[]
            for r,da,xx in [(.163,0,9.225),(.275,.055,9.177),(.405,.145,9.10),(.518,.225,9.055)]:
                for off in [-.034,.034]:
                    ang=a+da+off
                    vertices.append((xx,cy+r*cos(ang),cz+r*sin(ang)))
            n=8; vertices += [(x-.015,y,z) for x,y,z in vertices.copy()]
            faces=[]
            for j in range(3):
                q=j*2
                faces += [(q,q+1,q+3,q+2),(n+q+2,n+q+3,n+q+1,n+q),(q,q+2,n+q+2,n+q),(q+1,n+q+1,n+q+3,q+3)]
            faces += [(0,n,n+1,1),(6,7,n+7,n+6)]
            mesh(side+' twisted turbine vane %02d'%(k+1),vertices,faces,'turbine','Engines',True)

def tire_v2(name,x,y,z,r,width):
    # Actual tire grooves are recessed into the profile rather than drawn on top.
    sections=[(-.5,.625),(-.5,.78),(-.455,.89),(-.36,.96),(-.29,.987),
              (-.264,.991),(-.250,.977),(-.234,.977),(-.220,.995),
              (-.105,.998),(-.09,.984),(-.075,.984),(-.06,1),
              (.06,1),(.075,.984),(.09,.984),(.105,.998),
              (.220,.995),(.234,.977),(.250,.977),(.264,.991),
              (.29,.987),(.36,.96),(.455,.89),(.5,.78),(.5,.625),(.28,.596),(-.28,.596)]
    verts=[]; n=96
    for fy,fr in sections:
        verts += [(x+r*fr*cos(2*pi*i/n),y+fy*width,z+r*fr*sin(2*pi*i/n)) for i in range(n)]
    faces=[]; ns=len(sections)
    for j in range(ns):
        nj=(j+1)%ns
        for i in range(n): faces.append((j*n+i,j*n+(i+1)%n,nj*n+(i+1)%n,nj*n+i))
    ob=mesh(name+' grooved tire',verts,faces,'rubber','Landing gear',True)
    ob['tread']='Four modeled circumferential grooves, rounded sidewall and hollow bead'
    cylinder(name+' wheel body',(x,y-width*.51,z),(x,y+width*.51,z),r*.628,'gear','Landing gear',64)
    for s in [-1,1]:
        yy=y+s*width*.513
        cylinder(name+' recessed hub '+str(s),(x,yy,z),(x,yy+s*.014,z),r*.442,'steel','Landing gear',48)
        pts=[(x+r*.591*cos(2*pi*i/96),yy+s*.009,z+r*.591*sin(2*pi*i/96)) for i in range(96)]
        line(name+' wheel rim lip '+str(s),pts,.009,'gear','Landing gear',True)
        cylinder(name+' axle cap '+str(s),(x,yy+s*.017,z),(x,yy+s*.043,z),r*.154,'gear','Landing gear',32)
        for k in range(10):
            a=2*pi*k/10; xx=x+r*.337*cos(a); zz=z+r*.337*sin(a)
            cylinder(name+' hub recess '+str(s)+' '+str(k),(xx,yy+s*.015,zz),(xx,yy+s*.018,zz),r*.053,'dark','Landing gear',12)
            xx=x+r*.20*cos(a); zz=z+r*.20*sin(a)
            cylinder(name+' hub stud '+str(s)+' '+str(k),(xx,yy+s*.030,zz),(xx,yy+s*.038,zz),r*.023,'chrome','Landing gear',8)
        bead=[(x+r*.86*cos(2*pi*i/96),y+s*width*.486,z+r*.86*sin(2*pi*i/96)) for i in range(96)]
        line(name+' sidewall bead '+str(s),bead,.0035,'rubber','Landing gear',True)
    return ob

def gear_v2():
    purge_objects('Landing gear')
    cut(HULL,box('Temporary nose gear bay',(-6.55,0,1.635),(1.43,.655,.69),None,'Landing gear'),'Nose bay opening V2')
    box('Nose gear well ceiling',(-6.55,0,1.974),(1.38,.61,.023),'dark','Landing gear')
    for s in [-1,1]:
        line('Nose bay structural longeron '+str(s),[(-7.21,s*.30,1.70),(-6.75,s*.30,1.81),(-5.84,s*.30,1.82)],.017,'gear','Landing gear')
        p=[(-7.17,s*.331,1.605),(-5.99,s*.331,1.60),(-6.12,s*.415,1.09),(-7.00,s*.415,1.11)]
        plate(('PORT' if s<0 else 'STARBOARD')+' nose gear bay door',p,.026,'skin','Landing gear',normal=(0,s,.16))
        line('Nose door inner rib '+str(s),[(-7.00,s*.323,1.53),(-6.40,s*.366,1.19),(-6.16,s*.323,1.53)],.011,'gear','Landing gear')
    cylinder('Nose gear trunnion',(-6.69,-.21,1.85),(-6.69,.21,1.85),.101,'gear','Landing gear',24)
    cylinder('Nose main oleo',(-6.69,0,1.84),(-6.56,0,.94),.061,'gear','Landing gear',28)
    cylinder('Nose polished piston',(-6.56,0,1.025),(-6.46,0,.47),.039,'chrome','Landing gear',28)
    cylinder('Nose lower fork casting',(-6.475,0,.62),(-6.445,0,.46),.068,'gear','Landing gear',24)
    cylinder('Nose retraction upper brace',(-5.98,0,1.83),(-6.28,0,1.20),.027,'gear','Landing gear',20)
    cylinder('Nose retraction polished rod',(-6.28,0,1.20),(-6.54,0,.79),.019,'chrome','Landing gear',20)
    cylinder('Nose steering actuator',(-6.67,-.09,1.26),(-6.56,.11,1.10),.026,'steel','Landing gear',16)
    line('Nose torque scissor fork',[(-6.58,-.085,.96),(-6.78,-.092,.74),(-6.48,-.091,.56)],.015,'gear','Landing gear')
    cylinder('Nose wheel common axle',(-6.43,-.26,.281),(-6.43,.26,.281),.043,'steel','Landing gear',24)
    for s in [-1,1]:
        cylinder('Nose twin wheel fork '+str(s),(-6.47,s*.11,.55),(-6.43,s*.19,.281),.026,'gear','Landing gear',20)
        tire_v2('Nose landing wheel '+str(s),-6.43,s*.135,.281,.271,.116)
    line('Nose hydraulic flexible hose',[(-6.67,.075,1.75),(-6.67,.11,1.30),(-6.56,.14,.91),(-6.50,.17,.53),(-6.41,.22,.30)],.006,'seal','Landing gear')
    for side,s in [('PORT',-1),('STARBOARD',1)]:
        cut(HULL,box(side+' temporary main well',(2.88,s*1.40,1.54),(2.15,.81,.64),None,'Landing gear'),side+' main well V2')
        box(side+' main bay recessed ceiling',(2.88,s*1.40,1.855),(2.07,.75,.019),'dark','Landing gear')
        for y in [1.03,1.77]:
            line(side+' bay longeron '+str(y),[(1.84,s*y,1.53),(2.74,s*y,1.60),(3.91,s*y,1.56)],.018,'gear','Landing gear')
        for x in [2.06,2.63,3.27,3.73]:
            line(side+' bay internal rib '+str(x),[(x,s*1.03,1.72),(x,s*1.39,1.81),(x,s*1.77,1.69)],.017,'gear','Landing gear')
        a=(2.62,s*1.28,1.79); b=(2.92,s*1.59,.94); c=(3.105,s*1.73,.495)
        cylinder(side+' main gear trunnion',(2.62,s*1.09,1.79),(2.62,s*1.54,1.79),.13,'gear','Landing gear',32)
        cylinder(side+' main oleo outer',a,b,.078,'gear','Landing gear',32)
        cylinder(side+' main oleo chrome piston',(2.88,s*1.55,1.05),c,.051,'chrome','Landing gear',32)
        cylinder(side+' main axle knuckle',(3.06,s*1.69,.65),c,.076,'gear','Landing gear',28)
        cylinder(side+' main wheel axle',c,(3.105,s*1.955,.440),.061,'steel','Landing gear',28)
        cylinder(side+' main drag brace',(1.98,s*1.08,1.75),(2.46,s*1.36,1.20),.035,'gear','Landing gear',20)
        cylinder(side+' lower folding brace',(2.46,s*1.36,1.20),(2.99,s*1.66,.72),.028,'steel','Landing gear',20)
        cylinder(side+' brace knee pin',(2.43,s*1.27,1.23),(2.50,s*1.48,1.18),.055,'gear','Landing gear',16)
        cylinder(side+' retraction hydraulic cylinder',(3.48,s*1.27,1.78),(3.15,s*1.45,1.25),.034,'steel','Landing gear',20)
        cylinder(side+' retraction polished rod',(3.15,s*1.45,1.25),(2.92,s*1.60,.88),.020,'chrome','Landing gear',20)
        for dy in [-.050,.050]:
            line(side+' torque scissor '+str(dy),[(2.96,s*(1.58+dy),.97),(3.19,s*(1.64+dy),.78),(3.07,s*(1.73+dy),.61)],.019,'gear','Landing gear')
        line(side+' brake hose',[(2.65,s*1.38,1.69),(2.86,s*1.52,1.24),(3.00,s*1.69,.77),(3.07,s*1.79,.51)],.007,'seal','Landing gear')
        tire_v2(side+' main landing wheel',3.105,s*1.925,.44,.43,.271)
        # Two shaped doors instead of a single large rectangular hanging board.
        for label,poly in [('forward',[(1.89,s*1.816,1.57),(2.64,s*1.811,1.57),(2.61,s*1.86,1.03),(2.02,s*1.87,1.06)]),
                           ('aft',[(2.70,s*1.813,1.57),(3.84,s*1.796,1.55),(3.67,s*1.844,1.135),(2.91,s*1.853,1.10)])]:
            plate(side+' '+label+' main gear door',poly,.032,'skin','Landing gear',normal=(0,s,.13))
            inner=[(x,y-s*.019,z) for x,y,z in poly]
            mesh(side+' '+label+' door inner face',inner,[(0,1,2,3)],'gear','Landing gear')
            center=sum((Vector(v) for v in inner),Vector())/4
            inset=[tuple(center+(Vector(v)-center)*.78) for v in inner]
            line(side+' '+label+' door structural inset',inset,.008,'steel','Landing gear',True)
        for x in [2.17,3.22]:
            cylinder(side+' gear door actuator '+str(x),(x,s*1.63,1.69),(x+.10,s*1.81,1.29),.018,'steel','Landing gear',16)

def optimize_mechanics():
    engines_v2()
    gear_v2()
    bpy.context.view_layer.update()
    print('V2 scalloped nozzle petals, 64 turbine vanes, modeled tire grooves and articulated gear rebuilt:',len(SCN.objects),'objects')

def body_line(name,coords,upper=True,radius=.0033,mat='seam',close=False):
    path=[]
    segs=list(zip(coords[:-1],coords[1:]))
    if close: segs.append((coords[-1],coords[0]))
    for a,b in segs:
        steps=max(3,int(abs(b[0]-a[0])*12))
        for j in range(steps):
            t=j/steps
            x=a[0]*(1-t)+b[0]*t; f=a[1]*(1-t)+b[1]*t
            path.append(hull_surface(x,f,upper,.0018))
    if not close: path.append(hull_surface(*coords[-1],upper,.0018))
    return line(name,path,radius,mat,'Surface details',close)

def project_points(ob,points,normal,lift=.002):
    bpy.context.view_layer.update()
    eo=ob.evaluated_get(bpy.context.evaluated_depsgraph_get())
    inv=ob.matrix_world.inverted(); n=Vector(normal).normalized(); output=[]
    direct=(inv.to_3x3()@(-n)).normalized()
    for p in points:
        start=inv@(Vector(p)+n*.65)
        hit,loc,nrm,index=eo.ray_cast(start,direct,distance=1.5)
        output.append(tuple(ob.matrix_world@loc+n*lift) if hit else p)
    return output

def attach_border(control,curve):
    world=curve.matrix_world.copy()
    curve.parent=control
    curve.matrix_world=world

def panels_v2():
    # Finer seams follow the curved skin; only selected joints carry a wider RAM strip.
    body_line('Radome upper dielectric joint',[(-8.34,f) for f in TOP_F],True,.0055)
    body_line('Radome lower dielectric joint',[(-8.34,f) for f in reversed(TOP_F)],False,.0055)
    for side,s in [('PORT',-1),('STARBOARD',1)]:
        body_line(side+' nose sharp chine',[(x,s*.945) for x in [-9.90,-9.30,-8.55,-7.90,-7.12,-6.30]],True,.003)
        access=[(-7.76,s*.69),(-7.14,s*.69),(-7.02,s*.79),(-7.12,s*.91),(-7.68,s*.91),(-7.85,s*.81)]
        body_line(side+' nose service hatch',access,True,.0035,close=True)
        body_line(side+' refuelling hatch',[(-6.14,s*.53),(-5.61,s*.52),(-5.49,s*.66),(-5.61,s*.76),(-6.07,s*.75),(-6.19,s*.63)],True,.0033,close=True)
        body_line(side+' forward shoulder joint',[(x,s*.54) for x in [-4.74,-4.3,-3.75,-3.25,-2.35,-1.65]],True,.0035)
        for label,poly in [
                ('forward dorsal panel',[(-3.74,s*.09),(-2.37,s*.09),(-2.21,s*.18),(-2.32,s*.35),(-3.59,s*.35),(-3.82,s*.25)]),
                ('central dorsal panel',[(-1.42,s*.10),(.03,s*.10),(.18,s*.20),(.04,s*.37),(-1.27,s*.37),(-1.52,s*.25)]),
                ('aft dorsal panel',[(.66,s*.11),(2.14,s*.11),(2.32,s*.26),(2.17,s*.38),(.83,s*.38),(.61,s*.26)])]:
            body_line(side+' '+label,poly,True,.0035,close=True)
        for x in [-4.33,-1.91,.39,2.53,4.75,6.28]:
            body_line(side+' transverse stepped seam '+str(x),[(x,s*.015),(x-.04,s*.19),(x-.13,s*.22),(x-.13,s*.38),(x-.21,s*.48)],True,.0028)
        for x,f in [(-7.67,.74),(-7.25,.75),(-7.33,.875),(-6.05,.59),(-5.69,.65)]:
            p=Vector(hull_surface(x,s*f,True,.003))
            cylinder(side+' flush hatch fastener '+str(x),tuple(p-Vector((0,0,.001))),tuple(p+Vector((0,0,.0014))),.0085,'edge','Surface details',8)
        wing=SCN.objects[V2_PREFIX+side+' main delta wing']
        le=[wing_pt(y,.019,s,.0015) for y in [1.5,1.85,2.4,3.05,3.72,3.84,4.5,5.2,5.72,6.18,6.463]]
        line(side+' wing narrow leading edge coating',le,.010,'edge')
        for part,ya,yb,cc in [('Inboard flaperon',1.87,3.70,.805),('Outboard aileron',3.86,6.16,.776)]:
            ctrl=SCN.objects[V2_PREFIX+side+' '+part]
            ylist=[ya+(yb-ya)*i/14 for i in range(15)]
            pts=[wing_pt(y,cc,s,.0015) for y in ylist]
            pts += [wing_pt(yb,c,s,.0015) for c in [cc+.04,.94,.998]]
            pts += [wing_pt(y,.998,s,.0015) for y in reversed(ylist)]
            pts += [wing_pt(ya,c,s,.0015) for c in [.94,cc+.04]]
            border=line(side+' '+part+' fine perimeter',pts,.0037,'seam',close=True)
            attach_border(ctrl,border)
        for y in [2.34,4.49,5.71]:
            cs=[.023,.07,.20,.4,.58,.70,.767]
            line(side+' swept wing panel break '+str(y),[wing_pt(y,c,s,.0018) for c in cs],.0030)
        line(side+' wing spar outline',[wing_pt(y,.31,s,.0015) for y in [1.83,2.4,3.05,3.72,4.5,5.2,5.72,6.32]],.0027)
        pts=[wing_pt(y,c,s,.0018) for y,c in [(4.84,.245),(5.36,.255),(5.43,.315),(5.31,.393),(4.89,.384),(4.79,.312)]]
        line(side+' clipped wing service hatch',pts,.0032,close=True)
        pos=wing_pt(6.463,.77,s,.009)
        cylinder(side+' wingtip navigation lens',(pos[0]-.079,pos[1],pos[2]),(pos[0]+.079,pos[1],pos[2]),.028,'nav_red' if s<0 else 'nav_green','Surface details',20)
        can=SCN.objects[V2_PREFIX+side+' all moving canard']
        p=[(-5.03,s*1.52,2.60),(-3.91,s*3.24,2.52),(-3.30,s*3.24,2.52),(-3.13,s*1.55,2.60)]
        border=line(side+' canard inset coating',project_points(can,p,(0,0,1)),.0035,'seam',close=True)
        attach_border(can,border)
        fin=SCN.objects[V2_PREFIX+side+' outward canted vertical tail']
        angle=radians(26.5); normal=(0,s*cos(angle),-sin(angle))
        def fp(t,c):
            z=2.41+2.077*t; le=4.89+2.32*t; te=8.48+.09*t
            return (le*(1-c)+te*c,s*(1.58+.21*c+(z-2.41)*tan(angle)),z)
        pts=[fp(t,.79) for t in [.06,.3,.55,.78,.94]]+[fp(.94,.965),fp(.06,.97)]
        line(side+' vertical tail rudder joint',project_points(fin,pts,normal),.0042,'seam',close=True)
        pts=[fp(.848,c) for c in [.032,.25,.50,.75,.79]]
        line(side+' vertical tail clipped cap joint',project_points(fin,pts,normal),.0055,'edge')
        # Belly bay outline and clipped corner doors follow the lower compound skin.
        body_line(side+' lower side bay seam',[(-4.13,s*.60),(-1.51,s*.60),(-1.27,s*.71),(-1.47,s*.86),(-3.94,s*.86),(-4.24,s*.74)],False,.004,close=True)
        # Dorsal ventilation and engine shoulder maintenance bands.
        for k in range(8):
            x=3.34+.056*k
            pts=[hull_surface(x,s*f,True,.0035) for f in [.31,.44]]
            line(side+' shallow dorsal vent %02d'%k,pts,.007,'dark')
        for x,r,ez in [(5.5,.79,.79),(6.6,.745,.855),(7.72,.701,.918),(8.6,.663,.97)]:
            pts=[(x,s*.845+r*cos(a),2.025+ez*r*sin(a)+.0015) for a in [pi*.19+j*pi*.62/40 for j in range(41)]]
            line(side+' engine fairing band '+str(x),pts,.0035,'seam')
        for zshift in [.0,.015]:
            body_line(side+' boom root longitudinal joint '+str(zshift),[(x,s*.86) for x in [4.95,5.6,6.2]],True,.0028)
    belly=[(-3.04,-.345),(-2.82,-.47),(-2.62,-.425),(-2.42,-.47),
           (3.85,-.47),(4.08,-.32),(3.92,-.22),(4.13,0),(3.92,.22),(4.08,.32),
           (3.85,.47),(-2.42,.47),(-2.62,.425),(-2.82,.47),(-3.04,.345)]
    body_line('Main belly bay sawtooth door perimeter',belly,False,.005,close=True)
    body_line('Main belly bay center hinge',[(-2.9,0),(3.95,0)],False,.0038)
    # Optical chin fairing merges into the fuller nose underside.
    p=[(-7.95,-.175,1.70),(-7.95,.175,1.70),(-7.51,.25,1.405),
       (-7.13,.195,1.565),(-7.13,-.195,1.565),(-7.51,-.25,1.405),(-7.50,0,1.73)]
    mesh('Blended faceted chin sensor housing',p,[(0,1,2,5),(2,3,4,5),(0,5,6),(1,6,2),(3,6,4),(0,6,1),(3,2,6),(4,6,5)],'edge','Surface details')
    glass=[(-7.936,-.14,1.687),(-7.936,.14,1.687),(-7.58,.194,1.448),(-7.58,-.194,1.448)]
    mesh('Chin sensor slanted optical pane',glass,[(0,1,2,3)],'sensor','Surface details')
    # A small flush dorsal fairing, deliberately subordinate to the silhouette.
    z=profile(.85)[1]
    plate('Low profile dorsal antenna',[(.67,-.025,z),(.84,-.025,z+.128),(1.20,-.025,z+.075),(1.23,-.025,z)],.033,'edge','Surface details',normal=(0,1,0))

def calibrate_and_save():
    bpy.context.view_layer.update()
    ROOT.scale=(1,1,1)
    ROOT.location=(0,0,0)
    bpy.context.view_layer.update()
    parts=[o for o in SCN.objects if o.type=='MESH' and o.parent==ROOT]
    coords=[o.matrix_world@Vector(p) for o in parts for p in o.bound_box]
    mn=Vector([min(p[i] for p in coords) for i in range(3)])
    mx=Vector([max(p[i] for p in coords) for i in range(3)])
    span=mx-mn
    ROOT.scale=tuple(TARGET[i]/span[i] for i in range(3))
    ROOT.location.z=-mn.z*ROOT.scale.z
    ROOT['revision']='V2 visual refinement from supplied 2026-10-03 reference sheet'
    ROOT['reference_dimensions_m']=TARGET
    ROOT['vertical_tail_cant_deg']=26.5
    ROOT['dimension_status']='Visual target from annotated illustration; not engineering dimensions'
    ROOT['changes']='Compound nose/canopy; blended wing root; thick independent controls; DSI ramp; outward canted fins; open serrated nozzles with vanes; grooved tires; gear wells; fine seams'
    # Store the reference beside the two packed originals.
    ref=r'C:\Users\15077\AppData\Local\Temp\codex-clipboard-57c07f9d-4ca3-4cc7-ba72-c339127b6391.png'
    if os.path.isfile(ref) and not SCN.objects.get('J20 | Packed optimization reference'):
        img=bpy.data.images.load(ref,check_existing=False)
        img.name='J20 | V2 optimization reference'; img.pack()
        ob=bpy.data.objects.new('J20 | Packed optimization reference',None)
        C['References'].objects.link(ob); enum_set(ob,'empty_display_type','IMAGE'); ob.data=img
        ob.empty_display_size=23; ob.hide_render=True; ob.hide_set(True)
    positions={
        '01 FRONT THREE QUARTER':((-23.8,-27.0,12.6),(-.3,0,1.9),55),
        '02 REAR THREE QUARTER':((22.2,-24.2,11.5),(1.0,0,1.95),55),
        '03 TOP ORTHOGRAPHIC':((0,0,36),(0,0,0),50),
        '04 PORT SIDE ORTHOGRAPHIC':((0,-36,2.3),(0,0,2.3),50),
        '05 FRONT ORTHOGRAPHIC':((-36,0,2.25),(0,0,2.25),50),
        '06 REAR ORTHOGRAPHIC':((36,0,2.25),(0,0,2.25),50)
    }
    for name,(eye,target,lens) in positions.items():
        cam=SCN.objects[V2_PREFIX+'Camera '+name]
        cam.location=eye; cam.rotation_euler=(Vector(target)-Vector(eye)).to_track_quat('-Z','Y').to_euler(); cam.data.lens=lens
        if 'TOP' in name:
            cam.rotation_euler.z=pi/2; cam.data.ortho_scale=23.5
        elif 'SIDE' in name: cam.data.ortho_scale=23.5
        elif 'ORTHOGRAPHIC' in name: cam.data.ortho_scale=15.3
    SCN.camera=SCN.objects[V2_PREFIX+'Camera 01 FRONT THREE QUARTER']
    SCN.render.resolution_x=1600; SCN.render.resolution_y=1000
    SCN.cycles.samples=64; SCN.cycles.use_denoising=True
    SCN.view_settings.exposure=.20
    bg=next(n for n in SCN.world.node_tree.nodes if n.type=='BACKGROUND')
    bg.inputs[0].default_value=(.16,.21,.28,1); bg.inputs[1].default_value=.43
    lights={'Large soft key':2800,'Broad overhead':3600,'Tail rim':2400,'Nose soft fill':1500}
    for name,energy in lights.items(): SCN.objects[V2_PREFIX+name].data.energy=energy
    if not SCN.objects.get(V2_PREFIX+'Rear turbine soft fill'):
        light('Rear turbine soft fill',(17,-4,5.5),(8.8,0,2),480,7,(.80,.87,1))
    for ob in C['Studio'].objects:
        if ob.type!='CAMERA': ob.hide_set(True)
    SCN.render.filepath=os.path.join(V2_OUT,'J20_优化_前侧.png')
    # Modeling viewport opens at the front, with the complete aircraft framed clearly.
    eye=Vector((-24,-27,15)); target=Vector((-.4,0,1.9)); rotation=(eye-target).to_track_quat('Z','Y')
    for area in bpy.context.screen.areas:
        if area.type=='VIEW_3D':
            sp=area.spaces.active
            enum_set(sp.shading,'type','MATERIAL'); sp.overlay.show_overlays=False
            enum_set(sp.region_3d,'view_perspective','PERSP')
            sp.region_3d.view_location=target; sp.region_3d.view_rotation=rotation
            sp.region_3d.view_distance=22; sp.lens=50
    readme=bpy.data.texts.get('J20_README_模型说明.txt') or bpy.data.texts.new('J20_README_模型说明.txt')
    readme.clear()
    readme.write('歼-20优化版 V2\n\n根据第三张参考图调整外观。目标外接尺寸约21.2×13.0×4.5米，以图中标注为视觉比例目标，未使用工程图校准。\n\n主要改进：更饱满且连续的机头曲面；贴合机身的双曲面座舱和可见内饰；连续翼根过渡；具有厚度的独立襟副翼；鸭翼紧凑枢轴和根部整流罩；凹入DSI进气道与压缩鼓包；26.5度外倾双垂尾及切角翼尖；有锯齿边缘、深度内壁、64片可见叶片的双喷口；腹部舱门折线；起落架液压杆、折叠支撑、内部舱口骨架和建模胎纹；细化灰蓝色迷彩与蒙皮分缝。\n\n机头-X，翼展Y，Z朝上。按部件分组。襟副翼和鸭翼的对象原点位于转轴附近，分离蒙皮边框跟随控制网格；未配置骨骼或飞行动画。\n\n原始设计图和优化参考图均已打包在References集合。Studio灯具和地面在建模视口隐藏，参与渲染。相机01前侧、02后侧、03俯视、04侧视、05正视、06后视。\n')
    bpy.context.view_layer.update()
    # Use evaluated bounds for the final saved asset, including edge modifiers.
    dg=bpy.context.evaluated_depsgraph_get()
    pts=[o.matrix_world@Vector(p) for o in parts for p in o.evaluated_get(dg).bound_box]
    actual=[max(p[i] for p in pts)-min(p[i] for p in pts) for i in range(3)]
    summary={'file':V2_PATH,'objects':len(SCN.objects),'target_dimensions_m':TARGET,'evaluated_dimensions_m':[round(a,4) for a in actual],
             'vertical_tail_cant_deg':26.5,'mesh_vertices':sum(len(o.data.vertices) for o in SCN.objects if o.type=='MESH'),
             'separate_controls':6,'packed_references':len(C['References'].objects)}
    with open(os.path.join(V2_OUT,'J20_优化记录.json'),'w',encoding='utf-8') as f: json.dump(summary,f,ensure_ascii=False,indent=2)
    bpy.ops.wm.save_as_mainfile(filepath=V2_PATH,compress=True)
    print(json.dumps(summary,ensure_ascii=False))

def finalize_v2():
    panels_v2()
    calibrate_and_save()
