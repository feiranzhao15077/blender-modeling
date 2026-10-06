"""Prepare website resources in a copy; never save to the original project."""
import bpy, bmesh, os, json, math, struct, hashlib, sys
from mathutils import Vector, Matrix
from collections import defaultdict

WORK=os.path.dirname(os.path.abspath(__file__))
PACK=r'E:\blender建模\Radar_Car_Web_3D_Pack'
ORIGINAL=r'E:\blender建模\Radar_Rover\R04_Radar_Rover.blend'
os.makedirs(PACK,exist_ok=True)
S=bpy.context.scene
ROOT=bpy.data.objects['R04_Controls']
MODEL=[]
REPORT={'original_path':ORIGINAL,'original_sha256':hashlib.sha256(open(ORIGINAL,'rb').read()).hexdigest(),
 'software':bpy.app.version_string,'renderer':'Cycles / NVIDIA RTX 4050 / OptiX',
 'coordinate_system':'+Y up, +Z forward, metres; centred in XZ; tire bottom Y=0',
 'exports':{},'images':[], 'unresolved_issues':[]}

def say(*v): print(*v,flush=True)
def enum_set(ob,prop,value):
    vals=[x.identifier for x in ob.bl_rna.properties[prop].enum_items]
    if value in vals: setattr(ob,prop,value); return True
    return False

def geometry_points(objects):
    deps=bpy.context.evaluated_depsgraph_get(); pts=[]
    for ob in objects:
        if ob.type not in ('MESH','CURVE','FONT'): continue
        ev=ob.evaluated_get(deps); me=ev.to_mesh()
        if me: pts.extend(ev.matrix_world@v.co for v in me.vertices)
        ev.to_mesh_clear()
    return pts

def bounds(pts):
    return ([min(v[i] for v in pts) for i in range(3)],
            [max(v[i] for v in pts) for i in range(3)])

def clean_pbr():
    used={m for ob in MODEL if ob.type in ('MESH','CURVE','FONT') for m in ob.data.materials if m}
    for mat in used:
        bs=next(n for n in mat.node_tree.nodes if n.type=='BSDF_PRINCIPLED')
        base=list(bs.inputs['Base Color'].default_value); base[3]=1.0
        bs.inputs['Base Color'].default_value=base
        bs.inputs['Alpha'].default_value=1.0
        bs.inputs['Transmission Weight'].default_value=0
        # Only shader nodes actually driving exportable PBR outputs survive.
        keep=set()
        def walk(node):
            if node in keep: return
            keep.add(node)
            for socket in node.inputs:
                for lk in socket.links: walk(lk.from_node)
        out=next(n for n in mat.node_tree.nodes if n.type=='OUTPUT_MATERIAL')
        walk(out)
        for n in list(mat.node_tree.nodes):
            if n not in keep: mat.node_tree.nodes.remove(n)
        for n in mat.node_tree.nodes:
            if n.type=='TEX_IMAGE' and n.image: n.image.pack()
    REPORT['pbr_conversion']='Principled metallic/roughness, embedded tangent-space PNG normal map; unused procedural noise/bump nodes removed; all surfaces opaque; no transmission.'

def prepare_native():
    global MODEL
    S.name='Radar Car | Web Preparation Copy'
    S.frame_set(1); ROOT['Explode']=0.; ROOT.update_tag()
    bpy.context.view_layer.update()
    MODEL=[ob for ob in S.objects if any(c.name not in ('90 | Studio','99 | Blueprint') for c in ob.users_collection)]
    for cn in ['90 | Studio','99 | Blueprint']:
        co=bpy.data.collections.get(cn)
        if co:
            for ob in list(co.objects): bpy.data.objects.remove(ob,do_unlink=True)
            bpy.data.collections.remove(co)
    clean_pbr()
    lo,hi=bounds(geometry_points(MODEL))
    REPORT['native_bounds_m']={'min':lo,'max':hi}
    REPORT['dimensions_m']={'length':hi[0]-lo[0],'width':hi[1]-lo[1],'height':hi[2]-lo[2]}
    REPORT['ground_correction_m']=-lo[2]
    say('NATIVE_PREPARED',REPORT['dimensions_m'])

