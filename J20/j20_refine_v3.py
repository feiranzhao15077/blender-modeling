"""V3 exterior corrections for the existing, editable J20 scene.

Run in J20_BUILDER's namespace through the live Blender MCP. User-supplied
illustrations guide appearance, rather than supplying certified geometry.
Stages preserve detailed exhaust hardware and undercarriage from V2.
"""
from math import copysign, atan2, exp

V3_PATH=os.path.join(OUT,'J20_精修版_V3.blend')
V3_PROFILES=[
    (-11.15,.0025,2.153,2.147),(-10.98,.059,2.191,2.105),
    (-10.64,.169,2.277,2.034),(-10.15,.320,2.384,1.940),
    (-9.56,.478,2.503,1.842),(-8.92,.630,2.600,1.735),
    (-8.32,.790,2.654,1.665),(-7.70,.875,2.676,1.626),
    (-6.80,1.000,2.680,1.590),(-5.95,1.105,2.675,1.560),
    (-5.07,1.290,2.650,1.540),(-4.25,1.460,2.600,1.500),
    (-3.25,1.660,2.575,1.470),(-1.85,1.850,2.535,1.450),
    (-.45,1.990,2.505,1.425),(1.10,2.060,2.485,1.410),
    (2.65,2.050,2.475,1.400),(4.25,1.980,2.465,1.420),
    (5.62,1.890,2.465,1.470),(7.05,1.800,2.445,1.530),
    (8.33,1.700,2.415,1.600),(9.12,1.470,2.325,1.720)
]
V3_CP=[(-7.95,.013,.006),(-7.71,.245,.175),(-7.25,.424,.357),
       (-6.70,.521,.468),(-6.08,.505,.431),(-5.54,.423,.273),
       (-5.07,.272,.113),(-4.78,.014,.006)]
V3_TOP=[-1,-.985,-.96,-.93,-.89,-.82,-.72,-.60,-.46,-.30,-.15,
        0,.15,.30,.46,.60,.72,.82,.89,.93,.96,.985,1]
V3_BOT=[1,.985,.94,.83,.66,.46,.23,0,-.23,-.46,-.66,-.83,-.94,-.985,-1]


def crease_and_subdivide(ob,level=1,render=2,feature='angle'):
    """Keep the artist's quad cage; only controlled sharp features are creased."""
    bm=bmesh.new(); bm.from_mesh(ob.data)
    bmesh.ops.remove_doubles(bm,verts=list(bm.verts),dist=.000015)
    bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
    layer=bm.edges.layers.float.get('crease_edge') or bm.edges.layers.float.new('crease_edge')
    for edge in bm.edges:
        if feature=='hull':
            a,b=edge.verts[0].co,edge.verts[1].co
            fa=abs(a.y)/max(profile(a.x)[0],.0001)
            fb=abs(b.y)/max(profile(b.x)[0],.0001)
            if abs(a.x-b.x)>.0001 and fa>.998 and fb>.998:
                edge[layer]=.83 if (a.z+b.z)/2>(profile(a.x)[1]+profile(a.x)[2])/2 else .52
        else:
            if edge.is_boundary: edge[layer]=1
            elif len(edge.link_faces)==2 and edge.calc_face_angle(0)>radians(30):
                edge[layer]=1
    bm.to_mesh(ob.data); bm.free(); ob.data.update()
    mod=ob.modifiers.new('Editable Catmull-Clark / controlled hard edges','SUBSURF')
    enum_set(mod,'subdivision_type','CATMULL_CLARK')
    mod.levels=level; mod.render_levels=render
    mod.show_in_editmode=True; mod.show_on_cage=True
    ob['workflow']='Unapplied subdivision; support loops and crease_edge attributes'
    return mod


def keep_boolean(ob,cutter,label):
    group=C['Construction']
    for col in list(cutter.users_collection): col.objects.unlink(cutter)
    group.objects.link(cutter)
    cutter.hide_render=True; cutter.hide_set(True)
    enum_set(cutter,'display_type','WIRE')
    cutter['purpose']='Editable boolean cutter, evaluated after subdivision'
    mod=ob.modifiers.new(label,'BOOLEAN')
    enum_set(mod,'operation','DIFFERENCE'); enum_set(mod,'solver','EXACT')
    mod.object=cutter
    return mod


