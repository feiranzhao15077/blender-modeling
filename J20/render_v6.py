import bpy,os,json,traceback
OUT=r'E:\blender建模\J20';s=bpy.context.scene
try:s.render.engine='CYCLES'
except TypeError:raise
try:
    prefs=bpy.context.preferences.addons['cycles'].preferences
    if 'CUDA' in {t[0] for t in prefs.get_device_types(bpy.context)}:
        prefs.compute_device_type='CUDA';prefs.refresh_devices()
        for d in prefs.devices:d.use=d.type=='CUDA'
        if any(d.use for d in prefs.devices):s.cycles.device='GPU'
except Exception:pass
settings=s.render.image_settings
if 'PNG' not in [i.identifier for i in settings.bl_rna.properties['file_format'].enum_items]:raise ValueError('PNG missing')
settings.file_format='PNG';s.cycles.use_denoising=True;s.render.resolution_percentage=100
views=[('01 FRONT THREE QUARTER','前侧',2000,1250,64),('05 FRONT ORTHOGRAPHIC','正视',1800,950,48),('04 PORT SIDE ORTHOGRAPHIC','侧视',1800,800,48),('03 TOP ORTHOGRAPHIC','俯视',1300,1500,48),('02 REAR THREE QUARTER','后侧',2000,1250,64),('10 NOZZLE DETAIL','喷口细节',1800,1200,64),('11 CANOPY DETAIL','座舱细节',1800,1200,64)]
done=[]
try:
    for camera,label,width,height,samples in views:
        s.camera=bpy.data.objects['J20 | Camera '+camera]
        s.render.resolution_x=width;s.render.resolution_y=height;s.cycles.samples=samples
        file='J20_V6_'+label+'.png';s.render.filepath=os.path.join(OUT,file)
        bpy.ops.render.render(write_still=True)
        done.append(file)
        with open(os.path.join(OUT,'v6_render_status.json'),'w',encoding='utf-8') as f:json.dump({'status':'running','images':done},f,ensure_ascii=False)
        print('V6_RENDER_COMPLETE',file,flush=True)
    with open(os.path.join(OUT,'v6_render_status.json'),'w',encoding='utf-8') as f:json.dump({'status':'complete','images':done},f,ensure_ascii=False)
except Exception:
    with open(os.path.join(OUT,'v6_render_status.json'),'w',encoding='utf-8') as f:json.dump({'status':'failed','images':done,'error':traceback.format_exc()},f,ensure_ascii=False)
    raise
