"""Native Blender camera renders of the saved V3 asset."""
import bpy,os,json,traceback
from mathutils import Vector
OUT=r'E:\blender建模\J20'
scene=bpy.data.scenes['J20 | V3 refined exterior']
if bpy.context.window: bpy.context.window.scene=scene
try:
    prefs=bpy.context.preferences.addons['cycles'].preferences
    types=[v.identifier for v in prefs.bl_rna.properties['compute_device_type'].enum_items]
    if 'CUDA' in types:
        prefs.compute_device_type='CUDA'; prefs.get_devices()
        for d in prefs.devices: d.use=d.type=='CUDA'
        modes=[v.identifier for v in scene.cycles.bl_rna.properties['device'].enum_items]
        if any(d.use for d in prefs.devices) and 'GPU' in modes: scene.cycles.device='GPU'
except Exception as error: print('GPU fallback',str(error),flush=True)
scene.cycles.use_denoising=True; scene.render.resolution_percentage=100
for ob in scene.objects:
    if ob.type!='EMPTY' and not ob.get('purpose'): ob.hide_set(False)
for ob in bpy.data.collections['J20 | Construction'].objects:
    ob.hide_render=True; ob.hide_set(True)

views=[
 ('07 DSI DETAIL','J20_V3_进气道.png',1400,950,64),
 ('01 FRONT THREE QUARTER','J20_V3_前侧.png',1600,1000,64),
 ('04 PORT SIDE ORTHOGRAPHIC','J20_V3_侧视.png',1400,660,48),
 ('05 FRONT ORTHOGRAPHIC','J20_V3_正视.png',1400,660,48),
 ('06 REAR ORTHOGRAPHIC','J20_V3_后视.png',1400,660,48),
 ('03 TOP ORTHOGRAPHIC','J20_V3_俯视.png',1000,1400,48),
 ('02 REAR THREE QUARTER','J20_V3_后侧.png',1600,1000,64),
 ('08 UNDERBODY INSPECTION','J20_V3_腹部.png',1400,950,48)
]
camera_data=bpy.data.cameras.new('J20 | Underbody inspection camera')
inspection=bpy.data.objects.new('J20 | Camera 08 UNDERBODY INSPECTION',camera_data)
scene.collection.objects.link(inspection)
inspection.location=(-15,-16,-8)
inspection.rotation_euler=(Vector((-.5,0,1.65))-inspection.location).to_track_quat('-Z','Y').to_euler()
camera_data.lens=48
light_data=next(o.data for o in bpy.data.collections['J20 | Studio'].objects if o.type=='LIGHT').copy()
fill=bpy.data.objects.new('J20 | Temporary belly inspection fill',light_data)
scene.collection.objects.link(fill); fill.location=(0,-4,-7)
fill.rotation_euler=(Vector((0,0,1.7))-fill.location).to_track_quat('-Z','Y').to_euler()
light_data.energy=1900; light_data.size=11; fill.hide_render=True
completed=[]
try:
    for name,file,width,height,samples in views:
        underbody=name.startswith('08')
        scene.objects['J20 | Studio ground'].hide_render=underbody
        fill.hide_render=not underbody
        scene.camera=scene.objects['J20 | Camera '+name]
        scene.render.resolution_x=width; scene.render.resolution_y=height
        scene.cycles.samples=samples; scene.render.filepath=os.path.join(OUT,file)
        bpy.ops.render.render(write_still=True)
        completed.append(file)
        with open(os.path.join(OUT,'render_v3_status.json'),'w',encoding='utf-8') as f:
            json.dump({'status':'running','images':completed},f,ensure_ascii=False)
        print('FINISHED_V3',file,flush=True)
    with open(os.path.join(OUT,'render_v3_status.json'),'w',encoding='utf-8') as f:
        json.dump({'status':'complete','images':completed},f,ensure_ascii=False)
except Exception:
    with open(os.path.join(OUT,'render_v3_status.json'),'w',encoding='utf-8') as f:
        json.dump({'status':'failed','error':traceback.format_exc(),'images':completed},f,ensure_ascii=False)
    raise
