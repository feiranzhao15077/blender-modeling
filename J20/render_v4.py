"""Render a posed front view, its neutral comparison, and the actual rig motion."""
import bpy,os,json,glob,time,traceback,sys
OUT=r'E:\blender建模\J20'
scene=bpy.data.scenes['J20 | V4 articulated reference pose']
if bpy.context.window: bpy.context.window.scene=scene
scene.camera=scene.objects['J20 | Camera 09 FRONT REFERENCE POSE']
def enum_set(item,prop,value):
    allowed=[i.identifier for i in item.bl_rna.properties[prop].enum_items]
    if value not in allowed: raise ValueError((prop,value,allowed))
    setattr(item,prop,value)
try:
    pref=bpy.context.preferences.addons['cycles'].preferences
    available=[i.identifier for i in pref.bl_rna.properties['compute_device_type'].enum_items]
    if 'CUDA' in available:
        pref.compute_device_type='CUDA'; pref.get_devices()
        for device in pref.devices: device.use=device.type=='CUDA'
        modes=[i.identifier for i in scene.cycles.bl_rna.properties['device'].enum_items]
        if any(d.use for d in pref.devices) and 'GPU' in modes: scene.cycles.device='GPU'
except Exception as error: print('GPU fallback',str(error),flush=True)
for ob in scene.objects:
    if ob.type!='EMPTY' and not ob.get('purpose'): ob.hide_set(False)
for ob in bpy.data.collections['J20 | Construction'].objects:
    ob.hide_render=True; ob.hide_set(True)
scene.render.resolution_percentage=100
scene.render.resolution_x=1500; scene.render.resolution_y=950
scene.cycles.samples=48; scene.cycles.use_denoising=True
enum_set(scene.render.image_settings,'file_format','PNG')
completed=[]
def status(state,**kwargs):
    with open(os.path.join(OUT,'render_v4_status.json'),'w',encoding='utf-8') as f:
        json.dump({'status':state,'images':completed,**kwargs},f,ensure_ascii=False)
try:
    stills=[] if '--animation-only' in sys.argv else [(65,'J20_V4_正面参考姿态.png'),(1,'J20_V4_正面中立.png')]
    if not stills: completed=['J20_V4_正面参考姿态.png','J20_V4_正面中立.png']
    for frame,file in stills:
        scene.frame_set(frame); scene.render.filepath=os.path.join(OUT,file)
        bpy.ops.render.render(write_still=True); completed.append(file)
        status('stills',frame=frame); print('V4_STILL',file,flush=True)
    try: scene.render.engine='BLENDER_EEVEE'
    except TypeError as error:
        print('Realtime engine unavailable:',error,flush=True)
        scene.cycles.samples=8
    if hasattr(scene,'eevee'):
        eevee=scene.eevee
        if hasattr(eevee,'taa_render_samples'): eevee.taa_render_samples=16
    scene.render.resolution_x=900; scene.render.resolution_y=570
    scene.render.fps=30; scene.frame_start=1; scene.frame_end=165; scene.frame_step=1
    if hasattr(scene.render.image_settings,'media_type'):
        enum_set(scene.render.image_settings,'media_type','VIDEO')
    enum_set(scene.render.image_settings,'file_format','FFMPEG')
    enum_set(scene.render.ffmpeg,'format','MPEG4')
    enum_set(scene.render.ffmpeg,'codec','H264')
    enum_set(scene.render.ffmpeg,'constant_rate_factor','MEDIUM')
    enum_set(scene.render.ffmpeg,'audio_codec','NONE')
    movie=os.path.join(OUT,'J20_V4_动作演示.mp4'); scene.render.filepath=movie
    def progress(s,*args):
        if s.frame_current==1 or s.frame_current%15==0 or s.frame_current==165:
            status('animation',frame=s.frame_current,total=165)
            print('V4_ANIMATION_FRAME',s.frame_current,'/165',flush=True)
    bpy.app.handlers.render_post.append(progress)
    bpy.ops.render.render(animation=True)
    bpy.app.handlers.render_post.remove(progress)
    if not os.path.isfile(movie):
        alternatives=glob.glob(os.path.join(OUT,'J20_V4_动作演示*.mp4'))
        if len(alternatives)==1: os.replace(alternatives[0],movie)
        else: raise RuntimeError(('Expected animation movie missing',alternatives))
    if os.path.getsize(movie)<1024: raise RuntimeError('Animation movie is empty')
    status('complete',movie=movie,frames=165,fps=30,bytes=os.path.getsize(movie))
    print('V4_COMPLETE',movie,flush=True)
except Exception:
    status('failed',error=traceback.format_exc()); raise
