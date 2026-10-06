"""Render saved F22 Blender source; Cycles stills and Eevee preview animations."""
import bpy,os,sys
OUT=os.path.dirname(os.path.abspath(__file__))
SC=bpy.data.scenes['F-22 | Aerospace Laboratory']
bpy.context.window.scene=SC
def set_enum(ob,prop,value):
    ids=[i.identifier for i in ob.bl_rna.properties[prop].enum_items]
    if value not in ids:raise ValueError((prop,value,ids))
    setattr(ob,prop,value)
cp=bpy.context.preferences.addons.get('cycles')
if cp:
    prefs=cp.preferences
    modes=[x[0] for x in prefs.get_device_types(bpy.context)]
    for mode in ['CUDA','HIP','ONEAPI','METAL','OPTIX']:
        if mode not in modes:continue
        try:
            prefs.compute_device_type=mode
            gpu=[d for d in prefs.get_devices_for_type(mode) if d.type==mode]
            if gpu:
                for d in prefs.devices:d.use=d in gpu
                set_enum(SC.cycles,'device','GPU')
                print('F22_RENDER_GPU '+mode+' '+str([d.name for d in gpu]),flush=True);break
        except Exception:continue
mode=sys.argv[sys.argv.index('--')+1] if '--' in sys.argv else 'draft'
SC.render.resolution_percentage=100
SC.render.resolution_x=1920;SC.render.resolution_y=1280
SC.cycles.samples=72;SC.cycles.use_denoising=True
set_enum(SC.render.image_settings,'file_format','PNG')
studio=bpy.data.collections['F22 | 03 Laboratory Stage']
def ground_visible(visible):
    for ob in studio.objects:
        if ob.type in ['MESH','CURVE','FONT']:ob.hide_render=not visible
def shot(filename,frame,cam,size=(1920,1280),transparent=False):
    SC.frame_set(frame);SC.camera=bpy.data.objects['F22_Camera_'+cam]
    SC.render.resolution_x,SC.render.resolution_y=size
    SC.render.film_transparent=transparent
    SC.render.filepath=os.path.join(OUT,filename)
    bpy.ops.render.render(write_still=True,scene=SC.name)
    print('F22_RENDER_DONE '+filename,flush=True)
if mode=='draft':
    SC.cycles.samples=24
    shot('F22_Draft.png',1,'Hero',(1152,768))
    ground_visible(False)
    shot('F22_Top_Draft.png',1,'Top',(960,960),True)
elif mode=='aft_draft':
    SC.cycles.samples=32
    shot('F22_Aft_Rear_Draft.png',1,'Rear_Orthographic',(1600,760))
    shot('F22_Aft_Detail_Draft.png',1,'Aft_Detail',(1440,960))
elif mode=='nozzle_final':
    shot('F22_Aft_Rear.png',1,'Rear_Orthographic',(1920,880))
    for filename,frame,cam in [('F22_Aft_Detail.png',1,'Aft_Detail'),('F22_Nozzles_Detail.png',1,'Nozzles'),('F22_Aft_Gear.png',1,'Aft_Gear'),('F22_Hero.png',1,'Hero'),('F22_Rear.png',1,'Rear'),('F22_Takeoff.png',541,'Takeoff')]:
        shot(filename,frame,cam)
    ground_visible(False);SC.cycles.samples=48
    shot('F22_Aft_Underside.png',1,'Aft_Underside',transparent=True)
    for filename,cam,size in [('F22_Top.png','Top',(1600,1600)),('F22_Front.png','Front',(1600,720)),('F22_Side.png','Side',(1800,720)),('F22_Bottom.png','Bottom',(1600,1600))]:
        shot(filename,1,cam,size,True)
elif mode=='aft_final':
    shot('F22_Aft_Rear.png',1,'Rear_Orthographic',(1920,880))
    shot('F22_Aft_Detail.png',1,'Aft_Detail')
    shot('F22_Nozzles_Detail.png',1,'Nozzles')
    shot('F22_Aft_Gear.png',1,'Aft_Gear')
    ground_visible(False)
    shot('F22_Aft_Underside.png',1,'Aft_Underside',transparent=True)
    ground_visible(True)
    for filename,frame,cam in [('F22_Hero.png',1,'Hero'),('F22_Rear.png',1,'Rear'),('F22_Cockpit_Detail.png',1,'Cockpit'),('F22_Landing_Gear_Detail.png',1,'Landing_Gear'),('F22_Weapon_Bay_Open.png',328,'Weapon_Bay'),('F22_Takeoff.png',541,'Takeoff'),('F22_Head_Detail.png',1,'Head_Detail')]:
        shot(filename,frame,cam)
    ground_visible(False);SC.cycles.samples=48
    for filename,cam,size in [('F22_Top.png','Top',(1600,1600)),('F22_Front.png','Front',(1600,720)),('F22_Side.png','Side',(1800,720)),('F22_Bottom.png','Bottom',(1600,1600)),('F22_Head_Side.png','Head_Side',(1920,1280)),('F22_Head_Front.png','Head_Front',(1600,1280)),('F22_Head_Top.png','Head_Top',(1600,1600))]:
        shot(filename,1,cam,size,True)
