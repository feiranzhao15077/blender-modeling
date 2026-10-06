"""Propulsion, visible system detail, animated doors and landing gear."""
import bpy, math
from mathutils import Vector, Matrix
from math import pi, sin, cos
import f22build as B

GEAR_RIGS=[]
GEAR_DOORS=[]
BAY_DOORS=[]
NOZZLE_RIGS=[]

def repair_initial_surfaces():
    # Transfer new helper implementations while keeping live scene references.
    for ob in list(B.SC.objects):
        if ob.name.startswith(('F22 | Angular camouflage ','F22 | Leading-edge RAM tape ','F22 | Wing tip RAM tape ','F22 | Trailing-edge tape ')):
            bpy.data.objects.remove(ob,do_unlink=True)
    for side,gn in [(-1,'Left_Wing'),(1,'Right_Wing')]:
        par=B.GROUP[gn]
        B.wing_patch('F22 | Leading-edge RAM tape '+gn,side,[(0,.012),(1,.012),(1,.052),(0,.040)],'edge seal',par)
        B.wing_patch('F22 | Wing tip RAM tape '+gn,side,[(.983,.055),(1,.055),(1,.767),(.983,.767)],'edge seal',par)
        B.wing_patch('F22 | Trailing-edge tape '+gn,side,[(.02,.97),(.994,.97),(.994,.995),(.02,.995)],'edge seal',par)
        patches=[([(0,.13),(.28,.10),(.42,.30),(.38,.48),(.13,.51),(0,.42)],'RAM dark'),
                 ([(.37,.32),(.58,.25),(.73,.43),(.66,.62),(.44,.56)],'RAM light'),
                 ([(.65,.16),(.94,.19),(.98,.42),(.84,.48),(.75,.36)],'RAM dark'),
                 ([(.10,.57),(.30,.58),(.41,.73),(.26,.77),(.12,.73)],'RAM light'),
                 ([(.46,.64),(.73,.66),(.92,.75),(.81,.88),(.66,.87),(.57,.76)],'RAM dark')]
        for j,(outline,mat) in enumerate(patches):B.wing_patch('F22 | Angular camouflage '+gn+' '+str(j),side,outline,mat,par,.006)
    # Correct the seat's rotation around its own centre.
    old=bpy.data.objects.get('F22 | Ejection seat backrest')
    if old: bpy.data.objects.remove(old,do_unlink=True)
    seat=B.box('F22 | Ejection seat backrest',(0,-4.49,2.72),(.52,.15,.64),'seat fabric',B.GROUP['Cockpit_Canopy'],'systems',.035)
    seat.rotation_euler.x=-.13
    # Keep the canopy's rear headrest below the glass surface.
    old=bpy.data.objects.get('F22 | Ejection seat headrest')
    if old:bpy.data.objects.remove(old,do_unlink=True)
    B.box('F22 | Ejection seat headrest',(0,-4.47,2.96),(.3,.2,.16),'cockpit charcoal',B.GROUP['Cockpit_Canopy'],'systems',.035)

def ring_loft(name,rings,mat,parent,cap=False,smooth=False):
    n=len(rings[0]);vs=[p for ring in rings for p in ring]
    fs=[(i*n+j,i*n+(j+1)%n,(i+1)*n+(j+1)%n,(i+1)*n+j) for i in range(len(rings)-1) for j in range(n)]
    if cap:fs += [tuple(range(n-1,-1,-1)),tuple((len(rings)-1)*n+j for j in range(n))]
    return B.mesh(name,vs,fs,mat,parent,smooth=smooth)

