"""Convert evaluated geometry into one mesh per transformable assembly node.
The original editable scene is left intact; only the website GLB is consolidated.
"""
import bpy, os, json
from mathutils import Matrix

OUT=os.path.dirname(os.path.abspath(__file__))
source=bpy.context.scene
source.frame_set(1)
bpy.context.view_layer.update()
root=bpy.data.objects['SAR_Satellite']
model=[root]+list(root.children_recursive)
deps=bpy.context.evaluated_depsgraph_get()
original_names={ob:ob.name for ob in model}
for ob in model: ob.name='SOURCE | '+original_names[ob]

web=bpy.data.scenes.new('EO-01 | web asset')
web.render.fps=24
web.frame_start=1;web.frame_end=493
copies={};created=[];groups={}
for ob in model:
    if ob.type!='EMPTY': continue
    dup=ob.copy();dup.name=original_names[ob]
    web.collection.objects.link(dup);copies[ob]=dup;created.append(dup)
for ob,dup in copies.items():
    dup.parent=copies.get(ob.parent)
    dup.matrix_local=ob.matrix_local.copy()
for ob in model:
    if ob.type not in ['MESH','CURVE','FONT']: continue
    ev=ob.evaluated_get(deps)
    me=bpy.data.meshes.new_from_object(ev,preserve_all_data_layers=True,depsgraph=deps)
    dup=bpy.data.objects.new(original_names[ob],me)
    web.collection.objects.link(dup)
    dup.parent=copies.get(ob.parent)
    dup.matrix_local=ob.matrix_local.copy()
    groups.setdefault(dup.parent,[]).append(dup)
    created.append(dup)

bpy.context.window.scene=web
for parent,objects in groups.items():
    bpy.ops.object.select_all(action='DESELECT')
    for ob in objects: ob.select_set(True)
    bpy.context.view_layer.objects.active=objects[0]
    bpy.ops.object.join()
    joined=bpy.context.view_layer.objects.active
    joined.name=parent.name+' | Geometry'
    joined.data.transform(joined.matrix_local)
    joined.matrix_local=Matrix.Identity(4)
    if joined.data.uv_layers:
        joined.data.uv_layers.active_index=0
        joined.data.uv_layers[0].active_render=True
    joined['assembly']=parent.name

web.frame_set(1)
for ob in web.objects: ob.select_set(True)
props=bpy.ops.export_scene.gltf.get_rna_type().properties
kwargs=dict(filepath=os.path.join(OUT,'SAR_Satellite_Web.glb'),use_selection=True,
    use_active_scene=True,
    export_animations=True,export_force_sampling=True,export_frame_step=2,
    export_frame_range=False,export_anim_slide_to_zero=True,export_extras=True,
    export_yup=True,export_apply=False,export_cameras=False,export_lights=False)
# Operator enum identifiers are checked against this Blender runtime.
for prop,value in [('export_animation_mode','NLA_TRACKS'),('export_image_format','AUTO'),('export_materials','EXPORT')]:
    allowed=[i.identifier for i in props[prop].enum_items]
    if value in allowed: kwargs[prop]=value
kwargs={k:v for k,v in kwargs.items() if k in props.keys()}
bpy.ops.export_scene.gltf(**kwargs)
tris=0
for ob in web.objects:
    if ob.type=='MESH': ob.data.calc_loop_triangles();tris+=len(ob.data.loop_triangles)
report_path=os.path.join(OUT,'Model_Report.json')
with open(report_path,encoding='utf-8') as f: report=json.load(f)
report.update(web_mesh_objects=sum(ob.type=='MESH' for ob in web.objects),web_triangles=tris,
              web_glb_bytes=os.path.getsize(os.path.join(OUT,'SAR_Satellite_Web.glb')))
with open(report_path,'w',encoding='utf-8') as f: json.dump(report,f,indent=2,ensure_ascii=False)
print('WEB_EXPORT_COMPLETE',json.dumps({k:report[k] for k in ['web_mesh_objects','web_triangles','web_glb_bytes']}),flush=True)
# No changes to the source .blend are saved by this exporter.
