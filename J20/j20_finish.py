# Final mechanical parts, surface definition, cameras and packed references.

def tire(name,x,y,z,r,width):
    # Broad rounded tire profile, hollow in the middle for the metal wheel hub.
    sections=[(-.50,.68),(-.50,.80),(-.44,.94),(-.28,.995),
              (0,1),(.28,.995),(.44,.94),(.50,.80),(.50,.68),(.29,.61),(-.29,.61)]
    rings=[]
    for yf,rf in sections:
        rings.append([(x+rf*r*cos(2*pi*i/64),y+yf*width,z+rf*r*sin(2*pi*i/64)) for i in range(64)])
    ob=loft(name,rings,'rubber','Landing gear',False,True)
    # Join the last toroidal section back to the first.
    n=64; start=(len(sections)-1)*n
    bm=bmesh.new(); bm.from_mesh(ob.data); bm.verts.ensure_lookup_table()
    for i in range(n): bm.faces.new([bm.verts[start+i],bm.verts[start+(i+1)%n],bm.verts[(i+1)%n],bm.verts[i]])
    bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces)); bm.to_mesh(ob.data); bm.free()
    cylinder(name+' magnesium hub',(x,y-width*.51,z),(x,y+width*.51,z),r*.64,'gear','Landing gear',48)
    for side in [-1,1]:
        yy=y+side*width*.515
        cylinder(name+' brake face '+str(side),(x,yy,z),(x,yy+side*.014,z),r*.44,'steel','Landing gear',40)
        cylinder(name+' axle cap '+str(side),(x,yy+side*.015,z),(x,yy+side*.041,z),r*.16,'gear','Landing gear',24)
        for k in range(8):
            a=2*pi*k/8; xx=x+r*.33*cos(a); zz=z+r*.33*sin(a)
            cylinder(name+' hub fastener '+str(side)+' '+str(k),(xx,yy+side*.017,zz),(xx,yy+side*.027,zz),r*.033,'chrome','Landing gear',8)
    for offset in [-.21,0,.21]:
        pts=[(x+r*1.003*cos(2*pi*i/96),y+offset*width,z+r*1.003*sin(2*pi*i/96)) for i in range(96)]
        line(name+' tread channel '+str(offset),pts,.004,'seal','Landing gear',True)
    return ob