def intakes():
    fus=B.GROUP['Main_Fuselage'];body=bpy.data.objects['F22 | Blended twin-engine fuselage']
    for side in [-1,1]:
        par=B.GROUP['Engine_Left' if side==-1 else 'Engine_Right']
        B.boolean_cut(body,B.box('Side intake aperture cutter',(side*1.48,-2.52,1.70),(1.10,2.70,.87),'intake interior',bevel=0))
        mouth=[(side*.99,-3.88,2.13),(side*1.98,-3.32,2.18),(side*1.81,-3.32,1.29),(side*1.12,-3.88,1.36)]
        c=sum((Vector(p) for p in mouth),Vector())/4
        inner=[tuple(c+(Vector(p)-c)*.87) for p in mouth]
        back=[(side*.94,-2.28,2.34),(side*2.07,-2.28,2.22),(side*1.98,-2.28,1.35),(side*.98,-2.28,1.37)]
        # This rim is open. The visible recess continues into a curved duct.
        vs=mouth+inner
        fs=[(i,(i+1)%4,(i+1)%4+4,i+4) for i in range(4)]
        B.mesh('F22 | Trapezoidal sharp intake lip '+str(side),vs,fs,'edge seal',par,bevel=.006)
        ring_loft('F22 | Faceted inlet cowling '+str(side),[mouth,back],'RAM gray',par)
        rings=[]
        for i in range(22):
            t=i/21;y=-3.65+5.0*t
            cx=side*(1.47-.24*sin(pi*t)+.08*sin(2*pi*t))
            halfw=.405-.08*sin(pi*t);halfh=.355-.045*sin(pi*t);z=1.74+.26*t
            coords=[(cx-side*halfw,y,z+halfh),(cx+side*halfw,y,z+halfh),(cx+side*halfw*.82,y,z-halfh),(cx-side*halfw*.8,y,z-halfh)]
            if i==0:coords=inner
            rings.append(coords)
        ring_loft('F22 | Recessed S-shaped inlet duct '+str(side),rings,'intake interior',par,smooth=True)
        B.surface('F22 | Obscured intake termination '+str(side),rings[-1],'intake interior',par,'systems')
        B.prism('F22 | Boundary-layer splitter '+str(side),[(side*.965,-4.05,2.00),(side*.98,-1.7,2.17),(side*.98,-1.7,1.49),(side*1.025,-3.77,1.43)],.022,'RAM light',par,normal=(1,0,0),bevel=.004)
        # Aligned cowl segmentation and the small vent downstream of the inlet.
        B.line('F22 | Intake ramp edge '+str(side),[mouth[0],mouth[1],back[1]],.010,'RAM light',par)
        B.line('F22 | Inlet lower lip '+str(side),[mouth[3],mouth[2]],.009,'RAM dark',par)
        for j in range(8):
            y=-2.25+j*.09;x=side*(1.38+.19*j/7)
            z=B.body_top(x,y)+.012
            B.line('F22 | Boundary layer vent '+str((side,j)),[(x-.075,y,z),(x+.075,y+.02,z)],.009,'intake interior',par)
    print('F22_INTAKES: sharp open trapezoidal mouths, splitter plates, S ducts')

