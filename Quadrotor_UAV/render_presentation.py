"""Render saved QX model with Cycles GPU. Usage -- hero / details / animation."""
import bpy, os, sys, json
OUT=os.path.dirname(os.path.abspath(__file__))
SC=bpy.data.scenes['QX-450 | Research Quadrotor']
bpy.context.window.scene=SC

def set_enum(obj,prop,value):
    ids=[i.identifier for i in obj.bl_rna.properties[prop].enum_items]
    if value in ids:setattr(obj,prop,value)

cp=bpy.context.preferences.addons.get('cycles')
if cp:
    prefs=cp.preferences
    modes=[i[0] for i in prefs.get_device_types(bpy.context)]
    for mode in ['CUDA','HIP','ONEAPI','METAL','OPTIX']:
        if mode in modes:
            prefs.compute_device_type=mode
            devices=prefs.get_devices_for_type(mode)
            gpus=[d for d in devices if d.type==mode]
            if gpus:
                for d in prefs.devices:d.use=d in gpus
                set_enum(SC.cycles,'device','GPU')
                break
set_enum(SC.cycles,'denoiser','OPENIMAGEDENOISE')
mode=sys.argv[sys.argv.index('--')+1] if '--' in sys.argv else 'hero'

if mode in ['hero','details','all']:
    # Camera-bound timeline markers are for movies. Explicit still shots use named cameras.
    for marker in SC.timeline_markers:marker.camera=None
    SC.render.resolution_x=1600;SC.render.resolution_y=1200;SC.render.resolution_percentage=100
    SC.cycles.samples=96;SC.cycles.use_denoising=True
    detail_shots=[
        ('QX450_Exploded.png',300,'Camera_Exploded'),
        ('QX450_Motor_Detail.png',1,'Camera_Motor_Closeup'),
        ('QX450_Gimbal_Detail.png',1,'Camera_Gimbal_Closeup'),
        ('QX450_Electronics_Detail.png',300,'Camera_Electronics_Closeup')]
    shots=[('QX450_Hero.png',1,'Camera_Hero')] if mode=='hero' else detail_shots
    if mode=='all':shots=[('QX450_Hero.png',1,'Camera_Hero')]+detail_shots
    for filename,frame,camera in shots:
        SC.frame_set(frame);SC.camera=bpy.data.objects[camera]
        if camera=='Camera_Electronics_Closeup':
            excluded={'Main_Body','Front_Sensor_Module','Communication_Module','Propeller_System','Camera_Gimbal','Battery_Module','Landing_Gear','Carbon_Frame','Motor_FL','Motor_FR','Motor_RL','Motor_RR'}
            for o in SC.objects:
                parent=o.parent
                while parent:
                    if parent.name in excluded:o.hide_render=True;break
                    parent=parent.parent
        SC.render.filepath=os.path.join(OUT,filename)
        bpy.ops.render.render(write_still=True,scene=SC.name)
        print('QX_RENDER_DONE '+filename,flush=True)

elif mode=='animation':
    # Smooth native H.264 videos. Stills above retain Cycles quality.
    for engine in ['BLENDER_EEVEE_NEXT','BLENDER_EEVEE']:
        try:
            SC.render.engine=engine
            break
        except TypeError:pass
    SC.render.resolution_x=960;SC.render.resolution_y=720;SC.render.resolution_percentage=100
    if hasattr(SC,'eevee'):SC.eevee.taa_render_samples=32
    set_enum(SC.render.image_settings,'media_type','VIDEO')
    set_enum(SC.render.image_settings,'file_format','FFMPEG')
    set_enum(SC.render.image_settings,'color_mode','RGB')
    set_enum(SC.render.ffmpeg,'format','MPEG4')
    set_enum(SC.render.ffmpeg,'codec','H264')
    set_enum(SC.render.ffmpeg,'constant_rate_factor','MEDIUM')
    SC.render.fps=30;SC.frame_step=1
    for filename,start,end in [('QX450_Turntable_360.mp4',1,180),('QX450_Exploded_Assembly.mp4',200,400)]:
        SC.frame_start=start;SC.frame_end=end
        SC.render.filepath=os.path.join(OUT,filename)
        bpy.ops.render.render(animation=True,scene=SC.name)
        print('QX_MOVIE_DONE '+filename,flush=True)