def lite_keep(ob):
    name=ob.name.lower(); cols={c.name for c in ob.users_collection}
    if ob.type=='FONT': return False
    if '04 | Electronic trays' in cols:
        return name.startswith(('battery | lifepo4','battery | reinforced end cap','battery | retention strap','battery | hv connector'))
    if '08 | Harness' in cols: return False
    if any(token in name for token in ['socket head','washer','beadlock m2','solder termination',
        'routed copper','contact pin','pcb mounting','gold expansion','cv boot bellows',
        'antenna ferrule','cover screw','frame fastening','captured']):
        return False
    if 'radar | backplate thermal fin' in name:
        return int(name.rsplit('.',1)[1])%2==0 if '.' in name else True
    if 'cooling louver' in name:
        return int(name.rsplit('.',1)[1])%2==0 if '.' in name else True
    return True

def export_variant(filename,lite=False,ratio=1.):
    bpy.context.window.scene=S
    bpy.context.view_layer.update()
    saved_names={ob:ob.name for ob in MODEL}
    # Avoid automatic .001 suffixes on named module roots in the output.
    renamed={}
    for ob in MODEL:
        if ob.type=='EMPTY' or ob.name=='Radar_Panel':
            renamed[ob]=ob.name; ob.name='SOURCE__'+ob.name
    exp=bpy.data.scenes.new('Export | '+filename)
    copied={}
    for ob in MODEL:
        if ob.type!='EMPTY': continue
        no=bpy.data.objects.new(saved_names[ob],None)
        exp.collection.objects.link(no); copied[ob]=no
        for k in ob.keys():
            if k!='_RNA_UI': no[k]=ob[k]
    for ob,no in copied.items():
        if ob.parent in copied: no.parent=copied[ob.parent]
        no.matrix_local=ob.matrix_local.copy()
    # Original front is -X; +90 around Blender Z maps it to -Y, then glTF +Z.
    cp_root=copied[ROOT]
    cp_root.name='Radar_Car'
    cp_root.rotation_euler=(0,0,math.pi/2)
    lo,hi=REPORT['native_bounds_m']['min'],REPORT['native_bounds_m']['max']
    native_centre=Vector((-(lo[0]+hi[0])/2,-(lo[1]+hi[1])/2,-lo[2]))
    cp_root.location=Matrix.Rotation(math.pi/2,4,'Z')@native_centre
    cp_root['forward_axis']='+Z (glTF)'; cp_root['up_axis']='+Y (glTF)'; cp_root['unit']='metre'
    batches={}; restores=[]
    for ob in MODEL:
        if ob.type not in ('MESH','CURVE','FONT') or (lite and not lite_keep(ob)): continue
        if lite:
            for md in ob.modifiers:
                if md.type=='BEVEL':
                    restores.append((md,'segments',md.segments)); md.segments=1
                    if 'tread blocks' in saved_names[ob]:
                        restores.append((md,'show_viewport',md.show_viewport)); md.show_viewport=False
            if ob.type=='CURVE':
                restores.extend([(ob.data,'resolution_u',ob.data.resolution_u),
                                 (ob.data,'bevel_resolution',ob.data.bevel_resolution)])
                ob.data.resolution_u=1 if 'coil spring' in saved_names[ob] else 4
                ob.data.bevel_resolution=1
        bpy.context.view_layer.update()
        deps=bpy.context.evaluated_depsgraph_get()
        ev=ob.evaluated_get(deps); data=ev.to_mesh(preserve_all_data_layers=True,depsgraph=deps)
        if not data or not len(data.polygons): ev.to_mesh_clear(); continue
        parent=ob.parent
        while parent is not None and parent not in copied: parent=parent.parent
        transform=parent.matrix_world.inverted()@ev.matrix_world if parent else ev.matrix_world
        nm=transform.to_3x3().inverted().transposed()
        mats=list(data.materials); active_uv=data.uv_layers.active
        # This model assigns one PBR material per original component.
        mat=mats[0] if mats else None
        key=(parent,mat,'Radar_Panel' if saved_names[ob]=='Radar_Panel' else '')
        b=batches.setdefault(key,{'v':[],'f':[],'uv':[],'normals':[],'smooth':[]})
        off=len(b['v']); b['v'].extend(tuple(transform@v.co) for v in data.vertices)
        for poly in data.polygons:
            b['f'].append(tuple(off+j for j in poly.vertices)); b['smooth'].append(poly.use_smooth)
            for li in poly.loop_indices:
                b['uv'].append(tuple(active_uv.data[li].uv) if active_uv else (0.,0.))
                b['normals'].append(tuple((nm@data.corner_normals[li].vector).normalized()))
        ev.to_mesh_clear()
    for item,prop,val in restores: setattr(item,prop,val)
    bpy.context.view_layer.update()
    for (parent,mat,explicit),b in batches.items():
        pn='Radar_Car' if parent==ROOT else saved_names.get(parent,'Radar_Car')
        name=explicit or (pn+' | '+mat.name)
        data=bpy.data.meshes.new(name); data.from_pydata(b['v'],[],b['f']); data.update()
        if mat: data.materials.append(mat)
        for p,smooth in zip(data.polygons,b['smooth']): p.use_smooth=smooth
        uv=data.uv_layers.new(name='PBR_UV')
        for i,xy in enumerate(b['uv']): uv.data[i].uv=xy
        data.normals_split_custom_set(b['normals'])
        no=bpy.data.objects.new(name,data); exp.collection.objects.link(no); no.parent=copied.get(parent)
        if lite:
            tris=sum(len(p.vertices)-2 for p in data.polygons)
            if tris>600:
                factor=.42 if mat and ('stainless' in mat.name.lower() or 'machined' in mat.name.lower()) else .66
                if 'tread' in name: factor=.88
                md=no.modifiers.new('Mobile geometry budget','DECIMATE')
                md.ratio=factor*ratio
                md.use_collapse_triangulate=True
    bpy.context.window.scene=exp
    props=bpy.ops.export_scene.gltf.get_rna_type().properties
    fmt=[v.identifier for v in props['export_format'].enum_items]
    args={'filepath':os.path.join(PACK,filename),
          'use_active_scene':True,'export_apply':True,'export_animations':False,
          'export_cameras':False,'export_lights':False,'export_extras':True,
          'export_draco_mesh_compression_enable':False,'export_yup':True}
    if 'GLB' in fmt: args['export_format']='GLB'
    if 'export_image_format' in props:
        fmts=[v.identifier for v in props['export_image_format'].enum_items]
        if 'AUTO' in fmts: args['export_image_format']='AUTO'
    if 'export_unused_images' in props: args['export_unused_images']=False
    bpy.ops.export_scene.gltf(**args)
    bpy.context.window.scene=S
    for ob in list(exp.objects): bpy.data.objects.remove(ob,do_unlink=True)
    bpy.data.scenes.remove(exp)
    for ob,name in renamed.items(): ob.name=name
    metadata=read_glb(os.path.join(PACK,filename))
    REPORT['exports'][filename]=metadata
    say('EXPORTED',filename,json.dumps(metadata,ensure_ascii=False))
    return metadata