def propulsion():
    for side in [-1,1]:
        par=B.GROUP['Engine_Left' if side==-1 else 'Engine_Right'];cx=side*1.015
        def rectangular(y,w,h,z):
            return [(cx-w*.5,y,z-h*.5),(cx+w*.5,y,z-h*.5),(cx+w*.5,y,z+h*.5),(cx-w*.5,y,z+h*.5)]
        # Rectangular transition fairings lie over the paired dorsal engine crests.
        rings=[rectangular(6.75,1.34,.91,2.08),rectangular(7.70,1.44,.90,2.08),rectangular(7.97,1.49,.89,2.08)]
        ring_loft('F22 | F119 angular exhaust shroud '+str(side),rings,'titanium',par)
        B.line('F22 | Exhaust shroud RAM zigzag '+str(side),[(cx-.69,7.21,2.55),(cx-.49,7.40,2.57),(cx-.27,7.22,2.59),(cx,7.41,2.60),(cx+.27,7.22,2.59),(cx+.49,7.40,2.57),(cx+.69,7.21,2.55)],.007,'panel seam',par)
        cavity=[rectangular(6.80,1.23,.70,2.08),rectangular(7.71,1.26,.71,2.08),rectangular(9.05,1.38,.43,2.08)]
        ring_loft('F22 | Rectangular ceramic nozzle tunnel '+str(side),cavity,'nozzle ceramic',B.GROUP['Exhaust_Nozzles'])
        B.surface('F22 | Dark recessed afterburner face '+str(side),rectangular(6.82,1.22,.7,2.08),'intake interior',par,'systems')
        B.torus('F22 | Internal flameholder '+str(side),(cx,6.855,2.08),.29,.017,'heat discolored alloy',par,normal=(0,1,0),coll='systems',segments=40,sides=8)
        for j in range(20):
            a=2*pi*j/20
            B.cylinder('F22 | Afterburner internal spoke '+str((side,j)),(cx+.13*cos(a),6.86,2.08+.13*sin(a)),(cx+.30*cos(a+.16),6.87,2.08+.30*sin(a+.16)),.008,'nozzle ceramic',par,'systems',10)
        for j in range(11):
            y=7.02+j*.18;h=.69-(y-7.02)*.11
            pp=rectangular(y,1.25+(y-7.02)*.056,h,2.08)
            B.line('F22 | Exhaust liner cooling rib '+str((side,j)),pp,.009,'heat discolored alloy',par,True,'systems')
        for upper in [False,True]:
            zz=2.55 if upper else 1.61
            rig=B.empty('F22 | 2D nozzle '+('upper' if upper else 'lower')+' hinge '+str(side),B.GROUP['Exhaust_Nozzles'],location=(cx,7.72,zz))
            NOZZLE_RIGS.append((rig,upper))
            for j in range(9):
                x0=cx-.724+j*1.448/9+.005;x1=cx-.724+(j+1)*1.448/9-.005
                aft=9.16+(.055 if j%2 else -.055)
                zend=2.31 if upper else 1.85
                outline=[(x0,7.70,zz),(x1,7.70,zz),(x1,aft-.05,zend),(x0+(x1-x0)*.5,aft+.065,zend),(x0,aft-.05,zend)]
                B.prism('F22 | Serrated '+('upper' if upper else 'lower')+' vectoring petal '+str((side,j)),outline,.038,'titanium' if j%3 else 'heat discolored alloy',rig,bevel=.003)
                B.line('F22 | Petal heat stripe '+str((side,upper,j)),[(x0+.028,7.92,zz+(-.008 if upper else .008)),(x0+.028,8.6,(zz+zend)*.5)],.005,'nozzle ceramic',rig)
        for flank in [-1,1]:
            x=cx+flank*.738
            outline=[(x,7.64,1.63),(x,9.1,1.86),(x,9.1,2.31),(x,7.64,2.55)]
            B.prism('F22 | Rectangular nozzle side cheek '+str((side,flank)),outline,.058,'nozzle ceramic',B.GROUP['Exhaust_Nozzles'],normal=(1,0,0),bevel=.006)
            B.cylinder('F22 | Nozzle hydraulic housing '+str((side,flank)),(x+flank*.024,7.51,2.30),(x+flank*.024,8.12,2.28),.045,'titanium',par,'systems')
            B.cylinder('F22 | Nozzle hydraulic piston '+str((side,flank)),(x+flank*.024,8.12,2.28),(x+flank*.024,8.48,2.22),.023,'hydraulic chrome',par,'systems')
    print('F22_PROPULSION: paired F119-style housings; segmented rectangular vectoring nozzles')

def missile_visual(name,x,y0,y1,z,r,parent):
    B.cylinder(name+' inert exhibit body',(x,y0+.25,z),(x,y1-.18,z),r,'RAM light',parent,'systems',24)
    B.cylinder(name+' tapered nose',(x,y0,z),(x,y0+.25,z),.005,'radome',parent,'systems',24,r2=r)
    B.cylinder(name+' aft nozzle',(x,y1-.18,z),(x,y1,z),r*.8,'titanium',parent,'systems',24,r2=r*.62)
    for yy in [y0+.42,y1-.55]:
        B.torus(name+' identification band '+str(yy),(x,yy,z),r,.007,'hazard amber',parent,normal=(0,1,0),coll='systems',segments=24,sides=6)
    for yy,span in [(y1-.63,.21),(y0+1.67,.17)]:
        for j in range(4):
            a=pi/4+pi*j/2;u=Vector((cos(a),0,sin(a)))
            base=Vector((x,yy,z))
            pp=[tuple(base+u*r),tuple(base+u*span+Vector((0,.16,0))),tuple(base+u*span+Vector((0,.47,0))),tuple(base+u*r+Vector((0,.47,0)))]
            B.prism(name+' fin '+str((yy,j)),pp,.009,'RAM dark',parent,normal=(sin(a),0,-cos(a)),coll='systems',bevel=.001)