def hull_surface_v3(x,f,upper=True,lift=0):
    w,t,b=profile(x); r=min(abs(f),1); mid=(t+b)/2
    k=min(1,(t-b)/.9)
    if upper:
        if r<=.72: z=t-.125*k*(r/.72)**2
        elif r<=.93:
            u=(r-.72)/.21; z=t-.125*k-.145*k*u
        else:
            u=(r-.93)/.07; z=(t-.270*k)*(1-u)+(mid+.125*k)*u
    else:
        if r<=.70: z=b+.032*k*(r/.70)**3
        else:
            u=(r-.70)/.30; z=(b+.032*k)*(1-u)+(mid-.090*k)*u
    return (x,f*w,z+(lift if upper else -lift))


def setup_v3():
    global PROFILES,CP,TOP_F,BOT_F,hull_surface
    bpy.ops.wm.save_as_mainfile(filepath=V3_PATH,compress=True)
    PROFILES=V3_PROFILES; CP=V3_CP; TOP_F=V3_TOP; BOT_F=V3_BOT
    hull_surface=hull_surface_v3
    ROOT.scale=(1,1,1); ROOT.location=(0,0,0)
    if 'Construction' not in C: collection('Construction')
    else: purge_objects('Construction')
    SCN.name='J20 | V3 refined exterior'
    purge_objects('Surface details')
    print('V3 setup: prior file retained; native save at',V3_PATH)


def hull_v3():
    global HULL
    remove_named('Chined blended fuselage')
    xs=[]
    for a,b in zip(PROFILES[:-1],PROFILES[1:]):
        xs += [a[0]+(b[0]-a[0])*i/4 for i in range(4)]
    xs.append(PROFILES[-1][0])
    HULL=loft('Chined blended fuselage',[hull_ring(x) for x in xs])
    HULL.data.materials.append(M['radome']); HULL.data.materials.append(M['radome_side'])
    for face in HULL.data.polygons:
        p=sum((HULL.data.vertices[i].co for i in face.vertices),Vector())/len(face.vertices)
        if p.x<-8.32: face.material_index=2 if abs(p.y)>profile(p.x)[0]*.72 else 1
    crease_and_subdivide(HULL,1,2,'hull')
    footprint=[(x,w*.958) for x,w,h in CP]+[(x,-w*.958) for x,w,h in reversed(CP)]
    cutter=loft('CUT / compound cockpit', [[(x,y,z) for x,y in footprint] for z in [2.10,3.8]],None,'Construction')
    keep_boolean(HULL,cutter,'Cockpit opening / editable')
    keep_boolean(HULL,box('CUT / nose undercarriage',(-6.55,0,1.635),(1.43,.655,.69),None,'Construction'),'Nose well / editable')
    for side,s in [('PORT',-1),('STARBOARD',1)]:
        keep_boolean(HULL,box('CUT / '+side+' main undercarriage',(2.88,s*1.40,1.54),(2.15,.81,.64),None,'Construction'),side+' main well / editable')
        keep_boolean(HULL,cylinder('CUT / '+side+' exhaust',(8.3,s*.845,2.025),(9.30,s*.845,2.025),.575,None,'Construction',64),side+' exhaust aperture / editable')
    HULL['revision']='V3 longer nose, sharp creased chines, flattened belly and dorsal aft deck'


def wing_bounds_v3(y):
    le,te=interp_table(y,WPLAN)
    u=(y-1.05)/(6.465-1.05)
    return le,te,2.285-.030*u,.082-.070*u


def wing_pt_v3(y,c,sgn=1,lift=0,upper=True):
    le,te,z,h=wing_bounds(y); x=le+(te-le)*c
    hh=sin(pi*c)**.82*h
    if upper:
        flat=z+hh; w=profile(x)[0]; anchor=min(1.28,w*.60)
        if y<=anchor: zz=hull_surface(x,y/w)[2]+.001
        else:
            root=hull_surface(x,anchor/w)[2]
            u=max(0,min(1,(y-anchor)/(2.90-anchor)))
            t=u*u*(3-2*u)
            zz=(root-.065*(y-anchor))*(1-t)+flat*t
    else: zz=z-.58*hh
    return (x,sgn*y,zz+lift)


def canard_pt(y,c,s=1,upper=True):
    u=(y-1.11)/(3.84-1.11)
    le=-5.65+2.10*u; te=-2.64-.27*u
    base=2.425-.032*u
    h=(.075-.055*u)*sin(pi*c)**.82
    return (le+(te-le)*c,s*y,base+(h if upper else -.55*h))