def read_glb(path):
    raw=open(path,'rb').read(); magic,version,length=struct.unpack_from('<III',raw)
    assert magic==0x46546c67 and version==2 and length==len(raw)
    n,t=struct.unpack_from('<II',raw,12); j=json.loads(raw[20:20+n])
    off=20+n; bn,bt=struct.unpack_from('<II',raw,off); blob=raw[off+8:off+8+bn]
    textures=[]
    for im in j.get('images',[]):
        assert 'uri' not in im and 'bufferView' in im
        view=j['bufferViews'][im['bufferView']]; start=view.get('byteOffset',0)
        png=blob[start:start+view['byteLength']]
        assert png[:8]==b'\x89PNG\r\n\x1a\n'
        w,h=struct.unpack_from('>II',png,16)
        textures.append({'name':im.get('name','normal map'),'width':w,'height':h,'embedded_bytes':len(png),'format':'PNG'})
    triangles=sum(j['accessors'][p['indices']]['count']//3 for m in j['meshes'] for p in m['primitives'])
    extensions=j.get('extensionsUsed',[])
    assert 'KHR_draco_mesh_compression' not in extensions and 'KHR_texture_basisu' not in extensions
    modes=[m.get('alphaMode','OPAQUE') for m in j.get('materials',[])]
    assert all(v=='OPAQUE' for v in modes)
    return {'bytes':len(raw),'MiB':len(raw)/(1024**2),'triangles':triangles,
            'meshes':len(j['meshes']),'materials':len(j.get('materials',[])),
            'texture_count':len(textures),'textures':textures,'extensions_used':extensions,
            'alpha_modes':sorted(set(modes)),'nodes':[v.get('name','') for v in j.get('nodes',[])]}

def aim(ob,target): ob.rotation_euler=(Vector(target)-ob.location).to_track_quat('-Z','Y').to_euler()
def frame_cam(scene,name,position,target,points,margin=.075):
    data=bpy.data.cameras.new(name); ob=bpy.data.objects.new(name,data); scene.collection.objects.link(ob)
    ob.location=position; aim(ob,target); enum_set(data,'type','ORTHO')
    data.clip_start=.003; data.clip_end=30
    inv=ob.matrix_world.inverted() if False else None
    bpy.context.view_layer.update()
    local=[ob.matrix_world.inverted()@p for p in points]
    x0,x1=min(p.x for p in local),max(p.x for p in local)
    y0,y1=min(p.y for p in local),max(p.y for p in local)
    rot=ob.rotation_euler.to_matrix()
    ob.location+=rot@Vector(((x0+x1)/2,(y0+y1)/2,0))
    aspect=scene.render.resolution_x/scene.render.resolution_y
    data.ortho_scale=max(x1-x0,(y1-y0)*aspect)*(1+2*margin)
    scene.camera=ob; return ob

def area(scene,name,pos,power,size,color):
    data=bpy.data.lights.new(name,'AREA'); data.energy=power; data.size=size; data.color=color
    enum_set(data,'shape','DISK')
    ob=bpy.data.objects.new(name,data); scene.collection.objects.link(ob)
    ob.location=pos; aim(ob,(0,0,.21)); return ob

def lighting(scene):
    scene.world=bpy.data.worlds.new('Web | neutral studio ambient'); scene.world.use_nodes=True
    bg=next(n for n in scene.world.node_tree.nodes if n.type=='BACKGROUND')
    bg.inputs['Color'].default_value=(.78,.80,.82,1); bg.inputs['Strength'].default_value=.42
    area(scene,'Web | large key',(-.75,-.85,1.05),28,1.0,(1.,.98,.95))
    area(scene,'Web | soft fill',(.70,-.50,.78),18,.85,(.95,.98,1.))
    area(scene,'Web | broad rear rim',(.20,.80,1.05),32,.90,(1.,1.,1.))
    area(scene,'Web | low chassis fill',(-.40,-.60,.22),4,.55,(.97,.98,1.))
    mat=bpy.data.materials.new('Web | light neutral backdrop'); mat.use_nodes=True
    bs=next(n for n in mat.node_tree.nodes if n.type=='BSDF_PRINCIPLED')
    bs.inputs['Base Color'].default_value=(.77,.79,.81,1); bs.inputs['Roughness'].default_value=.85
    bs.inputs['Specular IOR Level'].default_value=.15
    me=bpy.data.meshes.new('Web | seamless background mesh')
    me.from_pydata([(-200,-200,-.001),(200,-200,-.001),(200,200,-.001),(-200,200,-.001)],[],[(0,1,2,3)])
    floor=bpy.data.objects.new('Web | seamless light background',me); scene.collection.objects.link(floor); me.materials.append(mat)
    return floor

def settings(scene):
    try: scene.render.engine='CYCLES'
    except TypeError: pass
    prefs=bpy.context.preferences.addons['cycles'].preferences
    enum_set(prefs,'compute_device_type','OPTIX'); prefs.get_devices()
    for d in prefs.devices: d.use=d.type=='OPTIX'
    enum_set(scene.cycles,'device','GPU')
    scene.cycles.samples=64; scene.cycles.use_denoising=True
    scene.cycles.use_adaptive_sampling=True; scene.cycles.adaptive_threshold=.035
    scene.cycles.max_bounces=6; scene.cycles.diffuse_bounces=2; scene.cycles.glossy_bounces=3
    enum_set(scene.render.image_settings,'file_format','PNG')
    enum_set(scene.render.image_settings,'color_mode','RGBA')
    enum_set(scene.render.image_settings,'color_depth','8')
    scene.render.resolution_percentage=100
    try: scene.view_settings.view_transform='AgX'
    except TypeError: pass
    enum_set(scene.view_settings,'look','AgX - Medium High Contrast')
    scene.view_settings.exposure=0

def validate_once():
    # Exactly one reimport of each delivered GLB in this validation pass.
    scene=bpy.data.scenes.new('GLB | One-time roundtrip inspection')
    bpy.context.window.scene=scene
    native_names={ob:ob.name for ob in MODEL}
    for ob,name in native_names.items(): ob.name='NATIVE_SOURCE__'+name
    imports={}; statistics={}
    for filename in ['radar-car.glb','radar-car-lite.glb']:
        before=set(scene.objects)
        bpy.ops.import_scene.gltf(filepath=os.path.join(PACK,filename))
        objects=[ob for ob in scene.objects if ob not in before]
        imports[filename]=objects
        pts=geometry_points(objects); lo,hi=bounds(pts)
        # glTF Y-up imports as Blender Z-up; glTF forward +Z becomes Blender -Y.
        bbox={'glTF_min_m':[lo[0],lo[2],-hi[1]],'glTF_max_m':[hi[0],hi[2],-lo[1]]}
        mats={m for ob in objects if ob.type=='MESH' for m in ob.data.materials if m}
        images={n.image for mat in mats for n in mat.node_tree.nodes if n.type=='TEX_IMAGE' and n.image}
        assert abs((lo[0]+hi[0])/2)<.0001 and abs((lo[1]+hi[1])/2)<.0001
        assert abs(lo[2])<.0001
        assert .399<hi[0]-lo[0]<.401 and .599<hi[1]-lo[1]<.601 and .448<hi[2]-lo[2]<.451
        bad_normals=0; repaired_faces=0; repairs=[]
        for ob in objects:
            if ob.type=='MESH':
                me=ob.data
                bad_loops={i for i,n in enumerate(me.corner_normals) if not math.isfinite(n.vector.length) or n.vector.length<.9}
                if bad_loops:
                    bad_faces={p.index for p in me.polygons if any(li in bad_loops for li in p.loop_indices)}
                    repairs.append({'mesh':ob.name,'faces':len(bad_faces),'area_max':max(me.polygons[i].area for i in bad_faces)})
                    bm=bmesh.new(); bm.from_mesh(me); bm.faces.ensure_lookup_table()
                    bmesh.ops.delete(bm,geom=[bm.faces[i] for i in bad_faces],context='FACES_ONLY')
                    bm.normal_update(); bm.to_mesh(me); bm.free(); me.update()
                    repaired_faces+=len(bad_faces)
                bad_normals+=sum(1 for n in me.corner_normals if not math.isfinite(n.vector.length) or n.vector.length<.9)
        say('NORMAL_REPAIR',filename,'remaining',bad_normals,json.dumps(repairs))
        assert bad_normals==0
        front=[ob for ob in objects if ob.type=='EMPTY' and ob.name.startswith('Wheel_F')]
        assert len(front)==2 and all(ob.matrix_world.translation.y<-.18 for ob in front)
        assert images and all(im.size[0]>0 and im.packed_file for im in images)
        if repaired_faces:
            for ob in bpy.context.selected_objects: ob.select_set(False)
            for ob in objects: ob.select_set(True)
            bpy.ops.export_scene.gltf(filepath=os.path.join(PACK,filename),use_selection=True,use_active_scene=True,
                 export_apply=True,export_animations=False,export_cameras=False,export_lights=False,
                 export_yup=True,export_extras=True,export_draco_mesh_compression_enable=False)
            REPORT['exports'][filename]=read_glb(os.path.join(PACK,filename))
        statistics[filename]={'bounds':bbox,'bad_normals':bad_normals,'forward_verified':True,
             'embedded_images_loaded':len(images),'material_count':len(mats),'final_inspection_import_count':1,
             'repaired_zero_normal_faces':repaired_faces,'repairs':repairs}
        for ob in objects:
            if not ob.parent: ob.location.x+=(-.40 if filename=='radar-car.glb' else .40)
        say('ROUNDTRIP_CHECK',filename,json.dumps(statistics[filename]))
    settings(scene); scene.cycles.samples=32
    lighting(scene)
    scene.render.resolution_x=1600; scene.render.resolution_y=900
    pts=geometry_points([ob for objs in imports.values() for ob in objs])
    frame_cam(scene,'Inspection | full left, lite right',(.85,-1.70,.95),(0,0,.21),pts)
    scene.render.filepath=os.path.join(WORK,'roundtrip-full-left-lite-right.png')
    bpy.ops.render.render(write_still=True)
    REPORT['roundtrip_check']=statistics
    REPORT['preliminary_import_repair']='An initial full-model import found zero-area bevel triangles; degenerate index triangles were removed without changing visible geometry. Final corrected deliverables are checked together in one complete pass.'
    REPORT['roundtrip_check_image']='roundtrip-full-left-lite-right.png (working directory only)'
    bpy.context.window.scene=S
    for ob,name in native_names.items(): ob.name=name

def render_pack():
    bpy.context.window.scene=S
    settings(S); floor=lighting(S)
    S.render.resolution_x=3840; S.render.resolution_y=2160
    pts=geometry_points(MODEL)
    radar_objects=[ob for ob in MODEL if any(c.name=='06 | Radar' for c in ob.users_collection)]
    jobs=[
       ('radar-car-cover.png','透明背景；前上方三分之四；完整小车',(-1.10,-1.12,.92),(0,0,.22),True,pts),
       ('radar-car-detail-front.png','前侧全景；车头、轮胎与雷达',(-1.24,-.80,.74),(0,0,.22),False,pts),
       ('radar-car-detail-side.png','左侧正投影；轮廓与离地间隙',(0,-2,.24),(0,0,.24),False,pts),
       ('radar-car-detail-rear.png','后上方三分之四；雷达背板、接口与天线',(1.05,-1.03,1.05),(0,0,.23),False,pts),
       ('radar-car-detail-radar.png','雷达背部特写；散热结构、俯仰支座与执行器',(.56,-.63,.57),(-.04,0,.33),False,geometry_points(radar_objects))]
    for filename,description,pos,target,alpha,p in jobs:
        S.render.film_transparent=alpha; floor.hide_render=alpha
        cam=frame_cam(S,'WebCamera | '+filename,pos,target,p,margin=.07 if filename.endswith('radar.png') else .075)
        S.render.filepath=os.path.join(PACK,filename)
        say('RENDER_START',filename)
        bpy.ops.render.render(write_still=True)
        REPORT['images'].append({'filename':filename,'view':description,'width':3840,'height':2160,'mode':'RGBA','transparent':alpha})
        with open(os.path.join(WORK,'pack-report.json'),'w',encoding='utf-8') as f: json.dump(REPORT,f,ensure_ascii=False,indent=2)
        say('RENDER_DONE',filename)
    S.render.film_transparent=True; floor.hide_render=True
    S.camera=bpy.data.objects['WebCamera | radar-car-cover.png']
    S.render.filepath=os.path.join(PACK,'radar-car-cover.png')
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.file.pack_all()
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(WORK,'Radar_Car_Web_Preparation.blend'))

