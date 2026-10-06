# Execute in j20_builder.__dict__; helpers and scene belong to that module.
CP = [(-7.94,.025,.025),(-7.68,.31,.29),(-7.23,.52,.57),
      (-6.68,.63,.79),(-6.10,.62,.75),(-5.52,.54,.52),
      (-5.03,.33,.23),(-4.76,.018,.018)]

def canopy_profile(x):
    for a,b in zip(CP[:-1],CP[1:]):
        if x<=b[0]:
            t=max(0,(x-a[0])/(b[0]-a[0]))
            return a[1]*(1-t)+b[1]*t,a[2]*(1-t)+b[2]*t
    return CP[-1][1:]

def canopy_pt(x,a,lift=0):
    w,h=canopy_profile(x)
    return (x,w*cos(a),profile(x)[1]+.018+h*sin(a)+lift)

def build_cockpit():
    global HULL
    # Replace the preliminary rectangular cockpit opening with its true tapered footprint.
    bpy.data.objects.remove(HULL,do_unlink=True)
    xs=[]
    for a,b in zip(PROFILES[:-1],PROFILES[1:]):
        xs.extend([a[0]+(b[0]-a[0])*t/4 for t in range(4)])
    xs.append(PROFILES[-1][0])
    HULL=loft('Chined blended fuselage',[hull_ring(x) for x in xs])
    HULL.data.materials.append(M['radome'])
    for face in HULL.data.polygons:
        if sum(HULL.data.vertices[i].co.x for i in face.vertices)/len(face.vertices)<-8.34:
            face.material_index=1
    footprint=[(x,w*.95) for x,w,h in CP]+[(x,-w*.95) for x,w,h in reversed(CP)]
    cutter=loft('Temporary tapered cockpit cut', [[(x,y,z) for x,y in footprint] for z in [2.20,4.0]],None,'Cockpit')
    cut(HULL,cutter,'Tapered cockpit aperture')
    # Recessed tub and a single ejection seat visible through the tinted canopy.
    box('Cockpit floor',(-6.24,0,2.24),(2.43,.94,.08),'dark','Cockpit',.02)
    box('Port console',(-6.35,-.42,2.53),(1.78,.12,.34),'seat','Cockpit',.035)
    box('Starboard console',(-6.35,.42,2.53),(1.78,.12,.34),'seat','Cockpit',.035)
    box('Ejection seat base',(-5.96,0,2.55),(.70,.58,.24),'seat','Cockpit',.05)
    back=box('Ejection seat back',(-5.65,0,2.85),(.22,.57,.75),'seat','Cockpit',.06)
    box('Ejection seat headrest',(-5.60,0,3.18),(.27,.35,.26),'seal','Cockpit',.035)
    for s in [-1,1]:
        line('Seat shoulder harness '+str(s),[(-5.78,s*.19,3.07),(-5.86,s*.18,2.80),(-6.12,s*.20,2.68)],.019,'gear','Cockpit')
    box('Instrument panel',(-7.06,0,2.77),(.23,.81,.30),'seat','Cockpit',.025)
    for y in [-.25,0,.25]:
        box('Cockpit multifunction screen '+str(y),(-6.932,y,2.80),(.013,.205,.15),'screen','Cockpit',.01)
    cylinder('Control stick',(-6.52,0,2.52),(-6.59,0,2.81),.023,'seal','Cockpit')
    plate('HUD combiner glass',[(-7.17,-.18,2.94),(-7.17,.18,2.94),(-7.02,.18,3.10),(-7.02,-.18,3.10)],.007,'glass','Cockpit',normal=(.72,0,-.7))
    # Separate glass with actual curvature and a thin solidify shell.
    xs=[]
    for a,b in zip(CP[:-1],CP[1:]): xs.extend([a[0]+(b[0]-a[0])*j/5 for j in range(5)])
    xs.append(CP[-1][0]); na=25
    verts=[canopy_pt(x,pi*k/(na-1)) for x in xs for k in range(na)]
    faces=[]
    for j in range(len(xs)-1):
        for k in range(na-1):
            a=j*na+k; faces.append((a,a+1,a+na+1,a+na))
    glass=mesh('Faceted bubble canopy glass',verts,faces,'glass','Cockpit',True)
    mod=glass.modifiers.new('Glass thickness 5 mm','SOLIDIFY'); mod.thickness=.005
    glass['description']='Separate transparent glazing, coaming, windshield bow and cockpit interior'
    for angle,side in [(0,'STARBOARD'),(pi,'PORT')]:
        line(side+' canopy seal',[canopy_pt(x,angle,.007) for x in xs],.029,'seal','Cockpit')
        points=[canopy_pt(x,angle,.010) for x in xs]
        points=[(x,y*1.065,z-.012) for x,y,z in points]
        line(side+' painted canopy coaming',points,.024,'edge','Cockpit')
    line('Windshield rear bow',[canopy_pt(-7.12,pi*k/40,.012) for k in range(41)],.018,'edge','Cockpit')
    line('Aft canopy frame',[canopy_pt(-5.04,pi*k/32,.014) for k in range(33)],.018,'edge','Cockpit')
    for s in [-1,1]:
        cylinder('Canopy hinge '+str(s),(-5.18,s*.39,2.735),(-4.92,s*.27,2.752),.023,'steel','Cockpit',16)

