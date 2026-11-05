"""QX150 display miniature. All geometry coordinates are millimetres.

Print parts are volume-unioned before exact mating bores are cut. STL files
contain applied geometry in millimetres, centred in XY with the bed at Z=0.
Original research UAV data are read-only inputs.
"""
import bpy, bmesh, math, json, os, struct
from math import sin, cos, pi, radians
from mathutils import Vector, Matrix
OUT=r'E:\blender建模\Quadrotor_UAV\Print_150mm'
os.makedirs(os.path.join(OUT,'STL'),exist_ok=True)
SOURCE=bpy.data.scenes['QX-450 | Research Quadrotor']
bpy.context.window.scene=SOURCE
SOURCE.frame_set(1)
source_deps=bpy.context.evaluated_depsgraph_get()
source_hull=bpy.data.objects['Body | removable alloy upper fairing']
hull_data=bpy.data.meshes.new_from_object(source_hull.evaluated_get(source_deps),depsgraph=source_deps)
hull_verts=[source_hull.matrix_world@v.co for v in hull_data.vertices]
hull_faces=[tuple(p.vertices) for p in hull_data.polygons]
bpy.data.meshes.remove(hull_data)

def enum_set(obj,prop,value):
    valid=[x.identifier for x in obj.bl_rna.properties[prop].enum_items]
    if value in valid:setattr(obj,prop,value);return True
    return False

def socket(sockets,identifier):
    return next(s for s in sockets if s.identifier==identifier)

def material(name,color):
    m=bpy.data.materials.new('P150 | '+name);m.use_nodes=True;m.diffuse_color=(*color,1)
    p=next(n for n in m.node_tree.nodes if n.type=='BSDF_PRINCIPLED')
    socket(p.inputs,'Base Color').default_value=(*color,1)
    socket(p.inputs,'Roughness').default_value=.43
    return m

MAT={
 'black':material('Graphite PLA',(.055,.067,.078)),
 'ivory':material('Ivory PLA',(.74,.77,.75)),
 'silver':material('Silver paint',(.30,.35,.38)),
 'copper':material('Copper paint',(.48,.18,.062)),
 'orange':material('Orange paint',(.88,.25,.028)),
 'lens':material('Lens paint',(.012,.042,.050)),
 'plate':material('Build plate preview',(.12,.17,.21))}
previous=bpy.app.driver_namespace.get('P150_BUILD')
if previous:
    for obj in list(previous['parts'].values()):
        data=obj.data;bpy.data.objects.remove(obj,do_unlink=True)
        if data.users==0:bpy.data.meshes.remove(data)
    bpy.data.scenes.remove(previous['scene'])
    bpy.data.collections.remove(previous['collection'])
SC=bpy.data.scenes.new('QX150 | Assembled display')
bpy.context.window.scene=SC
enum_set(SC.unit_settings,'system','METRIC');SC.unit_settings.scale_length=.001
enum_set(SC.unit_settings,'length_unit','MILLIMETERS')
COL=bpy.data.collections.new('P150 | Printed assembly');SC.collection.children.link(COL)
TMP=bpy.data.collections.new('P150 | Temporary construction');SC.collection.children.link(TMP)
PARTS={};TEMP=[];INSTANCES=[];REPORT=[]
IDENTITY=Matrix.Identity(4)

def mesh(name,verts,faces,col=TMP):
    me=bpy.data.meshes.new(name+' | mesh');me.from_pydata(verts,[],faces);me.update()
    bm=bmesh.new();bm.from_mesh(me);bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces));bm.to_mesh(me);bm.free()
    ob=bpy.data.objects.new(name,me);col.objects.link(ob)
    if col==TMP:TEMP.append(ob)
    return ob

def extrude(name,outline,z0,z1):
    n=len(outline);v=[(x,y,z) for z in [z0,z1] for x,y in outline]
    f=[tuple(reversed(range(n))),tuple(range(n,2*n))]
    f.extend((i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n))
    return mesh(name,v,f)