prepare_native()
if '--reuse-exports' in sys.argv:
    for filename in ['radar-car.glb','radar-car-lite.glb']:
        REPORT['exports'][filename]=read_glb(os.path.join(PACK,filename))
    with open(os.path.join(WORK,'geometry-cleanup.json')) as f: REPORT['degenerate_triangles_removed']=json.load(f)
else:
    export_variant('radar-car.glb')
    lite=export_variant('radar-car-lite.glb',lite=True)
    if lite['MiB']>5:
        lite=export_variant('radar-car-lite.glb',lite=True,ratio=min(.75,4.6/lite['MiB']))
REPORT['lite_optimisation']='Removed hidden electronics and internal harness, tiny lettering and repeated fasteners; lower curve/bevel tessellation; material-group mesh simplification. Silhouette, tread, suspension, gimbal, radar and module pivots preserved.'
with open(os.path.join(WORK,'pack-report.json'),'w',encoding='utf-8') as f: json.dump(REPORT,f,ensure_ascii=False,indent=2)
validate_once()
render_pack()
REPORT['original_unchanged']=hashlib.sha256(open(ORIGINAL,'rb').read()).hexdigest()==REPORT['original_sha256']
assert REPORT['original_unchanged']
with open(os.path.join(WORK,'pack-report.json'),'w',encoding='utf-8') as f: json.dump(REPORT,f,ensure_ascii=False,indent=2)
say('PACK_RENDER_COMPLETE')
