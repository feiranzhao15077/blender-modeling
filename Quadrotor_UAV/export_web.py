"""Bake evaluable surfaces for GLB; preserve all editable source objects."""
import bpy, os, json, struct, re
import io_scene_gltf2
OUT=os.path.dirname(os.path.abspath(__file__))
source=bpy.data.scenes['QX-450 | Research Quadrotor']
bpy.context.window.scene=source;source.frame_set(1)
deps=bpy.context.evaluated_depsgraph_get()
objects=[o for c in source.collection.children if c.name!='QX | 90 Studio' for o in c.objects]
web=bpy.data.scenes.new('QX | Web export temporary')
web.frame_start=1;web.frame_end=400;web.render.fps=30
root=bpy.data.objects['Quadrotor_UAV']
anchors=[root]+[o for o in objects if o.type=='EMPTY' and o.parent==root]
anchors += [o for o in objects if o.type=='EMPTY' and o.name.startswith('Propeller_') and o.parent and o.parent.name=='Propeller_System']
copies={}
for orig in anchors:
    clone=orig.copy();clone.name=orig.name+'__WEB'
    web.collection.objects.link(clone);copies[orig]=clone
for orig,clone in copies.items():
    clone.parent=copies.get(orig.parent)
    clone.matrix_parent_inverse=orig.matrix_parent_inverse.copy()
    clone.matrix_basis=orig.matrix_basis.copy()

# Consolidate screws, housings, lettering and wires per assembly group.
# Source .blend retains all 784 individually editable objects.
buckets={o:[] for o in anchors}
for orig in objects:
    if orig.type not in ['MESH','FONT','CURVE']:continue
    parent=orig.parent
    while parent not in buckets and parent is not None:parent=parent.parent
    buckets[parent if parent is not None else root].append(orig)
for anchor,parts in buckets.items():
    if not parts:continue
    verts=[];faces=[];uvs=[];normals=[];material_indices=[];smooth=[];materials=[]
    for orig in parts:
        data=bpy.data.meshes.new_from_object(orig.evaluated_get(deps),preserve_all_data_layers=True,depsgraph=deps)
        transform=anchor.matrix_world.inverted() @ orig.matrix_world
        normal_transform=transform.to_3x3().inverted().transposed()
        base=len(verts)
        verts.extend(tuple(transform@v.co) for v in data.vertices)
        uv=data.uv_layers.active
        for p in data.polygons:
            faces.append(tuple(base+i for i in p.vertices));smooth.append(p.use_smooth)
            mat=data.materials[p.material_index] if data.materials else None
            if mat not in materials:materials.append(mat)
            material_indices.append(materials.index(mat))
            for loop in p.loop_indices:
                uvs.append(tuple(uv.data[loop].uv) if uv else (0,0))
                normals.append(tuple((normal_transform@data.corner_normals[loop].vector).normalized()))
        bpy.data.meshes.remove(data)
    merged=bpy.data.meshes.new(anchor.name+' | web surfaces')
    merged.from_pydata(verts,[],faces);merged.update()
    for mat in materials:
        if mat:merged.materials.append(mat)
    for p,mi,sm in zip(merged.polygons,material_indices,smooth):p.material_index=mi;p.use_smooth=sm
    layer=merged.uv_layers.new(name='Physical_Surface')
    for i,uv in enumerate(uvs):layer.data[i].uv=uv
    merged.normals_split_custom_set(normals)
    ob=bpy.data.objects.new(anchor.name+' | Web Geometry__WEB',merged)
    web.collection.objects.link(ob);ob.parent=copies[anchor]
bpy.context.window.scene=web
formats=[i[0] for i in io_scene_gltf2.get_format_items(None,bpy.context)]
binary=next(i for i in formats if i=='GLB')

def clean_glb(path,animate):
    raw=open(path,'rb').read()
    length,typ=struct.unpack_from('<II',raw,12)
    d=json.loads(raw[20:20+length].decode('utf-8'))
    for node in d.get('nodes',[]):
        if 'name' in node:node['name']=node['name'].removesuffix('__WEB')
    if animate:
        for anim in d.get('animations',[]):anim['name']='360_Turntable_and_Exploded_Assembly'
    d.setdefault('asset',{})['copyright']='Original QX-450 model created for the owner of this project.'
    txt=json.dumps(d,separators=(',',':'),ensure_ascii=False).encode('utf-8')
    txt+=b' '*((-len(txt))%4)
    tail=raw[20+length:]
    rebuilt=struct.pack('<4sII',b'glTF',2,20+len(txt)+len(tail))+struct.pack('<II',len(txt),typ)+txt+tail
    open(path,'wb').write(rebuilt)
    return {'file':os.path.basename(path),'bytes':len(rebuilt),'nodes':len(d.get('nodes',[])),'meshes':len(d.get('meshes',[])),'animations':len(d.get('animations',[]))}

report=[]
for filename,animate in [('QX450_Web.glb',False),('QX450_Web_Animated.glb',True)]:
    web.frame_set(1)
    path=os.path.join(OUT,filename)
    bpy.ops.export_scene.gltf(filepath=path,export_format=binary,use_selection=False,use_active_scene=True,
        export_animations=animate,export_animation_mode='SCENE',export_frame_range=True,
        export_anim_scene_split_object=False,export_extras=True,export_yup=True,
        export_cameras=False,export_lights=False)
    report.append(clean_glb(path,animate))
    print('QX_WEB_DONE '+filename,flush=True)
bpy.context.window.scene=source
open(os.path.join(OUT,'web_export_report.json'),'w',encoding='utf-8').write(json.dumps(report,ensure_ascii=False,indent=2))
print(json.dumps(report),flush=True)