def box(name,loc,size):
    x,y,z=[s/2 for s in size]
    vs=[(-x,-y,-z),(-x,-y,z),(-x,y,-z),(-x,y,z),(x,-y,-z),(x,-y,z),(x,y,-z),(x,y,z)]
    fs=[(0,4,6,2),(1,3,7,5),(0,1,5,4),(2,6,7,3),(0,2,3,1),(4,5,7,6)]
    return mesh(name,[tuple(Vector(v)+Vector(loc)) for v in vs],fs)

def cylinder(name,loc,r,h,axis=(0,0,1),n=64):
    rot=Vector(axis).to_track_quat('Z','Y').to_matrix()
    v=[tuple(rot@Vector((r*cos(i*2*pi/n),r*sin(i*2*pi/n),z))+Vector(loc)) for z in [-h/2,h/2] for i in range(n)]
    f=[tuple(reversed(range(n))),tuple(range(n,2*n))]+[(i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n)]
    return mesh(name,v,f)

def tube(name,a,b,r):
    a,b=Vector(a),Vector(b)
    return cylinder(name,(a+b)/2,r,(b-a).length,b-a,48)

def contour(w,l,c):
    x,y=w/2,l/2
    return [(-x+c,-y),(x-c,-y),(x,-y+c),(x,y-c),(x-c,y),(-x+c,y),(-x,y-c),(-x,-y+c)]

def loft(name,rings):
    v=[(x,y,z) for w,l,c,z in rings for x,y in contour(w,l,c)];f=[]
    for k in range(len(rings)-1):
        for i in range(8):f.append((k*8+i,k*8+(i+1)%8,(k+1)*8+(i+1)%8,(k+1)*8+i))
    f += [tuple(reversed(range(8))),tuple(range(len(v)-8,len(v)))]
    return mesh(name,v,f)

def d_beam(name,a,b,r=2.7):
    a,b=Vector(a),Vector(b)
    d=(b-a).normalized();side=Vector((-d.y,d.x,0))
    cross=[(-r,47),(r,47),(r,48.5)]
    cross += [(r*cos(i*pi/16),48.5+r*sin(i*pi/16)) for i in range(1,17)]
    n=len(cross)
    v=[tuple(Vector((point.x,point.y,z))+side*t) for point in [a,b] for t,z in cross]
    f=[tuple(reversed(range(n))),tuple(range(n,2*n))]+[(i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n)]
    return mesh(name,v,f)

def capsule_yz(name,a,b,r,x=32.2,thick=3.2):
    # Identical planar side frames; the second is a 180-degree Z rotation.
    ay,az=a;by,bz=b;angle=math.atan2(bz-az,by-ay)
    outline=[]
    for cy,cz,base in [(by,bz,angle),(ay,az,angle+pi)]:
        for k in range(17):
            t=base-pi/2+k*pi/16;outline.append((cy+r*cos(t),cz+r*sin(t)))
    n=len(outline);v=[(xx,y,z) for xx in [x-thick/2,x+thick/2] for y,z in outline]
    f=[tuple(reversed(range(n))),tuple(range(n,2*n))]+[(i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n)]
    return mesh(name,v,f)

def activate(ob):
    for sel in list(bpy.context.selected_objects):sel.select_set(False)
    ob.select_set(True);bpy.context.view_layer.objects.active=ob

