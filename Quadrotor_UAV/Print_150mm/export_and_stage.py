"""Validate each print part once; export mm STLs and stage three review scenes."""
import bpy,bmesh,json,os,struct,math
from mathutils import Vector,Matrix
state=bpy.app.driver_namespace['P150_BUILD']
PARTS=state['parts'];ROT=state['print_rot'];QTY=state['quantities'];NAMES=state['names']
SC=state['scene'];COL=state['collection'];MAT=state['materials'];OUT=state['out'];enum_set=state['enum_set']
bpy.context.window.scene=SC

def validate(ob):
    bm=bmesh.new();bm.from_mesh(ob.data)
    bmesh.ops.triangulate(bm,faces=list(bm.faces))
    bmesh.ops.dissolve_degenerate(bm,dist=.001,edges=list(bm.edges))
    bmesh.ops.triangulate(bm,faces=list(bm.faces))
    bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
    bm.to_mesh(ob.data);ob.data.update()
    edges=sum(not e.is_manifold for e in bm.edges)
    bad=sum(f.calc_area()<1e-9 for f in bm.faces)
    todo=set(bm.verts);components=0
    while todo:
        components+=1;stack=[todo.pop()]
        while stack:
            v=stack.pop()
            for e in v.link_edges:
                other=e.other_vert(v)
                if other in todo:todo.remove(other);stack.append(other)
    volume=bm.calc_volume(signed=True)
    bm.free()
    report={'manifold':edges==0,'nonmanifold_edges':edges,'connected_solids':components,
            'degenerate_faces':bad,'volume_mm3':round(volume,3)}
    if edges or components!=1 or bad or volume<=0:raise RuntimeError(ob.name+' invalid: '+str(report))
    return report

def bounds(vs):
    lo=Vector(tuple(min(v[i] for v in vs) for i in range(3)))
    hi=Vector(tuple(max(v[i] for v in vs) for i in range(3)))
    return lo,hi

def bed_transform(key):
    ob=PARTS[key];r=ROT[key]
    vs=[r@v.co for v in ob.data.vertices];lo,hi=bounds(vs)
    t=Matrix.Translation(Vector((-(lo.x+hi.x)/2,-(lo.y+hi.y)/2,-lo.z)))
    return t@r,hi-lo

def export_stl(path,objects):
    triangles=[]
    for ob,matrix in objects:
        me=ob.data;me.calc_loop_triangles()
        for tri in me.loop_triangles:
            a,b,c=[matrix@me.vertices[i].co for i in tri.vertices]
            normal=(b-a).cross(c-a)
            if normal.length_squared<1e-16:raise RuntimeError('Zero-area STL triangle: '+ob.name)
            normal.normalize()
            triangles.append(struct.pack('<12fH',*normal,*a,*b,*c,0))
    header=b'QX150 DISPLAY MODEL | STL UNITS: MILLIMETRES | Z=0 PRINT BED'
    with open(path,'wb') as f:
        f.write(header.ljust(80,b' '));f.write(struct.pack('<I',len(triangles)))
        f.writelines(triangles)
    return len(triangles)

reports=[];BED={}
for key,ob in PARTS.items():
    r=validate(ob);transform,size=bed_transform(key);BED[key]=transform
    name=key+'_'+NAMES[key]+'.stl';r.update(part=key,file=name,quantity=QTY[key],dimensions_mm=[round(v,3) for v in size])
    r['triangles']=export_stl(os.path.join(OUT,'STL',name),[(ob,transform)])
    reports.append(r)
print('P150_MANIFOLD_PASS '+str(len(reports))+' single-solid print files',flush=True)

# Assemble the ten physical pieces. Fit coupons belong in their own scene.
FITS=bpy.data.scenes.new('QX150 | Fit coupons first')
for key in ['08','09']:
    ob=PARTS[key];COL.objects.unlink(ob);FITS.collection.objects.link(ob)
    ob.matrix_world=Matrix.Translation(((-13 if key=='08' else 13),0,0))@BED[key]

INST=[]
def instance(key,label,matrix=Matrix.Identity(4),use_master=False):
    master=PARTS[key]
    if use_master:ob=master
    else:
        ob=master.copy();ob.data=master.data;COL.objects.link(ob)
    ob.name='P150_'+key+' | '+label;ob.matrix_world=matrix
    ob['part_id']=key;INST.append(ob);return ob

