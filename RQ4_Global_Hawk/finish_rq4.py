"""Final surface normals, grey coating, saved viewport and source metadata."""
import bpy, os, json
from mathutils import Vector
from math import sqrt,pi,cos,sin
OUT=os.path.dirname(os.path.abspath(__file__))
SC=bpy.data.scenes['RQ-4 | Global Hawk Research Display']
bpy.context.window.scene=SC
SC.frame_set(1);SC.camera=bpy.data.objects['RQ4_Camera_Hero']

for ob in SC.objects:
    if ob.type!='MESH':continue
    if not ob.name.startswith(('Wing | port composite','Wing | starboard composite','Flap |','Aileron |','V-tail |','Ruddervator |')):continue
    me=ob.data;me.update()
    acc=[Vector((0,0,0)) for _ in me.vertices]
    for p in list(me.polygons)[:-2]:
        for vi in p.vertices:acc[vi]+=p.normal*p.area
    acc=[v.normalized() if v.length else Vector((0,0,1)) for v in acc]
    normals=[]
    for p in me.polygons:
        cap=p.index>=len(me.polygons)-2;p.use_smooth=not cap
        for li in p.loop_indices:normals.append(tuple(p.normal if cap else acc[me.loops[li].vertex_index]))
    me.normals_split_custom_set(normals)
settings={'matte aerospace gray':((.295,.32,.345),.16,.45),
          'coated composite wing':((.345,.37,.39),.12,.43),
          'radar transparent fairing':((.25,.275,.30),.02,.52),
          'museum graphite floor':((.015,.020,.026),.10,.61),
          'display platform':((.024,.032,.042),.13,.55)}
for name,(col,metal,rough) in settings.items():
    m=bpy.data.materials['RQ4 | '+name]
    bs=next(n for n in m.node_tree.nodes if n.type=='BSDF_PRINCIPLED')
    bs.inputs[0].default_value=(*col,1);bs.inputs[1].default_value=metal;bs.inputs[2].default_value=rough
    m.diffuse_color=(*col,1)
SC.view_settings.exposure=0
power={'Studio | large soft key':6800,'Studio | warm nose fill':3840,
       'Studio | long wing strip':9600,'Studio | tail edge':5600,'Studio | underbelly fill':600}
for o in bpy.data.collections['RQ4 | Exhibition Studio'].objects:
    if o.type=='LIGHT':o.data.energy=power.get(o.name,o.data.energy)

# Optical windows: coated transparent glass over a recessed dark lens.
for name,col in [('coated EO lens sapphire',(.020,.064,.11)),('IR optical coating',(.062,.022,.10)),('infrared optical window',(.025,.035,.051))]:
    mat=bpy.data.materials['RQ4 | '+name]
    bs=next(n for n in mat.node_tree.nodes if n.type=='BSDF_PRINCIPLED')
    bs.inputs[0].default_value=(*col,1);bs.inputs[1].default_value=.08;bs.inputs[2].default_value=.085
    bs.inputs[3].default_value=1.46;bs.inputs[19].default_value=.72;bs.inputs[20].default_value=.55
    mat.diffuse_color=(*col,1)
coll=bpy.data.collections['RQ4 | Aircraft Assemblies'];parent=bpy.data.objects['EO_IR_Turret']
tc=Vector((0,-5.91,1.245));tr=.438
for name,dx,dz,r in [('EO visible',-.19,-.068,.145),('IR imager',.182,-.086,.137),('auxiliary camera',.01,.185,.075)]:
    label='EOIR | '+name+' recessed lens pupil'
    if bpy.data.objects.get(label):continue
    n=Vector((dx,-sqrt(tr*tr-dx*dx-dz*dz),dz)).normalized();p=tc+n*(tr+.009+.020)
    seg=48;vs=[(r*.58*cos(2*pi*i/seg),r*.58*sin(2*pi*i/seg),0) for i in range(seg)]
    me=bpy.data.meshes.new(label);me.from_pydata(vs,[],[tuple(range(seg))]);me.update()
    ob=bpy.data.objects.new(label,me);coll.objects.link(ob);ob.parent=parent;ob.location=p
    ob.rotation_euler=n.to_track_quat('Z','Y').to_euler();me.materials.append(bpy.data.materials['RQ4 | flat black stencil'])

# The removable crown's panel rings split at the clamshell joint.
for orig in list(coll.objects):
    if not orig.name.startswith('Panel ring | ') or ' / ' in orig.name or orig.type!='CURVE':continue
    pts=[tuple(p.co) for p in orig.data.splines[0].points];half=len(pts)//2
    for suffix,pp,par in [('upper',pts[:half+1],bpy.data.objects['Fuselage_Upper_Shell']),
                          ('lower',pts[half:]+[pts[0]],bpy.data.objects['Main_Fuselage'])]:
        items=[i.identifier for i in bpy.data.curves.bl_rna.functions['new'].parameters['type'].enum_items]
        cu=bpy.data.curves.new(orig.name+' / '+suffix,next(x for x in items if x=='CURVE'))
        ids=[i.identifier for i in cu.bl_rna.properties['dimensions'].enum_items]
        if '3D' in ids:cu.dimensions='3D'
        cu.bevel_depth=orig.data.bevel_depth;cu.bevel_resolution=orig.data.bevel_resolution
        items=[i.identifier for i in cu.splines.bl_rna.functions['new'].parameters['type'].enum_items]
        sp=cu.splines.new(next(x for x in items if x=='POLY'));sp.points.add(len(pp)-1)
        for v,p in zip(sp.points,pp):v.co=p
        for mat in orig.data.materials:cu.materials.append(mat)
        ob=bpy.data.objects.new(orig.name+' / '+suffix,cu);coll.objects.link(ob);ob.parent=par
    bpy.data.objects.remove(orig,do_unlink=True)
for screen in bpy.data.screens:
    for a in screen.areas:
        if a.type=='VIEW_3D':
            sp=a.spaces.active;sp.camera=SC.camera;sp.use_local_camera=False
            ids=[i.identifier for i in sp.region_3d.bl_rna.properties['view_perspective'].enum_items]
            if 'CAMERA' in ids:sp.region_3d.view_perspective='CAMERA'
            sp.region_3d.view_location=Vector((0,0,1.9))
            sp.region_3d.view_distance=43
            sp.region_3d.view_rotation=SC.camera.rotation_euler.to_quaternion()
            sp.region_3d.view_camera_zoom=0;sp.region_3d.view_camera_offset=(0,0)
            sp.overlay.show_overlays=False;a.tag_redraw()
bpy.context.view_layer.update()
try:
    ids=[i.identifier for i in bpy.ops.wm.redraw_timer.get_rna_type().properties['type'].enum_items]
    if 'DRAW_WIN_SWAP' in ids:bpy.ops.wm.redraw_timer(type='DRAW_WIN_SWAP',iterations=1)
except RuntimeError:pass
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT,'RQ4_Global_Hawk.blend'),check_existing=False,compress=True)
print('RQ4_FINISH_COMPLETE; color transform: '+SC.view_settings.view_transform)