def root_fairing_v3(side,s):
    us=[0,.018,.055,.14,.28,.45,.62,.78,.90,.96,.985,1]
    vs=[0,.018,.065,.18,.38,.62,.82,.94,.982,1]
    vertices=[]; lower=[]
    for u in us:
        x=-5.04+1.98*u; w=profile(x)[0]
        anchor=w*.65; extent=w*.91+.255*sin(pi*u)**.85
        fade=sin(pi*u)**.55
        cu=(max(extent,1.11)-1.11)/(3.84-1.11)
        le=-5.65+2.10*cu; te=-2.64-.27*cu
        chord=max(0,min(1,(x-le)/(te-le)))
        airfoil=canard_pt(max(extent,1.11),chord,s)[2]-.005
        body=hull_surface(x,min(1,extent/w))[2]-.012
        outer_z=body*(1-fade)+airfoil*fade
        inner_z=hull_surface(x,.65)[2]-.010
        for v in vs:
            y=anchor*(1-v)+extent*v; t=v*v*(3-2*v)
            z=inner_z*(1-t)+outer_z*t+.012*sin(pi*u)*sin(pi*v)
            vertices.append((x,s*y,z))
            if y<w*.98: bottom=hull_surface(x,y/w)[2]-.035
            else: bottom=canard_pt(max(y,1.11),chord,s,False)[2]-.006
            lower.append((x,s*y,min(z-.007,bottom)))
    faces=[]; n=len(vs)
    count=len(vertices); vertices+=lower
    for j in range(len(us)-1):
        for k in range(n-1):
            a=j*n+k; q=(a,a+1,a+n+1,a+n)
            faces += [q,tuple(count+i for i in reversed(q))]
    border=list(range(n))+[j*n+n-1 for j in range(1,len(us))]+list(reversed(range((len(us)-1)*n,(len(us)-1)*n+n-1)))+[j*n for j in reversed(range(1,len(us)-1))]
    for a,b in zip(border,border[1:]+border[:1]): faces.append((a,count+a,count+b,b))
    ob=mesh(side+' blended canard root fairing',vertices,faces,'skin','Wings & control surfaces',True)
    crease_and_subdivide(ob)
    ob['revision']='Compact closed pivot fillet, with both longitudinal ends buried into the body skin'


def fin_v3(side,s):
    ts=[0,.016,.06,.20,.43,.66,.84,.94,.985,1]
    cs=[0,.018,.07,.23,.5,.77,.93,.982,1]
    n=len(ts)*len(cs); vertices=[]; angle=radians(26.5)
    normal=Vector((0,s*cos(angle),-sin(angle)))
    for outer in [1,-1]:
        for t in ts:
            z=2.405+1.995*t; le=4.97+2.32*t; te=8.62+.17*t
            for c in cs:
                x=le+(te-le)*c
                p=Vector((x,s*(1.60+.20*c+(z-2.405)*tan(angle)),z))
                thick=(.054-.033*t)*sin(pi*c)**.75+.004
                vertices.append(tuple(p+normal*thick*outer))
    faces=[]; nc=len(cs); nt=len(ts)
    for j in range(nt-1):
        for k in range(nc-1):
            a=j*nc+k; q=(a,a+1,a+nc+1,a+nc)
            faces.extend([q,tuple(n+i for i in reversed(q))])
    border=list(range(nc))+[j*nc+nc-1 for j in range(1,nt)]+list(reversed(range((nt-1)*nc,(nt-1)*nc+nc-1)))+[j*nc for j in reversed(range(1,nt-1))]
    for a,b in zip(border,border[1:]+border[:1]): faces.append((a,n+a,n+b,b))
    ob=mesh(side+' outward canted vertical tail',vertices,faces,'skin','Wings & control surfaces',True)
    crease_and_subdivide(ob); ob['cant_degrees']=26.5
    ob['revision']='Swept clipped stabilizer; quad cage and thin diamond section'