def build_gear():
    cut(HULL,box('Nose gear well cutter',(-6.52,0,1.73),(1.38,.69,.56),None,'Landing gear'),'Nose gear bay')
    box('Nose well shadow ceiling',(-6.52,0,1.965),(1.32,.64,.021),'dark','Landing gear')
    for side,sgn in [('PORT',-1),('STARBOARD',1)]:
        cut(HULL,box(side+' main well cutter',(2.65,sgn*1.22,1.66),(2.3,.76,.57),None,'Landing gear'),side+' main gear bay')
        box(side+' main bay shadow ceiling',(2.65,sgn*1.22,1.919),(2.23,.70,.025),'dark','Landing gear')
        line(side+' main well frame',[(1.50,sgn*.84,1.674),(3.80,sgn*.84,1.642),(3.80,sgn*1.60,1.75),(1.50,sgn*1.60,1.79)],.018,'gear','Landing gear',True)
        a=(2.49,sgn*1.26,1.79); b=(2.86,sgn*1.59,1.04); c=(3.08,sgn*1.72,.57)
        cylinder(side+' gear upper oleo',a,b,.095,'gear','Landing gear',24)
        cylinder(side+' chrome telescopic piston',b,c,.067,'chrome','Landing gear',24)
        cylinder(side+' lower leg socket',(3.01,sgn*1.68,.73),c,.099,'gear','Landing gear',24)
        cylinder(side+' wheel axle',c,(3.08,sgn*1.94,.50),.087,'steel','Landing gear',24)
        cylinder(side+' gear trunnion',(2.49,sgn*1.06,1.79),(2.49,sgn*1.47,1.79),.16,'steel','Landing gear',24)
        cylinder(side+' gear diagonal brace',(1.68,sgn*1.05,1.80),(2.89,sgn*1.65,.88),.037,'gear','Landing gear',20)
        cylinder(side+' brace hinge',(2.25,sgn*1.42,1.39),(2.35,sgn*1.49,1.31),.065,'steel','Landing gear',16)
        for dy in [-.05,.05]:
            line(side+' torque scissors '+str(dy),[(2.92,sgn*(1.56+dy),1.02),(3.13,sgn*(1.62+dy),.88),(3.01,sgn*(1.69+dy),.73)],.025,'gear','Landing gear')
        line(side+' flexible brake hose',[(2.50,sgn*1.37,1.75),(2.68,sgn*1.49,1.44),(2.86,sgn*1.67,.89),(3.02,sgn*1.79,.54)],.010,'seal','Landing gear')
        tire(side+' main landing wheel',3.08,sgn*1.94,.505,.495,.33)
        door=[(1.55,sgn*1.62,1.77),(3.73,sgn*1.63,1.71),(3.49,sgn*1.75,1.11),(1.75,sgn*1.76,1.17)]
        plate(side+' hanging main bay door',door,.050,'skin','Landing gear',normal=(0,sgn*1,.18))
        inner=[(x,y-sgn*.028,z) for x,y,z in door]
        mesh(side+' main door dark inner face',inner,[(0,1,2,3)],'gear','Landing gear')
        line(side+' bay door interior brace',[(1.77,sgn*1.61,1.67),(3.30,sgn*1.66,1.24),(3.51,sgn*1.60,1.60)],.018,'steel','Landing gear')
        door=[(-7.14,sgn*.345,1.82),(-5.98,sgn*.345,1.80),(-6.05,sgn*.44,1.30),(-7.02,sgn*.44,1.30)]
        plate(side+' nose bay door',door,.033,'skin','Landing gear',normal=(0,sgn*1,.15))
    cylinder('Nose upper oleo',(-6.75,0,1.91),(-6.62,0,1.03),.073,'gear','Landing gear')
    cylinder('Nose polished piston',(-6.62,0,1.12),(-6.48,0,.55),.046,'chrome','Landing gear')
    cylinder('Nose leg diagonal brace',(-5.94,0,1.85),(-6.60,0,.94),.027,'steel','Landing gear')
    cylinder('Nose wheel axle',(-6.43,-.27,.315),(-6.43,.27,.315),.048,'steel','Landing gear')
    for s in [-1,1]:
        cylinder('Nose fork '+str(s),(-6.49,s*.105,.65),(-6.43,s*.20,.315),.032,'gear','Landing gear',20)
        tire('Nose wheel '+str(s),-6.43,s*.15,.315,.305,.135)
    line('Nose torque link',[(-6.63,-.09,1.02),(-6.81,-.10,.81),(-6.53,-.10,.64)],.02,'gear','Landing gear')
    line('Nose brake hose',[(-6.74,.09,1.67),(-6.70,.13,1.13),(-6.58,.16,.65),(-6.41,.23,.36)],.008,'seal','Landing gear')

def body_line(name, coords, upper=True, radius=.007, mat='seam',close=False):
    pts=[hull_surface(x,f,upper,.007) for x,f in coords]
    return line(name,pts,radius,mat,'Surface details',close)

def project_points(ob,points,normal):
    bpy.context.view_layer.update()
    eo=ob.evaluated_get(bpy.context.evaluated_depsgraph_get())
    n=Vector(normal).normalized(); output=[]
    for p in points:
        hit,loc,nrm,index=eo.ray_cast(Vector(p)+n*.55,-n,distance=1.1)
        output.append(tuple(loc+n*.009) if hit else p)
    return output