elif mode=='head_draft':
    SC.cycles.samples=32
    shot('F22_Head_Draft.png',1,'Head_Detail',(1440,960))
    ground_visible(False)
    shot('F22_Head_Side_Draft.png',1,'Head_Side',(1440,960),True)
elif mode=='head_final':
    shot('F22_Head_Detail.png',1,'Head_Detail')
    shot('F22_Hero.png',1,'Hero')
    shot('F22_Cockpit_Detail.png',1,'Cockpit')
    shot('F22_Takeoff.png',541,'Takeoff')
    shot('F22_Weapon_Bay_Open.png',328,'Weapon_Bay')
    ground_visible(False);SC.cycles.samples=48
    for filename,cam,size in [('F22_Head_Side.png','Head_Side',(1920,1280)),('F22_Head_Front.png','Head_Front',(1600,1280)),('F22_Head_Top.png','Head_Top',(1600,1600)),('F22_Top.png','Top',(1600,1600)),('F22_Front.png','Front',(1600,720)),('F22_Side.png','Side',(1800,720)),('F22_Bottom.png','Bottom',(1600,1600))]:
        shot(filename,1,cam,size,True)
elif mode in ['final','hero']:
    shot('F22_Hero.png',1,'Hero')
    if mode=='final':
        shot('F22_Rear.png',1,'Rear')
        shot('F22_Cockpit_Detail.png',1,'Cockpit')
        shot('F22_Nozzles_Detail.png',1,'Nozzles')
        shot('F22_Landing_Gear_Detail.png',1,'Landing_Gear')
        shot('F22_Weapon_Bay_Open.png',328,'Weapon_Bay')
        shot('F22_Takeoff.png',541,'Takeoff')
        ground_visible(False);SC.cycles.samples=48
        for filename,cam,size in [('F22_Top.png','Top',(1600,1600)),('F22_Front.png','Front',(1600,720)),('F22_Side.png','Side',(1800,720)),('F22_Bottom.png','Bottom',(1600,1600))]:
            shot(filename,1,cam,size,True)
elif mode in ['animation','head_animation']:
    if mode=='head_animation':
        shot('F22_Landing_Gear_Detail.png',1,'Landing_Gear')
    for engine in ['BLENDER_EEVEE','BLENDER_EEVEE_NEXT']:
        try:SC.render.engine=engine;break
        except TypeError:continue
    if hasattr(SC,'eevee'):
        if hasattr(SC.eevee,'taa_render_samples'):SC.eevee.taa_render_samples=16
        if hasattr(SC.eevee,'use_raytracing'):SC.eevee.use_raytracing=False
    SC.render.resolution_x=960;SC.render.resolution_y=640;SC.render.fps=15;SC.frame_step=2
    set_enum(SC.render.image_settings,'media_type','VIDEO')
    set_enum(SC.render.image_settings,'file_format','FFMPEG')
    set_enum(SC.render.image_settings,'color_mode','RGB')
    set_enum(SC.render.ffmpeg,'format','MPEG4');set_enum(SC.render.ffmpeg,'codec','H264')
    set_enum(SC.render.ffmpeg,'constant_rate_factor','MEDIUM')
    for filename,start,end,cam in [('F22_Turntable_360.mp4',1,239,'Hero'),('F22_Weapon_Bay_Animation.mp4',271,391,'Weapon_Bay'),('F22_Takeoff_Display.mp4',421,615,'Takeoff')]:
        SC.frame_start=start;SC.frame_end=end;SC.camera=bpy.data.objects['F22_Camera_'+cam]
        SC.render.filepath=os.path.join(OUT,filename)
        bpy.ops.render.render(animation=True,scene=SC.name)
        print('F22_MOVIE_DONE '+filename,flush=True)
elif mode=='gear_update':
    shot('F22_Landing_Gear_Detail.png',1,'Landing_Gear')
    shot('F22_Takeoff.png',541,'Takeoff')