def wings_v3():
    global wing_bounds,wing_pt
    wing_bounds=wing_bounds_v3; wing_pt=wing_pt_v3
    wings_v2()
    for side,s in [('PORT',-1),('STARBOARD',1)]:
        for label in ['main delta wing','Inboard flaperon','Outboard aileron']:
            crease_and_subdivide(SCN.objects[V2_PREFIX+side+' '+label])
        for label in ['all moving canard','canard compact pivot','blended canard root fairing','outward canted vertical tail']:
            remove_named(side+' '+label)
        ys=[1.11,1.15,1.33,1.70,2.22,2.86,3.52,3.80,3.84]
        cs=[0,.014,.05,.17,.37,.62,.84,.96,.988,1]
        ob=airfoil_grid(side+' all moving canard',ys,cs,s,surface_fn=lambda y,c,upper:canard_pt(y,c,s,upper))
        crease_and_subdivide(ob); set_pivot(ob,(-4.1,s*1.18,2.425))
        ob['control_surface']='Enlarged swept canard with an editable local pivot'
        cylinder(side+' canard compact pivot',(-4.1,s*1.12,2.425),(-4.1,s*1.40,2.425),.062,'steel','Wings & control surfaces',24)
        root_fairing_v3(side,s); fin_v3(side,s)


def cockpit_v3():
    cockpit_v2()
    # Lower the internal hardware together with the low-profile canopy.
    for ob in C['Cockpit'].objects:
        if not any(t in ob.name for t in ['canopy','Canopy','Windshield','Aft canopy']): ob.location.z-=.13
    glass=SCN.objects[V2_PREFIX+'Compound curved canopy glass']
    solid=next(m for m in glass.modifiers if m.type=='SOLIDIFY')
    solid.thickness=.012
    mod=crease_and_subdivide(glass,1,2)
    # Subdivision must shape the open shell before its thickness is added.
    index=list(glass.modifiers).index(mod); glass.modifiers.move(index,0)
    glass['revision']='V3 lowered compound canopy, dark smoke tint, continuous skin boundary'
    bs=next(n for n in M['glass'].node_tree.nodes if n.type=='BSDF_PRINCIPLED')
    bs.inputs[0].default_value=(.15,.205,.215,1)
    bs.inputs[1].default_value=.07; bs.inputs[2].default_value=.13
    bs.inputs[3].default_value=1.46; bs.inputs[19].default_value=.83
    bs.inputs[20].default_value=.23; bs.inputs[21].default_value=.085
    bs.inputs[30].default_value=180; bs.inputs[31].default_value=1.34
    M['glass'].diffuse_color=(.055,.085,.095,1)
    # HUD remains a much clearer separate glass material.
    if 'hud_clear' not in M: material('hud_clear','HUD clear pale green',(.52,.68,.63),0,.08,.97)
    SCN.objects[V2_PREFIX+'HUD combiner glass'].data.materials[0]=M['hud_clear']


def clip_quad(poly,fraction=.035):
    points=[]
    for i,p in enumerate(poly):
        p=Vector(p); previous=Vector(poly[i-1]); nxt=Vector(poly[(i+1)%4])
        points += [tuple(p+(previous-p)*fraction),tuple(p+(nxt-p)*fraction)]
    return points


def sample_loop(poly):
    points=[]
    for a,b in zip(poly,poly[1:]+poly[:1]):
        for t in [0,.1,.32,.68,.90]:
            points.append(tuple(Vector(a)*(1-t)+Vector(b)*t))
    return points


def inlet_front(s):
    return [(-4.83,s*1.075,2.485),(-4.28,s*2.085,2.405),
            (-3.96,s*1.825,1.525),(-4.47,s*1.365,1.535)]


def side_y_at_z(x,z):
    top=[Vector(hull_surface(x,f)) for f in [j/60 for j in range(61)]]
    bottom=[Vector(hull_surface(x,f,False)) for f in [j/60 for j in reversed(range(61))]]
    path=top+bottom
    candidates=[]
    for a,b in zip(path[:-1],path[1:]):
        if min(a.z,b.z)<=z<=max(a.z,b.z) and abs(b.z-a.z)>.00001:
            t=(z-a.z)/(b.z-a.z); candidates.append(a.y+(b.y-a.y)*t)
    return max(candidates) if candidates else profile(x)[0]*.45


def bump_v3(side,s):
    us=[0,.01,.04,.10,.18,.28,.4,.52,.64,.75,.84,.91,.96,.99,1]
    vs=[0,.015,.06,.14,.26,.40,.55,.70,.83,.93,.985,1]
    verts=[]
    for u in us:
        x=-5.75+3.55*u; w,t,b=profile(x)
        for v in vs:
            z=(b+.09)*(1-v)+(t-.07)*v
            bump=.235*(sin(pi*u)**1.9)*(sin(pi*v)**1.4)*(.55+.60*v)
            y=side_y_at_z(x,z)-.009+bump
            verts.append((x,s*y,z))
    n=len(vs); faces=[]
    for j in range(len(us)-1):
        for k in range(n-1):
            a=j*n+k; faces.append((a,a+1,a+n+1,a+n))
    ob=mesh(side+' smooth diverterless inlet bump',verts,faces,'skin','Intakes',True)
    crease_and_subdivide(ob,1,2)
    solid=ob.modifiers.new('Continuous bump skin','SOLIDIFY'); solid.thickness=.012
    ob['revision']='Actual compound curved DSI compression bump; no splitter or center cone'