def build_panels():
    # Discrete service panels and angular low-observable edge coatings.
    body_line('Radome circumferential joint',[( -8.34,f) for f in TOP_F],True,.010)
    body_line('Radome lower joint',[(-8.34,f) for f in reversed(TOP_F)],False,.010)
    for s in [-1,1]:
        body_line('Nose chine '+str(s),[(x,s*.975) for x in [-9.80,-9.35,-8.65,-7.8,-6.85,-5.85]],True,.005)
        body_line('Cockpit side service door '+str(s),[(-7.47,s*.75),(-6.93,s*.75),(-6.81,s*.95),(-7.42,s*.95)],True,.007,close=True)
        body_line('Nose avionics lower access '+str(s),[(-8.22,s*.4),(-7.68,s*.45),(-7.34,s*.81),(-8.00,s*.8)],False,.006,close=True)
        body_line('Chine shoulder longitudinal joint '+str(s),[(x,s*.58) for x in [-4.70,-3.85,-2.50,-1.2,0,1.6,3.30,4.9]],True,.006)
        body_line('Dorsal access panel '+str(s),[(-3.61,s*.10),(-1.83,s*.10),(-1.67,s*.40),(-3.40,s*.40)],True,.007,close=True)
        body_line('Central service panel '+str(s),[(.38,s*.13),(1.94,s*.13),(2.14,s*.46),(.66,s*.46)],True,.007,close=True)
        for x in [-4.53,-.86,3.27,5.23,7.08]:
            body_line('Fuselage partial transverse seam '+str(s)+' '+str(x),[(x,s*.02),(x-.08,s*.3),(x-.15,s*.55),(x-.21,s*.77)],True,.006)
    # Centerline belly bay outline with stepped/sawtooth corners.
    outline=[(-3.0,-.36),(-2.78,-.53),(-2.57,-.46),(-2.36,-.53),(3.38,-.53),(3.60,-.38),(3.42,-.26),(3.62,0),
             (3.42,.26),(3.60,.38),(3.38,.53),(-2.36,.53),(-2.57,.46),(-2.78,.53),(-3.0,.36)]
    body_line('Ventral main bay sawtooth perimeter',outline,False,.009,close=True)
    body_line('Ventral main bay center seam',[(-2.82,0),(3.48,0)],False,.007)
    # Faceted electro-optical chin fairing, with dark angled glass.
    p=[(-7.93,-.22,1.89),(-7.93,.22,1.89),(-7.50,.31,1.60),(-6.98,.25,1.73),(-6.98,-.25,1.73),(-7.50,-.31,1.60)]
    fair=mesh('Faceted chin sensor housing',p+ [(-7.43,0,1.87)],[(0,1,2,5),(2,3,4,5),(0,5,6),(1,6,2),(3,6,4),(0,6,1),(3,2,6),(4,6,5)],'edge','Surface details')
    mesh('Chin sensor forward optical window',[(-7.924,-.175,1.872),(-7.924,.175,1.872),(-7.56,.225,1.636),(-7.56,-.225,1.636)],[(0,1,2,3)],'sensor','Surface details')
    for side,sgn in [('PORT',-1),('STARBOARD',1)]:
        # Leading-edge finish is intentionally narrow at this model scale.
        line(side+' wing leading edge coating',[wing_pt(y,.022,sgn,.004) for y in [1.28,1.55,2,2.5,3.1,3.8,4.5,5.2,5.85,6.44]],.021,'edge')
        line(side+' wing trailing edge',[wing_pt(y,.997,sgn,.005) for y in [1.25,1.55,2,2.5,3.1,3.8,4.5,5.2,5.85,6.44]],.012,'edge')
        for part,ya,yb,c in [('Inboard flaperon',1.85,3.72,.80),('Outboard aileron',3.84,6.18,.77)]:
            ys=[ya+(yb-ya)*i/8 for i in range(9)]; cs=[c,.86,.93,.995]
            verts=[wing_pt(y,cc,sgn,.006) for y in ys for cc in cs]; faces=[]
            for j in range(len(ys)-1):
                for i in range(3):
                    a=j*4+i; faces.append((a,a+1,a+5,a+4))
            panel=mesh(side+' '+part+' upper panel',verts,faces,'skin','Wings & control surfaces',True)
            pts=[wing_pt(y,c,sgn,.013) for y in ys]
            pts += [wing_pt(yb,cc,sgn,.012) for cc in [.88,.997]]
            pts += [wing_pt(y,.997,sgn,.012) for y in reversed(ys)]
            pts += [wing_pt(ya,.88,sgn,.012)]
            line(side+' '+part+' panel seal',pts,.009,'seam',close=True)
        for y in [2.55,4.58,5.9]:
            line(side+' wing transverse panel '+str(y),[wing_pt(y,cc,sgn,.009) for cc in [.025,.08,.22,.45,.66,.76]],.006)
        line(side+' inner spar panel',[wing_pt(y,.29,sgn,.009) for y in [1.55,2.0,2.5,3.1,3.8,4.5,5.2,5.85,6.40]],.005)
        line(side+' outer wing access door',[wing_pt(y,c,sgn,.011) for y,c in [(5.25,.25),(5.65,.25),(5.65,.42),(5.25,.42)]],.007,close=True)
        wingtip=wing_pt(6.435,.70,sgn,.013)
        cylinder(side+' wingtip position light',(wingtip[0]-.10,wingtip[1],wingtip[2]),(wingtip[0]+.10,wingtip[1],wingtip[2]),.035,'nav_red' if sgn<0 else 'nav_green','Surface details',16)
        # Separate rudder panel borders on the outward face of each canted fin.
        fin=SCN.objects['J20 | '+side+' outward canted vertical tail']
        normal=(0,sgn*.924,-.382)
        def fp(t,c):
            le=4.88+2.24*t; te=8.56+.08*t
            yy=(1.61+1.06*t)*(1-c)+(1.94+.85*t)*c
            return (le*(1-c)+te*c,sgn*yy,2.52+2.51*t)
        pts=[fp(t,.78) for t in [.055,.25,.5,.75,.96]]+[fp(.96,.98),fp(.055,.98)]
        line(side+' rudder hinge and perimeter',project_points(fin,pts,normal),.008,'seam',close=True)
        pts=[fp(.83,c) for c in [.03,.30,.55,.76]]
        line(side+' vertical tail dielectric tip band',project_points(fin,pts,normal),.017,'edge')
        # Canard inset panel, projected onto the diamond airfoil surface.
        can=SCN.objects['J20 | '+side+' all moving canard']
        pts=[(-5.04,sgn*1.47,2.76),(-4.0,sgn*2.94,2.68),(-3.53,sgn*2.94,2.68),(-3.18,sgn*1.57,2.73)]
        line(side+' canard inset perimeter',project_points(can,pts,(0,0,1)),.007,'seam',close=True)
        # Flush louver and engine service outlines.
        for k in range(9):
            x=3.86+.066*k
            pts=[hull_surface(x,sgn*f,True,.018) for f in [.29,.48]]
            line(side+' dorsal ventilation louver %02d'%k,pts,.014,'dark')
        for x,rr in [(5.70,.77),(6.70,.74),(7.85,.689),(8.63,.65)]:
            pts=[(x,sgn*.85+rr*cos(a),2.08+rr*.93*sin(a)+.006) for a in [pi*.17+i*pi*.66/32 for i in range(33)]]
            line(side+' nacelle transverse seam '+str(x),pts,.007,'seam')
        for f in [.77,.91]:
            body_line(side+' aft fuselage longitudinal seam '+str(f),[(x,sgn*f) for x in [4.93,6.3,7.50,8.40]],True,.006)

