import bpy,os,json
OUT=r'E:\blender建模\J20'
s=bpy.context.scene
try:s.render.engine='CYCLES'
except TypeError:raise
s.cycles.samples=48;s.cycles.use_denoising=True
try:
    prefs=bpy.context.preferences.addons['cycles'].preferences
    opts={t[0] for t in prefs.get_device_types(bpy.context)}
    if 'CUDA' in opts:
        prefs.compute_device_type='CUDA';prefs.refresh_devices()
        for d in prefs.devices:d.use=d.type=='CUDA'
        if any(d.use for d in prefs.devices):s.cycles.device='GPU'
except Exception:pass
image=s.render.image_settings
formats=[i.identifier for i in image.bl_rna.properties['file_format'].enum_items]
if 'PNG' not in formats:raise ValueError(formats)
image.file_format='PNG'
s.render.resolution_x=1600;s.render.resolution_y=1050;s.render.resolution_percentage=100
for label,filename in [('09 FRONT REFERENCE POSE','J20_V5_正面.png'),('01 FRONT THREE QUARTER','J20_V5_前侧.png')]:
    s.camera=bpy.data.objects['J20 | Camera '+label]
    s.render.filepath=os.path.join(OUT,filename)
    bpy.ops.render.render(write_still=True)
    print('V5_RENDER_COMPLETE',filename,flush=True)
print('V5_ALL_RENDERS_COMPLETE',flush=True)