def intakes_v3():
    purge_objects('Intakes')
    for side,s in [('PORT',-1),('STARBOARD',1)]:
        front=inlet_front(s); center=sum((Vector(p) for p in front),Vector())/4
        outer=[tuple(center+(Vector(p)-center)*1.08) for p in front]
        # A long swept, curved shell collapses into the fuselage, never an attached cuboid.
        specifications=[
            (0,outer),(.06,outer),(.22,[(x+.22,y+s*.015,z) for x,y,z in outer]),
            (1,[(-3.50,s*1.13,2.52),(-3.00,s*2.18,2.39),(-2.77,s*1.98,1.49),(-3.19,s*1.39,1.49)]),
            (2,[(-2.02,s*1.31,2.49),(-1.77,s*2.16,2.35),(-1.62,s*1.96,1.50),(-1.82,s*1.39,1.48)]),
            (3,[(-.90,s*1.36,2.38),(-.77,s*2.04,2.25),(-.61,s*1.84,1.57),(-.83,s*1.35,1.54)]),
            (4,[(.37,s*1.28,2.18),(.37,s*1.80,2.10),(.37,s*1.69,1.64),(.37,s*1.27,1.64)]),
            (5,[(.42,s*1.28,2.18),(.42,s*1.80,2.10),(.42,s*1.69,1.64),(.42,s*1.27,1.64)])]
        # The first support loop is displaced independently of the logical station label.
        specifications[1]=(.06,[(x+.055,y,z) for x,y,z in outer])
        loops=[sample_loop(clip_quad(poly)) for label,poly in specifications]
        shell=loft(side+' blended swept inlet cowl',loops,'skin','Intakes',False,True)
        crease_and_subdivide(shell,1,2)
        solid=shell.modifiers.new('Thin structural intake skin','SOLIDIFY'); solid.thickness=.014
        # Curved throat and a softly rounded thin lip retain the angled polygonal opening.
        front_loop=sample_loop(clip_quad(front))
        liploops=[loops[0],[(x-.018,y,z) for x,y,z in loops[0]],
                  [(x-.018,y,z) for x,y,z in front_loop],front_loop,
                  [(x+.055,y,z) for x,y,z in front_loop]]
        lip=loft(side+' sharp swept inlet lip',liploops,'edge','Intakes',False,True)
        crease_and_subdivide(lip,1,2)
        throat_quad=[(-2.30,s*1.51,2.28),(-2.05,s*2.04,2.28),
                     (-1.87,s*1.87,1.63),(-2.08,s*1.48,1.62)]
        back_quad=[(-.72,s*1.59,2.20),(-.65,s*1.96,2.16),
                   (-.59,s*1.86,1.71),(-.65,s*1.57,1.70)]
        mid=sample_loop(clip_quad(throat_quad))
        back=sample_loop(clip_quad(back_quad))
        ductloops=[[(x+.045,y,z) for x,y,z in front_loop],[(x+.095,y,z) for x,y,z in front_loop]]
        ductloops+=[[tuple(Vector(a)*(1-t)+Vector(b)*t) for a,b in zip(front_loop,mid)] for t in [.2,.5,.8]]
        ductloops += [mid,back]
        duct=loft(side+' deep curved inlet lining',ductloops,'dark','Intakes',False,True)
        crease_and_subdivide(duct,1,2)
        mesh(side+' inlet obscured compressor shadow',back,[tuple(range(len(back)))],'dark','Intakes')
        cutterloops=[[(x-.11,y,z) for x,y,z in front_loop],mid,[(x+.14,y,z) for x,y,z in back]]
        keep_boolean(HULL,loft('CUT / '+side+' angled DSI mouth',cutterloops,None,'Construction',True),side+' swept inlet / editable')
        bump_v3(side,s)
        # Deliberately subtle coating highlights, with actual molded lip depth.
        line(side+' intake lip coating',front_loop,.0031,'radome','Intakes',True)
        shell['revision']='Swept curved fairing, rounded corner support loops, buried aft transition'