for key,label in [('01','Airframe'),('02','Upper body'),('04','Battery'),('05','Camera gimbal')]:instance(key,label,use_master=True)
instance('03','Right landing side',use_master=True)
instance('03','Left landing side',Matrix.Rotation(math.pi,4,'Z'))
for key,motors,phase in [('06',[(-44,-44),(44,44)],23),('07',[(44,-44),(-44,44)],-23)]:
    for n,(x,y) in enumerate(motors):
        instance(key,('CW' if key=='06' else 'CCW')+' propeller '+str(n+1),
                 Matrix.Translation((x,y,60.7))@Matrix.Rotation(math.radians(phase),4,'Z'),use_master=n==0)

model_points=[o.matrix_world@v.co for o in INST for v in o.data.vertices]
lo,hi=bounds(model_points);size=hi-lo
SC['assembled_dimensions_mm']=[round(v,3) for v in size]
SC['physical_piece_count']=len(INST)
SC['assembly_method']='3.0 mm locating pins, 3.6 mm sockets; dry fit then PLA-compatible adhesive'
SC['minimum_blade_thickness_mm']=1.8;SC['landing_plate_thickness_mm']=3.2
SC['model_only']='Static 150 mm desktop miniature'

EXP=bpy.data.scenes.new('QX150 | Exploded assembly')
offsets={'01':(0,0,16),'02':(0,0,37),'03':(0,0,0),'04':(0,0,4),'05':(0,-12,4),'06':(0,0,52),'07':(0,0,52)}
for original in INST:
    ob=original.copy();ob.data=original.data;EXP.collection.objects.link(ob)
    delta=Vector(offsets[ob['part_id']])
    if ob['part_id']=='03':delta.x=18 if 'Right' in ob.name else -18
    ob.matrix_world=Matrix.Translation(delta)@original.matrix_world

PLATE=bpy.data.scenes.new('QX150 | Print layout in mm')
plate_objects=[];placements=[]
# FFD shelf layout inside a 280 x 260 mm packing region. All parts sit at Z=0.
x=10.0;y=10.0;row_h=0.0;limit=290.0
items=[]
for key in ['01','02','03','04','05','06','07']:
    r=next(a for a in reports if a['part']==key)
    for i in range(QTY[key]):items.append((key,i,r['dimensions_mm']))
items.sort(key=lambda a:(-a[2][1],-a[2][0]))
for key,i,dims in items:
    width,height,_=dims
    if x+width>limit:
        x=10.0;y+=row_h+8.0;row_h=0
    if y+height>280:raise RuntimeError('Print layout exceeds intended bed area')
    pose=Matrix.Translation((x+width/2,y+height/2,0))@BED[key]
    ob=PARTS[key].copy();ob.data=PARTS[key].data
    ob.name='PRINT '+key+' | '+str(i+1);PLATE.collection.objects.link(ob);ob.matrix_world=pose
    plate_objects.append(ob);placements.append({'part':key,'copy':i+1,'bbox_xy_mm':[round(x,2),round(y,2),round(x+width,2),round(y+height,2)]})
    x+=width+8.0;row_h=max(row_h,height)
export_stl(os.path.join(OUT,'STL','00_All_10_Parts_Layout_mm.stl'),[(o,o.matrix_world) for o in plate_objects])
plate_max=Vector((max(p['bbox_xy_mm'][2] for p in placements),max(p['bbox_xy_mm'][3] for p in placements),0))
PLATE['layout_xy_mm']=[round(plate_max.x,2),round(plate_max.y,2)]
PLATE['note']='Optional grouped layout: ten separate solids; for multi-colour printing import separate STL files instead.'

def camera(scene,name,loc,target,scale):
    data=bpy.data.cameras.new(name);enum_set(data,'type','ORTHO')
    data.ortho_scale=scale;data.clip_start=.1;data.clip_end=10000
    ob=bpy.data.objects.new(name,data);scene.collection.objects.link(ob);ob.location=loc
    ob.rotation_euler=(Vector(target)-ob.location).to_track_quat('-Z','Y').to_euler();scene.camera=ob
    return ob