def bays():
    body=bpy.data.objects['F22 | Blended twin-engine fuselage'];par=B.GROUP['Weapon_Bays']
    B.boolean_cut(body,B.box('Deeper main bay cutter',(0,-.2,1.08),(1.86,5.0,1.66),'intake interior',bevel=0))
    B.box('F22 | Main bay ceiling liner',(0,-.2,1.925),(1.82,4.96,.024),'bay liner',par,'systems',.002)
    for side in [-1,1]:
        B.box('F22 | Main bay longitudinal frame '+str(side),(side*.897,-.2,1.65),(.036,4.96,.54),'bay liner',par,'systems',.003)
        for j in range(9):
            yy=-2.48+j*.56
            B.box('F22 | Main bay transverse rib '+str((side,j)),(side*.885,yy,1.68),(.025,.03,.50),'aluminum',par,'systems',.002)
        door=B.empty('F22 | Main weapon bay door hinge '+str(side),par,location=(side*.943,-.2,1.267))
        BAY_DOORS.append((door,side,'main'))
        xx=side
        outline=[(xx*.943,-2.69,1.231),(xx*.72,-2.69,1.231),(xx*.61,-2.57,1.232),(xx*.49,-2.69,1.231),(xx*.36,-2.57,1.232),(xx*.22,-2.69,1.231),(xx*.035,-2.59,1.232),(xx*.035,2.20,1.298),(xx*.22,2.32,1.30),(xx*.35,2.20,1.298),(xx*.48,2.32,1.30),(xx*.61,2.20,1.298),(xx*.73,2.32,1.30),(xx*.943,2.32,1.30)]
        B.prism('F22 | Sawtooth main bay door '+str(side),outline,.038,'RAM gray',door,bevel=.004)
        inner=[(side*.90,-2.55,1.254),(side*.09,-2.50,1.254),(side*.09,2.16,1.318),(side*.90,2.18,1.319)]
        B.surface('F22 | Main bay door inner skin '+str(side),inner,'bay liner',door,'systems')
        for j in range(8):
            yy=-2.2+j*.56
            B.box('F22 | Main door stiffening rib '+str((side,j)),(side*.52,yy,1.306+yy*.013),(.73,.035,.039),'aluminum',door,'systems',.002)
        for j in range(6):
            yy=-2.36+j*.86
            B.cylinder('F22 | Bay door hinge pin '+str((side,j)),(side*.94,yy,1.28),(side*.94,yy+.16,1.28),.024,'titanium',par,'systems',16)
        B.line('F22 | Closed main bay outline '+str(side),[(x,y,z-.025) for x,y,z in outline],.004,'panel seam',door,True)
        B.cylinder('F22 | Door actuator barrel '+str(side),(side*.68,-1.92,1.80),(side*.83,-1.92,1.55),.037,'aluminum',par,'systems')
        B.cylinder('F22 | Door actuator moving piston '+str(side),(side*.83,-1.92,1.55),(side*.84,-1.92,1.31),.019,'hydraulic chrome',door,'systems')
    for j,x in enumerate([-.69,-.415,-.14,.14,.415,.69]):
        B.box('F22 | Ejector launcher rail '+str(j),(x,-.3,1.858),(.048,3.61,.065),'titanium',par,'systems',.005)
        for yy in [-1.52,.82]:
            B.cylinder('F22 | Missile suspension lug '+str((j,yy)),(x,yy,1.86),(x,yy,1.59),.022,'aluminum',par,'systems',16)
        missile_visual('F22 | Main bay display round '+str(j),x,-2.13,1.36,1.56,.075,par)
    for yy in [-2.68,2.29]:
        B.box('F22 | Main bay bulkhead '+str(yy),(0,yy,1.67),(1.80,.035,.52),'bay liner',par,'systems',.003)
    for j in range(5):
        B.line('F22 | Main bay routed hydraulic cable '+str(j),[(-.87,-2.4,1.73+j*.025),(-.86,-.4,1.74+j*.025),(-.80,-.18,1.78+j*.025),(-.87,1.99,1.75+j*.025)],.009,'cable graphite',par,coll='systems')
    for side in [-1,1]:
        B.boolean_cut(body,B.box('Side bay cavity cutter',(side*2.06,-.63,1.70),(.62,2.62,.58),'intake interior',bevel=0))
        B.box('F22 | Side bay interior liner '+str(side),(side*1.764,-.63,1.70),(.03,2.59,.52),'bay liner',par,'systems',.002)
        rig=B.empty('F22 | Side weapon bay upper hinge '+str(side),par,location=(side*2.02,-.63,1.99))
        BAY_DOORS.append((rig,side,'side'))
        outline=[(side*2.02,-1.96,1.96),(side*2.02,.68,1.96),(side*1.95,.68,1.42),(side*1.95,-1.96,1.42)]
        B.prism('F22 | Side bay stealth door '+str(side),outline,.028,'RAM dark',rig,normal=(1,0,0),bevel=.004)
        for j in range(5):
            yy=-1.77+j*.55
            B.box('F22 | Side bay door interior rib '+str((side,j)),(side*1.989,yy,1.68),(.02,.03,.47),'aluminum',rig,'systems',.002)
            B.cylinder('F22 | Side bay hinge '+str((side,j)),(side*2.01,yy,1.98),(side*2.01,yy+.13,1.98),.022,'titanium',par,'systems',12)
        B.box('F22 | Side bay articulated launcher rail '+str(side),(side*1.835,-.5,1.84),(.038,2.1,.05),'titanium',par,'systems',.003)
        missile_visual('F22 | Side bay display round '+str(side),side*1.85,-1.86,.56,1.65,.063,par)
    print('F22_BAYS: six demonstration rounds, rails, side bays, hinges, hydraulics, animated door pivots')