def engines_housing_v3():
    for side,s in [('PORT',-1),('STARBOARD',1)]:
        remove_named(side+' flowing engine shoulder')
        rings=[]; cy=s*.845; cz=2.025
        # Superelliptic housing flattens the dorsal deck; only the nozzle transition is circular.
        rows=[(3.25,.62,.255,3.8),(3.55,.64,.29,3.8),(4.10,.765,.41,3.6),
              (4.85,.81,.43,3.4),(5.70,.795,.435,3.4),(6.60,.775,.45,3.2),
              (7.45,.746,.475,2.8),(8.05,.713,.52,2.5),(8.62,.677,.592,2.18),
              (9.07,.651,.646,2),(9.20,.648,.648,2)]
        for x,w,h,power in rows:
            ring=[]
            for k in range(64):
                a=2*pi*k/64; yy=copysign(abs(cos(a))**(2/power),cos(a)); zz=copysign(abs(sin(a))**(2/power),sin(a))
                ring.append((x,cy+w*yy,cz+h*zz))
            rings.append(ring)
        ob=loft(side+' flattened stealth engine housing',rings,'skin','Engines',False,True)
        bm=bmesh.new(); bm.from_mesh(ob.data); bm.verts.ensure_lookup_table()
        bm.faces.new([bm.verts[i] for i in reversed(range(64))])
        bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces)); bm.to_mesh(ob.data); bm.free()
        crease_and_subdivide(ob,1,2)
        ob['revision']='Flattened superelliptic aft deck transitions to retained segmented twin nozzles'


def stage_airframe_v3():
    setup_v3(); hull_v3(); wings_v3(); cockpit_v3()
    bpy.context.view_layer.update()
    print('V3 main surfaces rebuilt',len(SCN.objects),'objects; primary quad cages remain unapplied')


def stage_intakes_tail_v3():
    intakes_v3(); engines_housing_v3()
    bpy.context.view_layer.update()
    print('V3 curved DSI bumps, swept mouths, deep lining and flattened aft housings complete')


def projected_body_line(name,coords,upper=True,radius=.0028,mat='seam',close=False):
    ob=body_line(name,coords,upper,radius,mat,close)
    # Reproject from the analytic cage to the evaluated subdivision surface.
    deps=bpy.context.evaluated_depsgraph_get(); eo=HULL.evaluated_get(deps)
    for spline in ob.data.splines:
        for p in spline.points:
            start=Vector(p.co[:3]); start.z=4.2 if upper else .35
            hit,loc,nrm,index=eo.ray_cast(start,Vector((0,0,-1 if upper else 1)),distance=5)
            if hit: p.co=(*tuple(loc+nrm*.0017),1)
    return ob


