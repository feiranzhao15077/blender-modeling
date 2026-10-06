import bpy
import os
import json
import traceback

OUT=r'E:\blender建模\J20'
scene=bpy.data.scenes['J20 | Optimized reference exterior']
if bpy.context.window: bpy.context.window.scene=scene
try:
    prefs=bpy.context.preferences.addons['cycles'].preferences
    allowed=[v.identifier for v in prefs.bl_rna.properties['compute_device_type'].enum_items]
    choice='CUDA' if 'CUDA' in allowed else ('OPTIX' if 'OPTIX' in allowed else None)
    if choice:
        prefs.compute_device_type=choice
        prefs.get_devices()
        for d in prefs.devices: d.use=d.type==choice
        types=[v.identifier for v in scene.cycles.bl_rna.properties['device'].enum_items]
        if any(d.use for d in prefs.devices) and 'GPU' in types: scene.cycles.device='GPU'
except Exception as e: print('Render device fallback:',str(e),flush=True)
scene.cycles.use_denoising=True
scene.render.resolution_percentage=100
for ob in scene.objects:
    if ob.type!='EMPTY': ob.hide_set(False)

views=[
 ('01 FRONT THREE QUARTER','J20_优化_前侧.png',1600,1000,64),
 ('02 REAR THREE QUARTER','J20_优化_后侧.png',1600,1000,64),
 ('03 TOP ORTHOGRAPHIC','J20_优化_俯视.png',1000,1400,48),
 ('04 PORT SIDE ORTHOGRAPHIC','J20_优化_侧视.png',1400,660,48),
 ('05 FRONT ORTHOGRAPHIC','J20_优化_正视.png',1400,660,48),
 ('06 REAR ORTHOGRAPHIC','J20_优化_后视.png',1400,660,48)
]
try:
    for name,path,w,h,samples in views:
        scene.camera=scene.objects['J20 | Camera '+name]
        scene.render.resolution_x=w; scene.render.resolution_y=h; scene.cycles.samples=samples
        scene.render.filepath=os.path.join(OUT,path)
        bpy.ops.render.render(write_still=True)
        print('FINISHED_V2',path,flush=True)
    with open(os.path.join(OUT,'render_v2_status.json'),'w',encoding='utf-8') as f:
        json.dump({'status':'complete','images':[v[1] for v in views]},f,ensure_ascii=False)
except Exception:
    with open(os.path.join(OUT,'render_v2_status.json'),'w',encoding='utf-8') as f:
        json.dump({'status':'failed','error':traceback.format_exc()},f,ensure_ascii=False)
    raise