def tire(name,center,r,width,parent):
    x,y,z=center
    prof=[(-.50,.52),(-.52,.72),(-.47,.88),(-.31,.98),(-.18,1),(.18,1),(.31,.98),(.47,.88),(.52,.72),(.50,.52)]
    n=64;vs=[(x+ax*width,y+r*rr*cos(2*pi*j/n),z+r*rr*sin(2*pi*j/n)) for ax,rr in prof for j in range(n)]
    fs=[(i*n+j,i*n+(j+1)%n,((i+1)%len(prof))*n+(j+1)%n,((i+1)%len(prof))*n+j) for i in range(len(prof)) for j in range(n)]
    B.mesh(name+' tire carcass',vs,fs,'tire rubber',parent,smooth=True)
    for xx in [-.22,0,.22]:
        B.torus(name+' circumferential tread groove '+str(xx),(x+width*xx,y,z),r*1.001,.0035,'panel seam',parent,segments=64,sides=6)
    for j in range(36):
        a=2*pi*j/36
        pp=[(x+width*f,y+r*1.002*cos(a+.018*abs(f)),z+r*1.002*sin(a+.018*abs(f))) for f in [-.29,0,.29]]
        B.line(name+' tread slit '+str(j),pp,.0022,'panel seam',parent,coll='details')
    B.cylinder(name+' aluminum wheel hub',(x-width*.55,y,z),(x+width*.55,y,z),r*.49,'aluminum',parent,segments=40)
    for side in [-1,1]:
        xx=x+side*width*.57
        B.cylinder(name+' brake face '+str(side),(xx-.006,y,z),(xx+.006,y,z),r*.39,'titanium',parent,segments=36)
        B.torus(name+' wheel rim '+str(side),(xx,y,z),r*.45,.014,'hydraulic chrome',parent,segments=40,sides=8)
        B.cylinder(name+' axle cap '+str(side),(xx-.015,y,z),(xx+.015,y,z),r*.13,'aluminum',parent,segments=24)
        for j in range(8):
            a=2*pi*j/8;yy=y+r*.31*cos(a);zz=z+r*.31*sin(a)
            B.cylinder(name+' brake bolt '+str((side,j)),(xx,yy,zz),(xx+side*.015,yy,zz),.014,'hydraulic chrome',parent,segments=10)