def panels_v3():
    # Reuse the coherent wing/control/belly layout, then fit it to the new smoothed cage.
    panels_v2()
    for ob in list(C['Surface details'].objects):
        if any(s in ob.name for s in ['nose sharp chine','engine fairing band','canard inset coating','vertical tail rudder joint','vertical tail clipped cap joint','Radome upper','Radome lower']):
            bpy.data.objects.remove(ob,do_unlink=True)
    projected_body_line('Radome upper dielectric joint',[(-8.32,f) for f in TOP_F],True,.0038)
    projected_body_line('Radome lower dielectric joint',[(-8.32,f) for f in reversed(TOP_F)],False,.0038)
    for side,s in [('PORT',-1),('STARBOARD',1)]:
        can=SCN.objects[V2_PREFIX+side+' all moving canard']
        points=[canard_pt(y,.033,s) for y in [1.50,1.90,2.50,3.10,3.62]]
        points += [canard_pt(3.62,c,s) for c in [.20,.60,.96]]
        points += [canard_pt(y,.96,s) for y in [3.1,2.5,1.9,1.5]]
        border=line(side+' canard narrow edge joint',[(x,y,z+.0017) for x,y,z in points],.0028,'seam',close=True)
        attach_border(can,border)
        fin=SCN.objects[V2_PREFIX+side+' outward canted vertical tail']
        angle=radians(26.5); normal=(0,s*cos(angle),-sin(angle))
        def fp(t,c):
            z=2.405+1.995*t; le=4.97+2.32*t; te=8.62+.17*t
            return (le*(1-c)+te*c,s*(1.6+.20*c+(z-2.405)*tan(angle)),z)
        for label,points in [('tail aft control seam',[fp(t,.81) for t in [.05,.23,.45,.67,.88,.96]]),
                             ('tail cap joint',[fp(.89,c) for c in [.03,.3,.6,.81,.96]])]:
            line(side+' '+label,project_points(fin,points,normal),.003,'seam')
        # Flat deck maintenance doors, projected to the actual housing surface.
        housing=SCN.objects[V2_PREFIX+side+' flattened stealth engine housing']
        for x0,x1 in [(4.95,5.88),(6.18,7.1),(7.42,8.07)]:
            pts=[(x0, s*.63,2.8),(x1,s*.63,2.8),(x1+.06,s*1.03,2.8),
                 (x1-.03,s*1.31,2.8),(x0+.08,s*1.31,2.8),(x0-.05,s*1.00,2.8)]
            line(side+' flat deck access panel '+str(x0),project_points(housing,pts,(0,0,1)),.0028,'seam',close=True)
        # Sawtooth treatment is localized around access and bay joints.
        projected_body_line(side+' nose dielectric service panel',[(-9.26,s*.74),(-8.68,s*.74),(-8.54,s*.84),(-8.66,s*.93),(-9.16,s*.93),(-9.32,s*.83)],True,.0024,close=True)
        projected_body_line(side+' stepped fuselage maintenance joint',[(-4.40,s*.56),(-3.60,s*.56),(-3.47,s*.62),(-2.76,s*.62),(-2.63,s*.68),(-1.90,s*.68)],True,.0025)
        projected_body_line(side+' belly aft maintenance door',[(4.48,s*.17),(5.76,s*.17),(5.96,s*.30),(5.75,s*.47),(4.62,s*.47),(4.39,s*.32)],False,.003,close=True)
    # Project skin-seam curves that belonged to the former hull, avoiding raised wire lines.
    deps=bpy.context.evaluated_depsgraph_get(); eo=HULL.evaluated_get(deps)
    hull_keywords=['nose service hatch','refuelling hatch','forward shoulder','dorsal panel','transverse stepped','lower side bay','Main belly bay','boom root longitudinal']
    for ob in C['Surface details'].objects:
        if ob.type!='CURVE' or not any(k in ob.name for k in hull_keywords): continue
        lower='lower side' in ob.name or 'belly bay' in ob.name
        for spline in ob.data.splines:
            for point in spline.points:
                p=Vector(point.co[:3]); p.z=.38 if lower else 4.2
                hit,loc,nrm,index=eo.ray_cast(p,Vector((0,0,1 if lower else -1)),distance=5)
                if hit: point.co=(*tuple(loc+nrm*.0017),1)