def build_intakes():
    for side,sgn in [('PORT',-1),('STARBOARD',1)]:
        front=[(-4.72,1.22,2.47),(-4.28,2.02,2.55),(-4.13,1.96,1.61),(-4.56,1.35,1.64)]
        front=[(x,sgn*y,z) for x,y,z in front]
        center=sum((Vector(v) for v in front),Vector())/4
        outer=[tuple(center+(Vector(v)-center)*1.15) for v in front]
        rear=[(-2.20,sgn*1.44,2.50),(-2.20,sgn*2.08,2.46),(-2.20,sgn*2.00,1.66),(-2.20,sgn*1.39,1.66)]
        # Hollow opening is removed from the main fuselage, then lined with a dark duct.
        cutter_end=[(-2.25,y,z) for x,y,z in front]
        cut(HULL,loft(side+' temporary inlet cut',[front,cutter_end],None,'Intakes'),side+' hollow inlet')
        loft(side+' DSI intake outer housing',[outer,rear], 'skin','Intakes',False,False)
        mesh(side+' beveled inlet lip',outer+front,[(i,(i+1)%4,4+(i+1)%4,4+i) for i in range(4)],'edge','Intakes')
        throat=[(-2.35,sgn*1.45,2.36),(-2.35,sgn*1.96,2.36),(-2.35,sgn*1.88,1.80),(-2.35,sgn*1.43,1.80)]
        loft(side+' dark recessed inlet duct',[front,throat],'dark','Intakes',False,False)
        mesh(side+' deep intake shadow',throat,[(0,1,2,3)],'dark','Intakes')
        # Raised diverterless bump flows from the chine into the inside inlet lip.
        p=[(-5.17,sgn*1.04,2.55),(-4.82,sgn*1.29,2.59),(-4.40,sgn*1.40,2.43),(-3.90,sgn*1.36,2.42),(-4.35,sgn*1.04,2.62)]
        plate(side+' DSI compression bump',p,.020,'skin','Intakes',bulge=.045)
        line(side+' inlet RAM border',outer,.012,'radome','Intakes',True)
        # Continuation panels behind the intake transition into the wing root.
        p=[(-2.25,sgn*2.09,2.48),(-.55,sgn*2.12,2.57),(.55,sgn*2.02,2.56),(-.35,sgn*2.02,1.74),(-2.20,sgn*2.01,1.68)]
        plate(side+' intake flank transition',p,.016,'skin','Intakes',normal=(0,sgn*1,0))

