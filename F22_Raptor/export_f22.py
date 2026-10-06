"""Bake static detail into assembly meshes, retaining independent animated hinges."""
import bpy,os,json,struct
import io_scene_gltf2
OUT=os.path.dirname(os.path.abspath(__file__))
source=bpy.data.scenes['F-22 | Aerospace Laboratory']
bpy.context.window.scene=source;source.frame_set(1)
root=bpy.data.objects['F22_Raptor']
def belongs(ob):
    p=ob
    while p:
        if p==root:return True
        p=p.parent
    return False
objects=[o for o in source.objects if belongs(o)]
anchors=[o for o in objects if o.type=='EMPTY']
web=bpy.data.scenes.new('F22 | Web Export');web.frame_start=1;web.frame_end=660;web.render.fps=30
copies={}
for orig in anchors:
    clone=orig.copy();clone.name=orig.name+'__WEB';web.collection.objects.link(clone);copies[orig]=clone
for orig,clone in copies.items():
    clone.parent=copies.get(orig.parent);clone.matrix_parent_inverse=orig.matrix_parent_inverse.copy();clone.matrix_basis=orig.matrix_basis.copy()
deps=bpy.context.evaluated_depsgraph_get();buckets={a:[] for a in anchors}
for orig in objects:
    if orig.type not in ['MESH','CURVE','FONT']:continue
    par=orig.parent
    while par is not None and par not in buckets:par=par.parent
    buckets[par or root].append(orig)
triangles=0
for anchor,parts in buckets.items():
    if not parts:continue
    verts=[];faces=[];normals=[];material_indices=[];smooth=[];materials=[]
    for orig in parts:
        me=bpy.data.meshes.new_from_object(orig.evaluated_get(deps),preserve_all_data_layers=True,depsgraph=deps)
        transform=anchor.matrix_world.inverted()@orig.matrix_world;nt=transform.to_3x3().inverted().transposed()
        base=len(verts);verts.extend(tuple(transform@v.co) for v in me.vertices)
        for p in me.polygons:
            faces.append(tuple(base+i for i in p.vertices));smooth.append(p.use_smooth);triangles+=max(1,len(p.vertices)-2)
            mat=me.materials[p.material_index] if me.materials else None
            if mat not in materials:materials.append(mat)
            material_indices.append(materials.index(mat))
            for li in p.loop_indices:normals.append(tuple((nt@me.corner_normals[li].vector).normalized()))
        bpy.data.meshes.remove(me)
    me=bpy.data.meshes.new(anchor.name+' baked surfaces');me.from_pydata(verts,[],faces);me.update()
    for mat in materials:
        if mat:me.materials.append(mat)
    for p,mi,sm in zip(me.polygons,material_indices,smooth):p.material_index=mi;p.use_smooth=sm
    me.normals_split_custom_set(normals)
    ob=bpy.data.objects.new(anchor.name+' | surfaces__WEB',me);web.collection.objects.link(ob);ob.parent=copies[anchor]
    ob['Assembly']=anchor.name
bpy.context.window.scene=web
formats=[i[0] for i in io_scene_gltf2.get_format_items(None,bpy.context)]
binary=next(x for x in formats if x=='GLB')
prop=bpy.ops.export_scene.gltf.get_rna_type().properties['export_animation_mode']
scene_mode=next(i.identifier for i in prop.enum_items if i.identifier=='SCENE')
def finish_glb(path,animated):
    raw=open(path,'rb').read();length,typ=struct.unpack_from('<II',raw,12)
    d=json.loads(raw[20:20+length].decode('utf-8'))
    for node in d.get('nodes',[]):
        if 'name' in node:node['name']=node['name'].removesuffix('__WEB')
    for animation in d.get('animations',[]):animation['name']='F22_Exhibition'
    d['asset']['copyright']='Original F-22 exterior-reference-based portfolio model for the project owner.'
    d['asset']['extras']={'units':'metres','length':18.9,'wingspan':13.6,'height':5.1,
                        'internalSystems':'Illustrative, not engineering CAD',
                        'animationSegmentsSeconds':{'turntable':[0,8],'weaponBay':[9,13],'takeoff':[14,22]}}
    txt=json.dumps(d,separators=(',',':'),ensure_ascii=False).encode('utf-8');txt+=b' '*((-len(txt))%4)
    tail=raw[20+length:]
    new=struct.pack('<4sII',b'glTF',2,20+len(txt)+len(tail))+struct.pack('<II',len(txt),typ)+txt+tail
    open(path,'wb').write(new)
    # One necessary structure check: buffers and every accessor stay inside the GLB.
    for view in d.get('bufferViews',[]):
        assert view.get('byteOffset',0)+view['byteLength']<=d['buffers'][view['buffer']]['byteLength']
    return {'file':os.path.basename(path),'bytes':len(new),'nodes':len(d.get('nodes',[])),
            'meshes':len(d.get('meshes',[])),'triangles':triangles,'animations':[a['name'] for a in d.get('animations',[])]}
reports=[]
for filename,animated in [('F22_Raptor.glb',False),('F22_Raptor_Animated.glb',True)]:
    web.frame_set(1);path=os.path.join(OUT,filename)
    bpy.ops.export_scene.gltf(filepath=path,export_format=binary,use_selection=False,use_active_scene=True,
        export_animations=animated,export_animation_mode=scene_mode,export_frame_range=True,
        export_anim_scene_split_object=False,export_extras=True,export_yup=True,export_cameras=False,export_lights=False)
    reports.append(finish_glb(path,animated));print('F22_WEB_DONE '+filename,flush=True)
bpy.context.window.scene=source
bpy.data.scenes.remove(web)
with open(os.path.join(OUT,'web_export_report.json'),'w',encoding='utf-8') as f:json.dump(reports,f,ensure_ascii=False,indent=2)
print(json.dumps(reports),flush=True)