def final_v3():
    panels_v3()
    # Fine mottling remains restrained; panel joints carry the engineering detail.
    bs=next(n for n in M['skin'].node_tree.nodes if n.type=='BSDF_PRINCIPLED')
    bs.inputs[1].default_value=.16; bs.inputs[2].default_value=.54
    ramp=next(n for n in M['skin'].node_tree.nodes if n.type=='VALTORGB')
    palette=[(.192,.219,.241,1),(.231,.255,.275,1),(.273,.294,.312,1),(.305,.327,.343,1)]
    for element,col in zip(sorted(ramp.color_ramp.elements,key=lambda e:e.position),palette): element.color=col
    # Latest illustrated scale: preserve its relative silhouette without claiming engineering tolerances.
    bpy.context.view_layer.update(); dg=bpy.context.evaluated_depsgraph_get()
    parts=[o for o in SCN.objects if o.type=='MESH' and o.parent==ROOT and not o.get('purpose')]
    pts=[o.matrix_world@Vector(p) for o in parts for p in o.evaluated_get(dg).bound_box]
    low=Vector([min(p[i] for p in pts) for i in range(3)]); high=Vector([max(p[i] for p in pts) for i in range(3)])
    target=(20.3,11.9,4.5); span=high-low
    ROOT.scale=tuple(target[i]/span[i] for i in range(3)); ROOT.location.z=-low.z*ROOT.scale.z
    # Dimensional calibration must not reduce the intended outward fin cant.
    cant_correction=ROOT.scale.z/ROOT.scale.y-1
    for side,s in [('PORT',-1),('STARBOARD',1)]:
        fin=SCN.objects[V2_PREFIX+side+' outward canted vertical tail']
        for vertex in fin.data.vertices:
            vertex.co.y += s*(vertex.co.z-2.405)*tan(radians(26.5))*cant_correction
        for ob in C['Surface details'].objects:
            if ob.type=='CURVE' and ob.name.startswith(V2_PREFIX+side) and any(k in ob.name for k in ['tail aft control seam','tail cap joint']):
                for spline in ob.data.splines:
                    for point in spline.points:
                        point.co.y += s*(point.co.z-2.405)*tan(radians(26.5))*cant_correction
    ROOT['reference_dimensions_m']=target; ROOT['dimension_status']='Approximate visual targets from latest user illustration'
    ROOT['revision']='V3 lower tinted canopy, longer sharp nose, larger canards, curved DSI and flat aft deck'
    for index,ref in enumerate([
        r'C:\Users\15077\AppData\Local\Temp\codex-clipboard-cadbbb4a-71bb-4f3b-b2f6-ea81b58b93e9.png',
        r'C:\Users\15077\AppData\Local\Temp\codex-clipboard-db000b87-53f9-4df5-9890-e17f9e309231.png']):
        img=bpy.data.images.load(ref,check_existing=True); img.pack()
        ob=bpy.data.objects.new('J20 | Packed V3 correction reference '+str(index+1),None)
        C['References'].objects.link(ob); enum_set(ob,'empty_display_type','IMAGE'); ob.data=img
        ob.hide_render=True; ob.hide_set(True); ob.empty_display_size=22
    SCN.camera=SCN.objects[V2_PREFIX+'Camera 01 FRONT THREE QUARTER']
    SCN.view_settings.exposure=.30
    SCN.render.resolution_x=1600; SCN.render.resolution_y=1000
    SCN.render.filepath=os.path.join(OUT,'J20_V3_前侧.png')
    detail_name=V2_PREFIX+'Camera 07 DSI DETAIL'
    detail=SCN.objects.get(detail_name)
    if not detail:
        data=bpy.data.cameras.new(detail_name); detail=bpy.data.objects.new(detail_name,data)
        C['Studio'].objects.link(detail)
    detail.location=(-10.5,-5.2,3.35)
    detail.rotation_euler=(Vector((-4.1,-1.5,2.15))-detail.location).to_track_quat('-Z','Y').to_euler()
    detail.data.lens=85
    # Keep construction cutters hidden while all actual aircraft parts are visible.
    for ob in C['Construction'].objects: ob.hide_set(True); ob.hide_render=True
    eye=Vector((-23,-26,13)); target=Vector((-.4,0,1.9))
    for area in bpy.context.screen.areas:
        if area.type=='VIEW_3D':
            sp=area.spaces.active; enum_set(sp.shading,'type','MATERIAL')
            enum_set(sp.region_3d,'view_perspective','PERSP'); sp.overlay.show_overlays=False
            sp.region_3d.view_location=target; sp.region_3d.view_rotation=(eye-target).to_track_quat('Z','Y')
            sp.region_3d.view_distance=22; sp.lens=50
    summary={'file':V3_PATH,'objects':len(SCN.objects),'illustrated_scale_m':[20.3,11.9,4.5],
             'editable_subdivision_surfaces':sum(any(m.type=='SUBSURF' for m in o.modifiers) for o in SCN.objects),
             'unapplied_hull_booleans':sum(m.type=='BOOLEAN' for m in HULL.modifiers),
             'separate_controls':6,'references':len(C['References'].objects),
             'scope':'Exterior visualization reconstructed from supplied references; not certified engineering geometry'}
    text=bpy.data.texts.get('J20_README_模型说明.txt') or bpy.data.texts.new('J20_README_模型说明.txt')
    text.clear(); text.write('歼-20精修版 V3\n\n'+json.dumps(summary,ensure_ascii=False,indent=2)+'\n\n主要曲面保留未应用的Catmull-Clark细分修改器。机身布尔孔位于细分之后，Construction集合中的刀具隐藏但保持可编辑。机头棱线通过折痕保形。鸭翼和翼面控制块具有独立对象原点；没有飞行骨骼。\n\n最新两张参考图与原参考图已打包。尺寸根据最新示意图约20.3×11.9×4.5米调整，仅表示外观比例。\n')
    with open(os.path.join(OUT,'J20_V3_优化记录.json'),'w',encoding='utf-8') as f: json.dump(summary,f,ensure_ascii=False,indent=2)
    bpy.ops.wm.save_as_mainfile(filepath=V3_PATH,compress=True)
    print(json.dumps(summary,ensure_ascii=False))