def union_part(key,name,color,voxel=.14,flat=None):
    global TEMP
    verts=[];faces=[]
    for ob in TEMP:
        base=len(verts)
        verts.extend(tuple(ob.matrix_world@v.co) for v in ob.data.vertices)
        faces.extend(tuple(base+i for i in p.vertices) for p in ob.data.polygons)
    me=bpy.data.meshes.new(key+' | printable mesh');me.from_pydata(verts,[],faces);me.update()
    ob=bpy.data.objects.new('P150_'+key+' | '+name,me);COL.objects.link(ob)
    if voxel is not None:
        activate(ob);me.remesh_voxel_size=voxel;me.remesh_voxel_adaptivity=0
        me.use_remesh_preserve_volume=False;me.use_remesh_fix_poles=True
        bpy.ops.object.voxel_remesh()
    for old in TEMP:
        data=old.data;bpy.data.objects.remove(old,do_unlink=True)
        if data.users==0:bpy.data.meshes.remove(data)
    TEMP=[]
    if flat:
        axis,coordinate,side=flat
        edge=(min if side==1 else max)(v.co[axis] for v in ob.data.vertices)
        # Translate the intact solid onto its datum; never collapse surface rows.
        delta=coordinate-edge
        for v in ob.data.vertices:v.co[axis]+=delta
        ob.data.update()
    # Simplify the closed union before cutting bores, which remain exact cylinders.
    if len(ob.data.polygons)>6000:
        valid=[i.identifier for i in bpy.types.Modifier.bl_rna.properties['type'].enum_items]
        md=ob.modifiers.new('FDM surface reduction',valid[valid.index('DECIMATE')])
        enum_set(md,'decimate_type','COLLAPSE');md.ratio=.065;md.use_collapse_triangulate=True
        activate(ob);bpy.ops.object.modifier_apply(modifier=md.name)
    ob.data.materials.append(MAT[color]);PARTS[key]=ob
    ob['print_part']=key;ob['units']='millimetres';ob['part_name']=name
    print('P150_BUILD '+key,flush=True)
    return ob

def bore(ob,loc,diameter,depth,axis=(0,0,1)):
    cutter=cylinder('P150 bore tool',loc,diameter/2,depth,axis)
    valid=[i.identifier for i in bpy.types.Modifier.bl_rna.properties['type'].enum_items]
    md=ob.modifiers.new('Accurate glue-fit socket',valid[valid.index('BOOLEAN')])
    enum_set(md,'operation','DIFFERENCE');enum_set(md,'solver','EXACT')
    md.object=cutter;activate(ob)
    bpy.ops.object.modifier_apply(modifier=md.name)
    TEMP.remove(cutter);data=cutter.data;bpy.data.objects.remove(cutter,do_unlink=True)
    if data.users==0:bpy.data.meshes.remove(data)

def smooth_finish(ob):
    # Retain manifold voxel topology; precision bores remain explicit surfaces.
    bm=bmesh.new();bm.from_mesh(ob.data)
    bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces));bm.to_mesh(ob.data);bm.free();ob.data.update()
    for p in ob.data.polygons:p.use_smooth=False

def build_airframe():
    box('Central flat-bed deck',(0,0,49),(31.5,49,4))
    for sy in [-1,1]:cylinder('Upper body locating peg',(0,sy*15.5,52.5),1.5,4)
    for sx in [-1,1]:
        for sy in [-1,1]:
            mx,my=sx*44,sy*44
            d_beam('Flat-bottom reinforced arm',(sx*14.4,sy*19,0),(mx,my,0))
            box('Landing attachment outrigger',(sx*22.5,sy*16,50.6),(15.8,7.2,7.2))
            cylinder('Motor mounting shoe',(mx,my,48),5.4,2)
            cylinder('Motor lower collar',(mx,my,50.5),4.9,5)
            cylinder('Solid display motor',(mx,my,56.25),4.6,8.5)
            cylinder('Propeller locating peg',(mx,my,61.9),1.5,3.8)
    ob=union_part('01','Airframe and four motors','black',.15,flat=(2,47,1))
    for sx in [-1,1]:
        for sy in [-1,1]:bore(ob,(sx*27.4,sy*16,50.6),3.6,6.2,axis=(1,0,0))
    for y in [-8,8]:bore(ob,(0,y,47.95),3.6,3.5)
    bore(ob,(0,-20.5,47.95),3.6,3.5)
    # Copper rings are paint zones on the same solid print.
    ob.data.materials.append(MAT['copper'])
    for p in ob.data.polygons:
        co=p.center
        if abs(abs(co.x)-44)<5 and abs(abs(co.y)-44)<5 and 59.0<co.z<60.45:p.material_index=1
    smooth_finish(ob)

