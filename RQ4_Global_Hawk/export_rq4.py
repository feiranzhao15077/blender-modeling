"""Bake final surfaces and consolidate by assembly for efficient web display."""
import bpy,os,json,struct
import io_scene_gltf2
OUT=os.path.dirname(os.path.abspath(__file__))
source=bpy.data.scenes['RQ-4 | Global Hawk Research Display']
bpy.context.window.scene=source;source.frame_set(1)
deps=bpy.context.evaluated_depsgraph_get()
objects=list(bpy.data.collections['RQ4 | Aircraft Assemblies'].objects)
anchors=[o for o in objects if o.type=='EMPTY']
web=bpy.data.scenes.new('RQ4 | Web Export')
web.frame_start=1;web.frame_end=480;web.render.fps=30
copies={}
for orig in anchors:
    clone=orig.copy();clone.name=orig.name+'__WEB';web.collection.objects.link(clone);copies[orig]=clone
for orig,clone in copies.items():
    clone.parent=copies.get(orig.parent);clone.matrix_parent_inverse=orig.matrix_parent_inverse.copy();clone.matrix_basis=orig.matrix_basis.copy()

buckets={a:[] for a in anchors}
for orig in objects:
    if orig.type not in ['MESH','CURVE','FONT']:continue
    par=orig.parent
    while par is not None and par not in buckets:par=par.parent
    buckets[par if par is not None else bpy.data.objects['RQ4_Global_Hawk']].append(orig)
triangles=0
for anchor,parts in buckets.items():
    if not parts:continue
    verts=[];faces=[];normals=[];mi=[];smooth=[];materials=[]
    for orig in parts:
        data=bpy.data.meshes.new_from_object(orig.evaluated_get(deps),preserve_all_data_layers=True,depsgraph=deps)
        transform=anchor.matrix_world.inverted()@orig.matrix_world
        normal_transform=transform.to_3x3().inverted().transposed()
        base=len(verts);verts.extend(tuple(transform@v.co) for v in data.vertices)
        for p in data.polygons:
            faces.append(tuple(base+i for i in p.vertices));smooth.append(p.use_smooth);triangles+=max(1,len(p.vertices)-2)
            mat=data.materials[p.material_index] if data.materials else None
            if mat not in materials:materials.append(mat)
            mi.append(materials.index(mat))
            for loop in p.loop_indices:normals.append(tuple((normal_transform@data.corner_normals[loop].vector).normalized()))
        bpy.data.meshes.remove(data)
    me=bpy.data.meshes.new(anchor.name+' | baked web surfaces');me.from_pydata(verts,[],faces);me.update()
    for mat in materials:
        if mat:me.materials.append(mat)
    for p,idx,sm in zip(me.polygons,mi,smooth):p.material_index=idx;p.use_smooth=sm
    me.normals_split_custom_set(normals)
    ob=bpy.data.objects.new(anchor.name+' | surfaces__WEB',me);web.collection.objects.link(ob);ob.parent=copies[anchor]
    ob['Assembly']=anchor.name
bpy.context.window.scene=web
formats=[i[0] for i in io_scene_gltf2.get_format_items(None,bpy.context)]
binary=next(x for x in formats if x=='GLB')
anim_modes=[i.identifier for i in bpy.ops.export_scene.gltf.get_rna_type().properties['export_animation_mode'].enum_items]
scene_mode=next(x for x in anim_modes if x=='SCENE')

def describe_and_name(path,animated):
    raw=open(path,'rb').read();length,typ=struct.unpack_from('<II',raw,12)
    d=json.loads(raw[20:20+length].decode('utf-8'))
    for node in d.get('nodes',[]):
        if 'name' in node:node['name']=node['name'].removesuffix('__WEB')
    for anim in d.get('animations',[]):anim['name']='RQ4_Demonstration'
    d['asset']['copyright']='Original reference-based RQ4 portfolio model for the project owner.'
    d['asset']['extras']={'units':'metres','length':14.5,'wingspan':39.9,'internalEquipment':'illustrative',
                          'animationSegments':{'turntableSeconds':[0,8],'explodedAndReassemblySeconds':[8,16]}}
    txt=json.dumps(d,separators=(',',':'),ensure_ascii=False).encode('utf-8');txt+=b' '*((-len(txt))%4)
    tail=raw[20+length:]
    new=struct.pack('<4sII',b'glTF',2,20+len(txt)+len(tail))+struct.pack('<II',len(txt),typ)+txt+tail
    open(path,'wb').write(new)
    return {'file':os.path.basename(path),'bytes':len(new),'nodes':len(d.get('nodes',[])),'meshes':len(d.get('meshes',[])),
            'triangles':triangles,'animations':[a['name'] for a in d.get('animations',[])]}

reports=[]
for filename,animated in [('RQ4_Global_Hawk.glb',False),('RQ4_Global_Hawk_Animated.glb',True)]:
    web.frame_set(1);path=os.path.join(OUT,filename)
    bpy.ops.export_scene.gltf(filepath=path,export_format=binary,use_selection=False,use_active_scene=True,
        export_animations=animated,export_animation_mode=scene_mode,export_frame_range=True,
        export_anim_scene_split_object=False,export_extras=True,export_yup=True,export_cameras=False,export_lights=False)
    reports.append(describe_and_name(path,animated))
    print('RQ4_WEB_DONE '+filename,flush=True)
bpy.context.window.scene=source
bpy.data.scenes.remove(web)
with open(os.path.join(OUT,'web_export_report.json'),'w',encoding='utf-8') as f:json.dump(reports,f,ensure_ascii=False,indent=2)
print(json.dumps(reports),flush=True)
