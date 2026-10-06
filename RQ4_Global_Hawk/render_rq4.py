"""Render saved RQ4 source with Cycles GPU; use Eevee for animation previews."""
import bpy, os, sys, json
OUT=os.path.dirname(os.path.abspath(__file__))
SC=bpy.data.scenes['RQ-4 | Global Hawk Research Display']
bpy.context.window.scene=SC

def enum_set(ob,prop,value):
    ids=[i.identifier for i in ob.bl_rna.properties[prop].enum_items]
    if value in ids:setattr(ob,prop,value)

cp=bpy.context.preferences.addons.get('cycles')
if cp:
    prefs=cp.preferences
    modes=[x[0] for x in prefs.get_device_types(bpy.context)]
    for mode in ['CUDA','HIP','ONEAPI','METAL','OPTIX']:
        if mode not in modes:continue
        try:
            prefs.compute_device_type=mode
            devs=prefs.get_devices_for_type(mode)
            gpu=[d for d in devs if d.type==mode]
            if gpu:
                for d in prefs.devices:d.use=d in gpu
                enum_set(SC.cycles,'device','GPU')
                print('RQ4_RENDER_GPU '+mode+' '+str([d.name for d in gpu]),flush=True)
                break
        except Exception:continue
mode=sys.argv[sys.argv.index('--')+1] if '--' in sys.argv else 'hero'
for mk in SC.timeline_markers:mk.camera=None

if mode in ['hero','details','all','draft','final']:
    SC.render.resolution_x=1800;SC.render.resolution_y=1200;SC.render.resolution_percentage=100
    SC.cycles.samples=80;SC.cycles.use_denoising=True
    if mode=='draft':
        SC.render.resolution_x=1080;SC.render.resolution_y=720;SC.cycles.samples=32
    shots=[('RQ4_Hero.png',1,'RQ4_Camera_Hero')]
    details=[('RQ4_Exploded.png',330,'RQ4_Camera_Exploded'),('RQ4_EOIR_Detail.png',1,'RQ4_Camera_EOIR_Closeup'),
             ('RQ4_Engine_Detail.png',1,'RQ4_Camera_Engine_Closeup'),('RQ4_Gear_Detail.png',1,'RQ4_Camera_Gear_Closeup')]
    if mode=='details':shots=details
    if mode in ['all','final']:shots+=details
    if mode=='draft':shots=[('RQ4_Draft.png',1,'RQ4_Camera_Hero')]
    for filename,frame,cam in shots:
        SC.frame_set(frame);SC.camera=bpy.data.objects[cam]
        SC.render.filepath=os.path.join(OUT,filename)
        bpy.ops.render.render(write_still=True,scene=SC.name)
        print('RQ4_RENDER_DONE '+filename,flush=True)
if mode in ['orthographic','final']:
    SC.cycles.samples=48;SC.cycles.use_denoising=True
    SC.frame_set(1)
    studio=bpy.data.collections['RQ4 | Exhibition Studio']
    for o in studio.objects:
        if o.type in ['MESH','CURVE','FONT']:o.hide_render=True
    SC.render.film_transparent=True
    for filename,cam,size in [('RQ4_Top.png','RQ4_Camera_Top',(1800,900)),('RQ4_Front.png','RQ4_Camera_Front',(1800,550)),('RQ4_Side.png','RQ4_Camera_Side',(1600,650))]:
        SC.camera=bpy.data.objects[cam];SC.render.resolution_x,SC.render.resolution_y=size
        SC.render.filepath=os.path.join(OUT,filename)
        enum_set(SC.render.image_settings,'color_mode','RGBA')
        bpy.ops.render.render(write_still=True,scene=SC.name)
        print('RQ4_RENDER_DONE '+filename,flush=True)
elif mode=='animation':
    for engine in ['BLENDER_EEVEE_NEXT','BLENDER_EEVEE']:
        try:SC.render.engine=engine;break
        except TypeError:continue
    SC.render.resolution_x=960;SC.render.resolution_y=640;SC.render.resolution_percentage=100
    if hasattr(SC,'eevee'):
        if hasattr(SC.eevee,'taa_render_samples'):SC.eevee.taa_render_samples=24
    enum_set(SC.render.image_settings,'media_type','VIDEO')
    enum_set(SC.render.image_settings,'file_format','FFMPEG')
    enum_set(SC.render.image_settings,'color_mode','RGB')
    enum_set(SC.render.ffmpeg,'format','MPEG4');enum_set(SC.render.ffmpeg,'codec','H264')
    enum_set(SC.render.ffmpeg,'constant_rate_factor','MEDIUM')
    SC.render.fps=15;SC.frame_step=2
    for filename,start,end,cam in [('RQ4_Turntable_360.mp4',1,239,'RQ4_Camera_Hero'),('RQ4_Exploded_Assembly.mp4',241,479,'RQ4_Camera_Exploded')]:
        SC.frame_start=start;SC.frame_end=end;SC.camera=bpy.data.objects[cam]
        SC.render.filepath=os.path.join(OUT,filename)
        bpy.ops.render.render(animation=True,scene=SC.name)
        print('RQ4_MOVIE_DONE '+filename,flush=True)
