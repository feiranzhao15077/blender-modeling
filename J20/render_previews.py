import bpy
import os
import json
import traceback

out=r'E:\blender建模\J20'
scene=bpy.context.scene
if 'J20 | Reference exterior model' in bpy.data.scenes:
    scene=bpy.data.scenes['J20 | Reference exterior model']
    if bpy.context.window:
        bpy.context.window.scene=scene
try:
    prefs=bpy.context.preferences.addons['cycles'].preferences
    allowed=[v.identifier for v in prefs.bl_rna.properties['compute_device_type'].enum_items]
    if 'CUDA' in allowed:
        prefs.compute_device_type='CUDA'
    elif 'OPTIX' in allowed:
        prefs.compute_device_type='OPTIX'
    prefs.get_devices()
    use_gpu=False
    for dev in prefs.devices:
        dev.use=dev.type in ('OPTIX','CUDA')
        use_gpu=use_gpu or dev.use
    if use_gpu:
        choices=[i.identifier for i in scene.cycles.bl_rna.properties['device'].enum_items]
        if 'GPU' in choices:
            scene.cycles.device='GPU'
    print('Rendering devices:',[(d.name,d.type,d.use) for d in prefs.devices],flush=True)
except Exception as e:
    print('GPU setup fallback:',str(e),flush=True)

scene.cycles.samples=64
scene.cycles.use_denoising=True
scene.render.resolution_x=1600
scene.render.resolution_y=1050
scene.render.resolution_percentage=100
scene.render.image_settings.file_format='PNG'
scene.view_settings.exposure=.65
# hide_set is modeling visibility only, but explicitly clear it in the render process.
for ob in scene.objects:
    if ob.name.startswith('J20 |') and ob.type!='EMPTY':
        ob.hide_set(False)

views=[('01 FRONT THREE QUARTER','J20_front_preview.png'),
       ('02 REAR THREE QUARTER','J20_rear_preview.png'),
       ('03 TOP ORTHOGRAPHIC','J20_top_preview.png')]
try:
    for view,file in views:
        scene.camera=scene.objects['J20 | Camera '+view]
        scene.render.filepath=os.path.join(out,file)
        bpy.ops.render.render(write_still=True)
        print('FINISHED_VIEW',file,flush=True)
    with open(os.path.join(out,'render_status.json'),'w',encoding='utf-8') as stream:
        json.dump({'status':'complete','images':[v[1] for v in views]},stream)
except Exception:
    with open(os.path.join(out,'render_status.json'),'w',encoding='utf-8') as stream:
        json.dump({'status':'failed','error':traceback.format_exc()},stream)
    raise