def gear():
    par=B.GROUP['Landing_Gear']
    for side in [-1,1]:
        rig=B.empty('F22 | Main landing gear retract pivot '+str(side),par,location=(side*1.51,2.65,1.65))
        GEAR_RIGS.append((rig,side,'main'))
        x=side*1.51;y=3.06
        tire('F22 | Main wheel '+str(side),(x,y,.481),.476,.292,rig)
        B.cylinder('F22 | Main strut oleo barrel '+str(side),(x,2.66,1.63),(x,2.87,.92),.072,'aluminum',rig)
        B.cylinder('F22 | Main chrome shock piston '+str(side),(x,2.87,.96),(x,2.98,.59),.045,'hydraulic chrome',rig)
        B.cylinder('F22 | Main wheel spindle '+str(side),(x-side*.19,y,.481),(x+side*.23,y,.481),.072,'aluminum',rig)
        B.box('F22 | Main gear lower fork '+str(side),(x-side*.14,2.99,.59),(.075,.24,.25),'aluminum',rig,'systems',.018)
        a=(x+side*.094,2.79,1.23);b=(x+side*.14,3.05,1.00);c=(x+side*.087,2.92,.76)
        for j,(aa,bb) in enumerate([(a,b),(b,c)]):B.cylinder('F22 | Main torque scissor '+str((side,j)),aa,bb,.024,'titanium',rig)
        for j,p in enumerate([a,b,c]):B.cylinder('F22 | Main scissor hinge '+str((side,j)),(p[0]-.035,p[1],p[2]),(p[0]+.035,p[1],p[2]),.035,'hydraulic chrome',rig,segments=16)
        B.cylinder('F22 | Main diagonal drag brace '+str(side),(x-side*.30,2.52,1.54),(x,2.82,1.05),.043,'aluminum',rig)
        B.cylinder('F22 | Main retract actuator housing '+str(side),(x+side*.18,2.55,1.54),(x+side*.18,2.78,1.08),.042,'titanium',rig)
        B.cylinder('F22 | Main retract hydraulic ram '+str(side),(x+side*.18,2.78,1.08),(x+side*.18,2.98,.91),.022,'hydraulic chrome',rig)
        B.line('F22 | Main wheel flexible brake hose '+str(side),[(x-side*.1,2.68,1.6),(x-side*.10,2.82,1.10),(x-side*.12,3.04,.71),(x-side*.18,3.11,.52)],.012,'cable graphite',rig,coll='systems')
        B.box('F22 | Main gear well roof '+str(side),(x,2.8,1.60),(.67,1.75,.032),'bay liner',par,'systems',.002)
        for j in range(5):B.box('F22 | Main gear well rib '+str((side,j)),(x,2.1+j*.32,1.57),(.66,.031,.072),'aluminum',par,'systems',.002)
        door=B.empty('F22 | Main gear door hinge '+str(side),par,location=(side*1.845,2.8,1.41))
        outline=[(side*1.84,1.91,1.42),(side*1.15,2.08,1.39),(side*1.15,3.56,1.40),(side*1.84,3.71,1.46)]
        B.prism('F22 | Main gear hinged well door '+str(side),outline,.035,'RAM gray',door,bevel=.005)
        for j in range(4):B.box('F22 | Main gear door stiffener '+str((side,j)),(side*1.52,2.18+j*.38,1.46),(.54,.03,.028),'bay liner',door,'systems',.002)
        door.rotation_euler.y=-side*1.27;GEAR_DOORS.append((door,side,1.27))
    rig=B.empty('F22 | Nose landing gear retract pivot',par,location=(0,-5.60,1.48));GEAR_RIGS.append((rig,0,'nose'))
    tire('F22 | Nose wheel',(0,-5.97,.316),.312,.195,rig)
    B.cylinder('F22 | Nose oleo upper cylinder',(0,-5.58,1.46),(0,-5.82,.79),.056,'aluminum',rig)
    B.cylinder('F22 | Nose gear polished piston',(0,-5.82,.86),(0,-5.88,.53),.036,'hydraulic chrome',rig)
    for side in [-1,1]:
        B.cylinder('F22 | Nose fork leg '+str(side),(side*.12,-5.88,.62),(side*.12,-5.97,.316),.033,'aluminum',rig)
        B.cylinder('F22 | Nose axle '+str(side),(0,-5.97,.316),(side*.135,-5.97,.316),.042,'titanium',rig)
        B.cylinder('F22 | Nose drag brace '+str(side),(side*.09,-5.34,1.40),(side*.09,-5.79,.83),.025,'aluminum',rig)
    B.cylinder('F22 | Nose steering actuator',(-.10,-5.76,1.02),(.10,-5.76,1.02),.038,'aluminum',rig)
    B.line('F22 | Nose gear torque linkage',[(.065,-5.7,1.13),(.07,-5.92,.90),(.065,-5.84,.68)],.019,'titanium',rig)
    B.line('F22 | Nose wheel hydraulic hose',[(-.07,-5.61,1.39),(-.08,-5.76,1.06),(-.08,-5.85,.74),(-.10,-5.95,.38)],.009,'cable graphite',rig,coll='systems')
    B.box('F22 | Nose gear well liner',(0,-5.85,1.61),(.49,1.48,.025),'bay liner',par,'systems',.002)
    B.box('F22 | Nose taxi light bracket',(0,-5.875,.75),(.12,.09,.12),'titanium',rig,'systems',.01)
    B.cylinder('F22 | Nose taxi light',(0,-5.942,.75),(0,-5.962,.75),.049,'white light',rig,segments=24)
    for side in [-1,1]:
        door=B.empty('F22 | Nose gear door hinge '+str(side),par,location=(side*.275,-5.85,1.22))
        pp=[(side*.275,-6.64,1.23),(side*.017,-6.58,1.23),(side*.017,-5.08,1.19),(side*.275,-5.11,1.19)]
        B.prism('F22 | Nose gear well door '+str(side),pp,.026,'RAM gray',door,bevel=.004)
        door.rotation_euler.y=-side*1.30;GEAR_DOORS.append((door,side,1.30))
    print('F22_GEAR: single nose wheel, two main wheels, oleos, scissor links, brakes, hoses and retract pivots')