def build_upper_body():
    factor=262.0
    vs=[Vector(v)*factor for v in hull_verts]
    dz=51-min(v.z for v in vs)
    mesh('Scaled original upper fairing',[tuple(v+Vector((0,0,dz))) for v in vs],hull_faces)
    top=max(v.z+dz for v in vs)
    loft('Thickened maintenance hatch',[(16.4,30.5,2.2,top-.25),(16.0,30.1,2.2,top+1.0)])
    cylinder('Solid GNSS radome',(0,7.0,top+2.2),4.4,3.0)
    for sx in [-1,1]:
        tube('Thickened antenna',(sx*9.0,17.0,57.2),(sx*10.6,19.8,68.7),1.3)
        cylinder('Antenna mounting boss',(sx*9.0,17.0,57.5),2.0,2.2)
    box('Stereo sensor face',(0,-23.65,55.3),(22.8,1.9,7.0))
    for sx in [-1,1]:cylinder('Thick lens bezel',(sx*6.3,-24.85,55.3),2.5,1.6,axis=(0,1,0))
    box('Depth sensor boss',(0,-24.9,55.3),(3.6,1.3,4.0))
    ob=union_part('02','Upper body with GNSS and sensors','ivory',.12,flat=(2,51,1))
    for sy in [-1,1]:bore(ob,(0,sy*15.5,52.7),3.6,5.2)
    for sx in [-1,1]:bore(ob,(sx*6.3,-25.6,55.3),2.6,1.1,axis=(0,1,0))
    ob.data.materials.append(MAT['black']);ob.data.materials.append(MAT['lens'])
    for p in ob.data.polygons:
        co=p.center
        if co.y<-24.0 and 51.6<co.z<59.0:p.material_index=1
        if co.y<-24.8 and abs(abs(co.x)-6.3)<1.8 and abs(co.z-55.3)<1.8:p.material_index=2
    smooth_finish(ob)

def build_landing():
    capsule_yz('Flat skid rail',(-40,2.3),(40,2.3),2.3)
    capsule_yz('Upper crossbar',(-16,50.6),(16,50.6),2.0)
    capsule_yz('Forward reinforced leg',(-16,50.6),(-34,3.2),2.0)
    capsule_yz('Rear reinforced leg',(16,50.6),(34,3.2),2.0)
    capsule_yz('Intermediate brace',(-26.3,23.5),(26.3,23.5),1.5)
    for sy in [-1,1]:cylinder('Inward locating peg',(28.95,sy*16,50.6),1.5,7.3,axis=(1,0,0))
    ob=union_part('03','Landing side frame - print twice','black',.12,flat=(0,33.8,-1))
    smooth_finish(ob)

def build_battery():
    loft('Solid display battery',[(13.8,40.8,1.5,35),(13.8,40.8,1.5,44.5),(16.0,40.8,1.5,47)])
    for y in [-8,8]:cylinder('Battery locating peg',(0,y,47.85),1.5,3.1)
    ob=union_part('04','Battery module','silver',.12,flat=(2,35,1));smooth_finish(ob)

def build_gimbal():
    # Flat back supports the simplified cradle; no miniature isolated wires.
    box('Cradle back web',(0,-19.7,34.6),(20.4,2.6,24.4))
    box('Camera housing',(0,-23.9,27),(13.6,11.0,10.0))
    cylinder('Lens barrel',(0,-30.5,27),4.6,4.0,axis=(0,1,0))
    cylinder('Lens bezel',(0,-32.6,27),4.9,1.2,axis=(0,1,0))
    for sx in [-1,1]:
        box('Cradle upright',(sx*8.5,-21.9,34),(3.4,7.0,17.0))
        cylinder('Pitch servo',(sx*7.6,-23.4,28),3.6,4.0,axis=(1,0,0))
    box('Cradle crossbar',(0,-21.5,41.5),(20.4,6.2,3.4))
    box('Upper mounting neck',(0,-21.5,44.3),(7.0,6.2,5.4))
    cylinder('Gimbal locating peg',(0,-20.5,47.85),1.5,3.1)
    ob=union_part('05','Camera and reinforced gimbal','black',.12,flat=(1,-18.4,-1))
    bore(ob,(0,-33.1,27),6.4,1.0,axis=(0,1,0))
    ob.data.materials.append(MAT['lens'])
    for p in ob.data.polygons:
        if p.center.y<-32.4:p.material_index=1
    smooth_finish(ob)