def stage(scene):
    enum_set(scene.unit_settings,'system','METRIC');scene.unit_settings.scale_length=.001
    enum_set(scene.unit_settings,'length_unit','MILLIMETERS')
    try:scene.render.engine='BLENDER_WORKBENCH'
    except TypeError:pass
    scene.render.resolution_x=1600;scene.render.resolution_y=1200;scene.render.resolution_percentage=100
    enum_set(scene.render.image_settings,'media_type','IMAGE');enum_set(scene.render.image_settings,'file_format','PNG')
    enum_set(scene.render.image_settings,'color_mode','RGBA')
    shading=scene.display.shading
    enum_set(shading,'light','STUDIO');enum_set(shading,'color_type','MATERIAL')
    enum_set(shading,'background_type','WORLD');enum_set(shading,'cavity_type','BOTH')
    shading.show_shadows=True;shading.show_cavity=True
    if hasattr(shading,'curvature_ridge_factor'):shading.curvature_ridge_factor=1.4
    if hasattr(shading,'curvature_valley_factor'):shading.curvature_valley_factor=1.0
    world=bpy.data.worlds.new(scene.name+' | background');world.color=(.045,.061,.078);scene.world=world

for scene in [SC,EXP,PLATE,FITS]:stage(scene)
camera(SC,'QX150_Hero_Camera',(185,-250,165),(0,0,34),205)
camera(EXP,'QX150_Exploded_Camera',(185,-250,210),(0,0,58),270)
camera(PLATE,'QX150_Plate_Camera',(plate_max.x/2,plate_max.y/2,500),(plate_max.x/2,plate_max.y/2,0),max(plate_max.x+26,(plate_max.y+26)*4/3))
camera(FITS,'QX150_Fit_Camera',(36,-58,60),(0,0,2),72)

# Embedded directions keep the file understandable after moving it.
doc=bpy.data.texts.new('QX150 | PRINT README')
doc.write('QX150 STATIC DISPLAY MINIATURE\nCoordinates and exported STLs are MILLIMETRES.\nAssembled size: '+str(SC['assembled_dimensions_mm'])+' mm.\nTen model pieces: airframe 1, upper body 1, landing side 2, battery 1, camera 1, CW prop 2, CCW prop 2.\nPrint fit coupons first. Pins 3.0 mm, model sockets 3.6 mm; glue fit.\nSTLs already have recommended orientations and Z=0 bed placement.\nCamera peg may benefit from local support. Review actual sliced layers.\nScenes: assembled, exploded, print layout, fit coupons.\nThe grouped layout is ten distinct printable solids, not a fused drone.\nNo printer-specific .makerbot toolpaths have been generated.\n')

report={'units':'mm','assembled_dimensions_mm':[round(v,3) for v in size],
 'physical_model_pieces':len(INST),'nominal_pin_mm':3.0,'nominal_socket_mm':3.6,
 'minimum_propeller_thickness_mm':1.8,'landing_side_wall_mm':3.2,
 'printer_target':'MakerBot Replicator Z18, stock 0.4 mm nozzle, PLA',
 'mesh_validation':'Each of the 9 individual STL designs: one connected positive-volume manifold solid, zero degenerate faces',
 'parts':reports,'layout':placements,'layout_xy_mm':PLATE['layout_xy_mm'][:],
 'physical_print_test':'Not performed; fit coupons supplied',
 'slicing':'STL preparation complete; slice with the actual Z18 extruder/material profile to obtain .makerbot'}
open(os.path.join(OUT,'print_manifest.json'),'w',encoding='utf-8').write(json.dumps(report,ensure_ascii=False,indent=2))
bpy.context.window.scene=SC
for area in (bpy.context.screen.areas if bpy.context.screen and not bpy.app.background else []):
    if area.type=='VIEW_3D':
        space=area.spaces.active;space.clip_start=.1;space.clip_end=10000
        enum_set(space.shading,'type','SOLID');enum_set(space.shading,'color_type','MATERIAL')
        space.overlay.show_overlays=False
        region=space.region_3d;enum_set(region,'view_perspective','PERSP')
        region.view_location=(0,0,34);region.view_distance=275
        region.view_rotation=Vector((.72,-.97,.54)).to_track_quat('Z','Y');region.update();area.tag_redraw()
path=os.path.join(OUT,'QX150_Print_Model.blend')
bpy.context.view_layer.update()
bpy.ops.wm.save_as_mainfile(filepath=path,compress=True,check_existing=False)
print(json.dumps({'blend':path,'dimensions_mm':report['assembled_dimensions_mm'],'pieces':len(INST),'layout_xy_mm':report['layout_xy_mm'],'individual_STL_files':len(reports)}))