def camera(name,loc,target,ortho=None,lens=50):
    data=bpy.data.cameras.new('J20 • '+name)
    ob=bpy.data.objects.new('J20 | Camera '+name,data)
    C['Studio'].objects.link(ob)
    ob.location=loc
    ob.rotation_euler=(Vector(target)-Vector(loc)).to_track_quat('-Z','Y').to_euler()
    data.lens=lens
    if ortho:
        enum_set(data,'type','ORTHO'); data.ortho_scale=ortho
    data.clip_end=250
    return ob

def light(name,loc,target,energy,size,color):
    data=bpy.data.lights.new('J20 • '+name,'AREA')
    data.energy=energy; data.color=color; data.size=size
    ob=bpy.data.objects.new('J20 | '+name,data); C['Studio'].objects.link(ob)
    ob.location=loc
    ob.rotation_euler=(Vector(target)-Vector(loc)).to_track_quat('-Z','Y').to_euler()
    return ob

def finish_scene():
    world=bpy.data.worlds.new('J20 | cool studio atmosphere'); world.use_nodes=True
    bg=next(n for n in world.node_tree.nodes if n.type=='BACKGROUND')
    bg.inputs[0].default_value=(.19,.24,.32,1); bg.inputs[1].default_value=.45
    SCN.world=world
    box('Studio ground',(0,0,-.065),(200,200,.10),'ground','Studio',0)
    light('Large soft key',(-10,-9,16),(0,0,0),3700,12,(.83,.90,1.0))
    light('Broad overhead',(3,2,18),(0,0,0),4300,11,(1.0,.96,.88))
    light('Tail rim',(12,8,10),(3,0,2),3300,9,(.70,.82,1.0))
    light('Nose soft fill',(-12,10,6),(-4,0,2),1800,8,(.88,.93,1.0))
    hero=camera('01 FRONT THREE QUARTER',(-23,-26,16.5),(-.4,0,2.05),None,54)
    camera('02 REAR THREE QUARTER',(23,-25,14),(1,0,2),None,54)
    camera('03 TOP ORTHOGRAPHIC',(0,0,36),(0,0,0),23.0)
    camera('04 PORT SIDE ORTHOGRAPHIC',(0,-36,2.6),(0,0,2.6),23.0)
    camera('05 FRONT ORTHOGRAPHIC',(-36,0,2.65),(0,0,2.65),16.0)
    camera('06 REAR ORTHOGRAPHIC',(36,0,2.65),(0,0,2.65),16.0)
    SCN.camera=hero
    SCN.render.filepath=os.path.join(OUT,'J20_front_preview.png')
    # The supplied illustrations travel with the .blend file as packed images.
    refs=[r'C:\Users\15077\AppData\Local\Temp\codex-clipboard-ac98af39-1ddd-49bc-821b-910b0421077a.png',
          r'C:\Users\15077\AppData\Local\Temp\codex-clipboard-a6254615-79fd-4a83-ad6a-6192f3bfef47.png']
    for i,path in enumerate(refs):
        if os.path.isfile(path):
            img=bpy.data.images.load(path,check_existing=False); img.name='J20 | User design reference '+str(i+1); img.pack()
            ob=bpy.data.objects.new('J20 | Packed reference '+str(i+1),None)
            C['References'].objects.link(ob); enum_set(ob,'empty_display_type','IMAGE'); ob.data=img
            ob.empty_display_size=22; ob.hide_render=True; ob.hide_set(True)
    C['References'].hide_render=True
    C['References'].hide_viewport=True
    # Keep render furniture out of the normal modeling viewport.
    for ob in C['Studio'].objects:
        if ob.type != 'CAMERA': ob.hide_set(True)
    readme=bpy.data.texts.new('J20_README_模型说明.txt')
    readme.write('歼-20参考外观模型\n\n根据用户提供的两张多视图设计插画重建。用于视觉展示和继续建模；比例为参考图近似重建，未按工程图校准。\n\nX为机身长度轴，机头朝-X；Y为翼展，Z朝上。主体尺寸约20.4×12.9×5.0模型单位。\n\n集合：Airframe机身、Wings & control surfaces翼面、Cockpit座舱、Intakes进气道、Engines发动机喷口、Landing gear起落架、Surface details细节、Studio摄影棚、References打包参考图。\n\n部件为分离网格和曲线，材质节点可编辑。透明座舱内有单座座椅和仪表；进气道和喷口有凹入内壁。起落架处于放下状态。机体蒙皮与喷口不是流体或结构分析网格。\n\n相机01为前侧展示，02为后侧展示，03—06为正交视图。Studio物体在视口中隐藏但参与渲染；References默认隐藏，可在大纲中打开。\n\n迷彩采用统一坐标的程序节点，修改AIRCRAFT ROOT变换可移动整架飞机。无骨骼、动画或碰撞体；翼面上舵面分缝属于外观细节。\n')
    frame_view()
    for area in bpy.context.screen.areas:
        if area.type=='VIEW_3D':
            area.spaces.active.region_3d.view_distance=22
    bpy.context.view_layer.update()
    # A scene dependency snapshot; use save_as_mainfile for the final interactive project.
    path=os.path.join(OUT,'J20_参考建模.blend')
    bpy.data.libraries.write(path,{SCN},fake_user=True,compress=True)
    print(json.dumps({'saved':path,'objects':len(SCN.objects),'mesh_vertices':sum(len(o.data.vertices) for o in SCN.objects if o.type=='MESH'),'packed_references':len([o for o in C['References'].objects]),'cameras':6},ensure_ascii=False))

def build_finish():
    build_gear()
    build_panels()
    finish_scene()