def rotor_outline(hand):
    stations=[(2.2,3.4,0),(6,5.0,.0),(13,7.2,.5),(23,7.6,2.1),(31.5,5.5,4.0),(35.8,1.5,5.2)]
    first=[(r,hand*(s+.55*w)) for r,w,s in stations]
    second=[(r,hand*(s-.45*w)) for r,w,s in reversed(stations)]
    return first+second

def build_rotor(hand,key):
    outline=rotor_outline(hand);phase=hand*radians(23)
    xmax=max(abs(x*cos(phase)-y*sin(phase)) for x,y in outline)
    stretch=31.0/xmax
    outline=[(x*stretch,y*stretch) for x,y in outline]
    # Two flat 1.8 mm blades, a solid hub, and a 3.6 mm through bore.
    extrude('Curved silhouette blade A',outline,0,1.8)
    extrude('Curved silhouette blade B',[(-x,-y) for x,y in outline],0,1.8)
    cylinder('Flat printable hub',(0,0,1.7),4.5,3.4)
    ob=union_part(key,'Flat reinforced propeller '+('CW' if hand==1 else 'CCW'),'black',.10,flat=(2,0,1))
    bore(ob,(0,0,1.7),3.6,6.0);smooth_finish(ob)
    ob['blade_thickness_mm']=1.8;ob['assembly_angle_degrees']=hand*23

def build_coupons():
    box('Test pin base',(0,0,1.0),(10,10,2))
    cylinder('Nominal 3 mm test pin',(0,0,4.5),1.5,6.0)
    ob=union_part('08','Fit test pin','orange',.10,flat=(2,0,1));smooth_finish(ob)
    extrude('Chamfered socket test', [(-14,-5),(14,-5),(14,5),(-11,5),(-14,2)],0,4)
    ob=union_part('09','Fit test sockets 3.4 3.6 3.8','ivory',None,flat=(2,0,1))
    for x,d in [(-8,3.4),(0,3.6),(8,3.8)]:bore(ob,(x,0,2),d,7)
    smooth_finish(ob)

for build in [build_airframe,build_upper_body,build_landing,build_battery,build_gimbal]:build()
build_rotor(1,'06');build_rotor(-1,'07');build_coupons()

# Part transforms used both by the assembly preview and the STL/plate exporter.
PRINT_ROT={'01':IDENTITY,'02':IDENTITY,
 '03':Matrix(((0,1,0,0),(0,0,1,0),(-1,0,0,0),(0,0,0,1))),
 '04':IDENTITY,'05':Matrix(((1,0,0,0),(0,0,1,0),(0,-1,0,0),(0,0,0,1))),
 '06':IDENTITY,'07':IDENTITY,'08':IDENTITY,'09':IDENTITY}
QUANTITIES={'01':1,'02':1,'03':2,'04':1,'05':1,'06':2,'07':2,'08':1,'09':1}
NAMES={'01':'Airframe_1x','02':'Upper_Body_1x','03':'Landing_Side_2x',
 '04':'Battery_1x','05':'Camera_Gimbal_1x','06':'Propeller_CW_2x',
 '07':'Propeller_CCW_2x','08':'Test_Pin_1x','09':'Test_Sockets_1x'}
for key,ob in PARTS.items():
    ob['quantity']=QUANTITIES[key];ob['stl_file']=key+'_'+NAMES[key]+'.stl'
    ob['supports']='Local support under locating peg if needed' if key=='05' else 'Normally unnecessary; inspect sliced layers'

# Only the nine part masters exist until the next packaging step.
SC['purpose']='150 mm static display miniature for FDM printing'
SC['units']='millimetres';SC['nominal_pin_mm']=3.0;SC['nominal_socket_mm']=3.6
SC['source_model']='QX450_Research_UAV.blend'
SC['build_stage']='Parts unioned; awaiting assembly/export'
state={'parts':PARTS,'print_rot':PRINT_ROT,'quantities':QUANTITIES,'names':NAMES,
       'scene':SC,'collection':COL,'materials':MAT,'out':OUT,'enum_set':enum_set}
bpy.app.driver_namespace['P150_BUILD']=state
print(json.dumps({'stage':'printable parts built','parts':list(PARTS),'objects':len(SC.objects)}))