def text(name,body,location,size,mat,parent=None,basis=None,coll='details'):
    ids=[i.identifier for i in bpy.data.curves.bl_rna.functions['new'].parameters['type'].enum_items]
    cu=bpy.data.curves.new(name,next(x for x in ids if x=='FONT'));cu.body=body;cu.size=size;cu.space_character=1.12
    cu.extrude=.0008;cu.resolution_u=6;cu.materials.append(B.MAT[mat])
    ob=B.link(bpy.data.objects.new(name,cu),coll,parent)
    ob.location=location
    if basis is not None:ob.rotation_euler=basis.to_euler()
    return ob

def markings():
    par=B.GROUP['Sensors_and_Markings']
    for side in [-1,1]:
        # Tail codes use the outward-facing fin plane and subtle charcoal paint.
        xx=Vector((0,side,0));yy=Vector((side*.342,0,.94));normal=xx.cross(yy)
        basis=Matrix((xx,yy,normal)).transposed()
        def finloc(y,z):return (side*(1.43+(z-2.43)*.364+.052),y,z)
        text('F22 | Tail code FF '+str(side),'FF',finloc(6.17 if side==1 else 7.64,3.79),.51,'stencil gray',B.GROUP['Vertical_Tails'],basis)
        text('F22 | Tail squadron '+str(side),'94 FS',finloc(6.26 if side==1 else 7.46,3.42),.177,'stencil gray',B.GROUP['Vertical_Tails'],basis)
        text('F22 | Tail aircraft serial '+str(side),'AF  00\n  122',finloc(6.58 if side==1 else 7.44,2.99),.115,'stencil gray',B.GROUP['Vertical_Tails'],basis)
        x,y,z=B.wing_point(side,.73,.26,.025)
        B.cylinder('F22 | Wing navigation light '+str(side),(side*6.73,2.92,2.02),(side*6.73,3.03,2.02),.046,'port red' if side==-1 else 'starboard green',par,'details',24)
        # Flush sensor windows on nose chines; no F-35-style chin turret.
        yy=-7.46;ww=B.width(yy)
        pp=[(side*ww*.84,yy-.20,B.body_top(side*ww*.84,yy-.20)+.008),(side*ww*.90,yy-.12,B.body_top(side*ww*.90,yy-.12)+.008),(side*ww*.90,yy+.14,B.body_top(side*ww*.90,yy+.14)+.008),(side*ww*.79,yy+.05,B.body_top(side*ww*.79,yy+.05)+.008)]
        B.surface('F22 | Flush nose sensor window '+str(side),pp,'cockpit charcoal',par)
        # A restrained, low-visibility US star-and-bars painted on each wing.
        f0=.58;u0=.38;c=Vector(B.wing_point(side,f0,u0,.02));r=.23
        star=[]
        for j in range(10):
            a=pi/2+2*pi*j/10;rr=r if j%2==0 else r*.40
            xp=c.x+rr*cos(a);yp=c.y+rr*sin(a)
            ff=(abs(xp)-1.43)/5.37;lead=-2.15+5.03*ff;trail=5.33-1.08*ff;uu=(yp-lead)/(trail-lead)
            star.append((ff,uu))
        B.wing_patch('F22 | Low visibility national star '+str(side),side,star,'stencil gray',par,.019)
        for sign in [-1,1]:
            pp=[]
            for dx,dy in [(sign*.24,-.063),(sign*.49,-.063),(sign*.49,.063),(sign*.24,.063)]:
                xx=c.x+dx;yy=c.y+dy;ff=(abs(xx)-1.43)/5.37;le=-2.15+5.03*ff;tr=5.33-1.08*ff;pp.append((ff,(yy-le)/(tr-le)))
            B.wing_patch('F22 | Low visibility insignia bar '+str((side,sign)),side,pp,'stencil gray',par,.019)
        for j in range(8):
            y=.20+j*.21;x=side*.49;z=B.body_top(x,y)+.015
            B.line('F22 | Dorsal cooling slot '+str((side,j)),[(x-.15,y,z),(x+.15,y,z)],.010,'intake interior',par)
    # Dorsal aligned RAM access covers are sampled over the blended skin.
    panels=[([(-.33,-3.47),(.33,-3.47),(.40,-2.85),(.22,-2.6),(-.22,-2.6),(-.40,-2.85)],'RAM light'),
            ([(-.29,.33),(.29,.33),(.35,1.40),(.18,1.58),(-.18,1.58),(-.35,1.40)],'RAM dark'),
            ([(-.29,2.4),(.29,2.4),(.38,3.86),(.20,4.14),(-.20,4.14),(-.38,3.86)],'RAM light'),
            ([(-.24,5.0),(.24,5.0),(.30,6.2),(.12,6.48),(-.12,6.48),(-.30,6.2)],'RAM dark')]
    for j,(outline,mat) in enumerate(panels):
        B.projected_patch('F22 | Dorsal aligned RAM cover '+str(j),outline,lambda x,y:(x,y,B.body_top(x,y)+.012),mat,par,12)
        pp=[]
        for a,b in zip(outline,outline[1:]+outline[:1]):
            for i in range(8):
                t=i/8;x=a[0]*(1-t)+b[0]*t;y=a[1]*(1-t)+b[1]*t;pp.append((x,y,B.body_top(x,y)+.015))
        B.line('F22 | Dorsal access joint '+str(j),pp,.004,'panel seam',par,True)
    for side in [-1,1]:
        for y0 in [2.8,4.6]:
            pts=[(side*x,y) for x,y in [(1.1,y0),(1.54,y0-.20),(1.82,y0+.08),(1.76,y0+.78),(1.35,y0+1.00),(1.08,y0+.72)]]
            B.projected_patch('F22 | Engine maintenance RAM patch '+str((side,y0)),pts,lambda x,y:(x,y,B.body_top(x,y)+.014),'RAM light',par,12)
    B.box('F22 | Dorsal formation light',(0,-2.69,2.39),(.20,.055,.014),'hazard amber',par,'details',.006)
    print('F22_DETAILS: aligned panels, maintenance seams, dorsal vents, sensors, lights and low-visibility markings')

def run():
    repair_initial_surfaces();intakes();propulsion();bays();gear();markings();B.viewport()

if __name__=='__main__':run()