def xring(x,cy,cz,r,n=64,ellipse=1):
    return [(x,cy+r*cos(2*pi*i/n),cz+ellipse*r*sin(2*pi*i/n)) for i in range(n)]

def build_engines():
    for side,sgn in [('PORT',-1),('STARBOARD',1)]:
        cy=sgn*.85; cz=2.08
        rings=[xring(x,cy,cz,r,64,ez) for x,r,ez in [(4.50,.82,.83),(5.5,.79,.86),(6.6,.75,.90),(7.8,.69,.95),(8.65,.65,1),(9.13,.64,1)]]
        loft(side+' blended engine nacelle',rings,'skin','Engines',True,True)
        cylinder(side+' nozzle mounting collar',(8.82,cy,cz),(9.12,cy,cz),.646,'nozzle_alt','Engines',64,cap=False)
        line(side+' nozzle front collar',xring(9.13,cy,cz,.654),.018,'steel','Engines',True)
        for k in range(24):
            a0=2*pi*k/24+.010; a1=2*pi*(k+1)/24-.010
            spec=[(9.12,.650),(9.40,.683),(9.65,.63),(10.18,.548)]
            verts=[(x,cy+r*cos(a),cz+r*sin(a)) for x,r in spec for a in [a0,a1]]
            n=len(verts); verts+=[(x,y-.012*cos(a0 if i%2==0 else a1),z-.012*sin(a0 if i%2==0 else a1)) for i,(x,y,z) in enumerate(verts.copy())]
            faces=[]
            for j in range(3):
                q=2*j; faces.extend([(q,q+1,q+3,q+2),(n+q+2,n+q+3,n+q+1,n+q),(q,q+2,n+q+2,n+q),(q+1,n+q+1,n+q+3,q+3)])
            faces.extend([(0,n,n+1,1),(6,7,n+7,n+6)])
            ob=mesh(side+' exhaust petal %02d'%(k+1),verts,faces,'nozzle' if k%3 else 'nozzle_alt','Engines')
            bevel(ob,.005,2)
            a=(a0+a1)/2
            pts=[(x,cy+(r+.005)*cos(a),cz+(r+.005)*sin(a)) for x,r in [(9.14,.651),(9.41,.685),(9.63,.638),(10.10,.560)]]
            line(side+' petal reinforcement %02d'%k,pts,.009,'steel','Engines')
        # Real open rear throat, with recessed inner walls and an unlit turbine.
        loft(side+' exhaust inner lining',[xring(x,cy,cz,r) for x,r in [(9.14,.610),(9.48,.625),(9.75,.581),(10.18,.526)]],'dark','Engines',False,False)
        for k in range(24):
            a=2*pi*k/24
            line(side+' inner petal seam %02d'%k,[(x,cy+r*cos(a),cz+r*sin(a)) for x,r in [(9.27,.596),(9.70,.578),(10.17,.526)]],.006,'nozzle_alt','Engines')
        mesh(side+' recessed turbine black backing',xring(9.16,cy,cz,.606),[tuple(range(64))],'dark','Engines')
        line(side+' turbine guide ring',xring(9.23,cy,cz,.37),.018,'nozzle_alt','Engines',True)
        cylinder(side+' turbine hub',(9.17,cy,cz),(9.26,cy,cz),.12,'nozzle_alt','Engines',32,.08)
        for k in range(20):
            a=2*pi*k/20; da=.11
            p=[(9.231,cy+.13*cos(a),cz+.13*sin(a)),(9.24,cy+.54*cos(a+.12),cz+.54*sin(a+.12)),(9.245,cy+.54*cos(a+.22),cz+.54*sin(a+.22)),(9.238,cy+.13*cos(a+da),cz+.13*sin(a+da))]
            mesh(side+' turbine vane %02d'%k,p,[(0,1,2,3)],'nozzle_alt','Engines')

def build_details():
    build_cockpit()
    build_intakes()
    build_engines()
    print('Cockpit, hollow DSI inlets and twin engines completed:',len(SCN.objects),'objects')
