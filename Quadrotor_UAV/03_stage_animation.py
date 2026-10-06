"""Studio, editable camera shots, and a 400-frame engineering showcase."""
world=bpy.data.worlds.new('QX | Dark research studio');world.use_nodes=True
bg=next(n for n in world.node_tree.nodes if n.type=='BACKGROUND')
socket(bg.inputs,'Color').default_value=(.046,.065,.09,1)
socket(bg.inputs,'Strength').default_value=.32
SC.world=world
try:SC.render.engine='CYCLES'
except TypeError:pass
if hasattr(SC,'cycles'):
    SC.cycles.samples=80;SC.cycles.use_denoising=True
    SC.cycles.adaptive_threshold=.018
    cp=bpy.context.preferences.addons.get('cycles')
    if cp:
        prefs=cp.preferences
        modes=[i[0] for i in prefs.get_device_types(bpy.context)]
        for mode in ['CUDA','HIP','ONEAPI','METAL','OPTIX']:
            if mode in modes:
                try:
                    prefs.compute_device_type=mode
                    devices=prefs.get_devices_for_type(mode)
                    gpus=[d for d in devices if d.type==mode]
                    if gpus:
                        for device in prefs.devices:device.use=device in gpus
                        enum_set(SC.cycles,'device','GPU')
                        break
                except Exception:pass
SC.render.resolution_x=1600;SC.render.resolution_y=1200
SC.render.resolution_percentage=100
SC.render.fps=30
enum_set(SC.render.image_settings,'file_format','PNG')
enum_set(SC.render.image_settings,'color_mode','RGBA')
SC.render.film_transparent=False
SC.view_settings.exposure=.10
SC.render.image_settings.color_depth='8' if '8' in [i.identifier for i in SC.render.image_settings.bl_rna.properties['color_depth'].enum_items] else SC.render.image_settings.color_depth

box('Studio | seamless graphite floor',(0,0,-.006),(200,200,.01),'Studio Floor','90 Studio',w=0)

def light(name,loc,energy,color,size,target=(0,0,.13),size_y=None):
    types=[i.identifier for i in bpy.types.Light.bl_rna.properties['type'].enum_items]
    data=bpy.data.lights.new(name,types[types.index('AREA')])
    data.energy=energy;data.color=color;data.size=size
    if size_y:
        enum_set(data,'shape','RECTANGLE');data.size_y=size_y
    o=link(bpy.data.objects.new(name,data),'90 Studio')
    o.location=loc;o.rotation_euler=(Vector(target)-o.location).to_track_quat('-Z','Y').to_euler()
    return o

light('Studio | broad warm key',(.30,-.48,.88),42,(1,.87,.73),.62,size_y=.44)
light('Studio | cool soft fill',(-.50,-.22,.43),27,(.64,.81,1),.48,size_y=.58)
light('Studio | rear rim strip',(.15,.50,.69),56,(.72,.87,1),.50,size_y=.16)
light('Studio | front lens reflection',(.03,-.48,.18),5.5,(.78,1,.98),.24,size_y=.13)
light('Studio | overhead technical softbox',(-.05,.04,1.35),35,(1,.96,.88),.65,target=(0,0,.45))
light('Studio | exploded upper rim',(.35,.46,1.25),42,(.60,.82,1),.55,target=(0,0,.62),size_y=.16)

CAMERAS={}
def camera(name,loc,target,scale,ortho=True):
    data=bpy.data.cameras.new(name);data.clip_start=.001;data.clip_end=100
    enum_set(data,'type','ORTHO' if ortho else 'PERSP')
    data.ortho_scale=scale;data.lens=62
    o=link(bpy.data.objects.new(name,data),'90 Studio')
    o.location=loc;o.rotation_euler=(Vector(target)-o.location).to_track_quat('-Z','Y').to_euler()
    CAMERAS[name]=o
    return o

hero=camera('Camera_Hero',(.72,-.97,.66),(0,0,.126),.76)
exploded=camera('Camera_Exploded',(.89,-1.15,1.00),(0,0,.445),1.50)
camera('Camera_Front',(0,-1.2,.14),(0,0,.14),.68)
camera('Camera_Side',(1.2,0,.14),(0,0,.14),.68)
camera('Camera_Top',(0,0,1.4),(0,0,0),.68)
camera('Camera_Motor_Closeup',(-.23,-.29,.30),(-D,-D,.206),.118)
camera('Camera_Gimbal_Closeup',(.10,-.23,.142),(0,-.052,.102),.157)
camera('Camera_Electronics_Closeup',(.20,-.30,.90),(0,.004,.531),.325)
SC.camera=hero

def key_location(o,delta):
    for frame,co in [(1,(0,0,0)),(180,(0,0,0)),(200,(0,0,0)),(280,delta),(320,delta),(400,(0,0,0))]:
        o.location=co;o.keyframe_insert(data_path='location',frame=frame,group='Exploded Assembly')
    if o.animation_data and o.animation_data.action:
        o.animation_data.action.name='QX | Explode | '+o.name

offsets={'Main_Body':(0,0,.49),'Carbon_Frame':(0,0,.245),
         'Propeller_System':(0,0,.655),'Flight_Controller':(0,0,.405),
         'Power_Distribution':(0,0,.290),'ESC_System':(0,0,.345),
         'Battery_Module':(0,0,.145),'Camera_Gimbal':(0,-.016,.045),
         'Front_Sensor_Module':(0,0,.49),'Communication_Module':(0,0,.545),
         'Landing_Gear':(0,0,0)}
for name,delta in offsets.items():key_location(G[name],delta)
for code,(mx,my) in motor_positions.items():
    key_location(G['Motor_'+code],(0,0,.43))

for frame,rot in [(1,0),(180,2*pi),(200,2*pi),(280,2*pi),(400,2*pi)]:
    ROOT.rotation_euler.z=rot;ROOT.keyframe_insert(data_path='rotation_euler',frame=frame,group='360 Turntable')
ROOT.animation_data.action.name='QX | 360 degree turntable'
action=ROOT.animation_data.action
curves=[]
if hasattr(action,'fcurves'):curves.extend(action.fcurves)
else:
    for layer in action.layers:
        for strip in layer.strips:
            if hasattr(strip,'channelbag'):
                bag=strip.channelbag(ROOT.animation_data.action_slot)
                if bag:curves.extend(bag.fcurves)
for fcu in curves:
    for key in fcu.keyframe_points:enum_set(key,'interpolation','LINEAR')

# Keep close-ups as named editable cameras. Render operator accepts scene and frame ranges.
SC.frame_start=1;SC.frame_end=400
for frame,name,cam in [(1,'360 TURNTABLE / ASSEMBLED',hero),(200,'EXPLODE / COMPONENTS',exploded),(280,'EXPLODED HOLD',exploded),(400,'ASSEMBLY COMPLETE',hero)]:
    marker=SC.timeline_markers.new(name,frame=frame);marker.camera=cam
SC.frame_set(1);SC.camera=hero
SC['animation_guide']='1-180: 360 turntable; 200-280: explode; 280-320: exploded hold; 320-400: reassemble. 30 fps.'
SC['assembly_groups']=list(G.keys())
SC['uav_build_stage']='3 / studio and animation complete'

# Embed concise project documentation in the .blend.
doc=bpy.data.texts.new('QX-450 | READ ME')
doc.write('QX-450 RESEARCH UAV\nOriginal editable model built from the supplied reference.\nMetres; front = -Y; Z up.\n450 mm motor diagonal. 254 mm propellers. 155 x 48 x 40 mm battery.\nFuselage: 108 x 184 mm; approx. 250 mm overall height.\nThe brief\'s 320 x 320 mm is interpreted as the motor-centre square span (318.2 mm).\n\nANIMATION (30 fps):\n1-180 : 360-degree turntable\n200-280 : exploded assembly\n280-320 : exploded hold\n320-400 : reassembly\n\nNamed cameras include hero, exploded, front, side, top, motor, gimbal, electronics.\nEditable objects and physically scaled materials, original twill texture packed.\nVisual engineering prototype; dimensions have not been qualified for manufacturing.\n')
for area in bpy.context.screen.areas:
    if area.type=='VIEW_3D':
        sp=area.spaces.active
        enum_set(sp.shading,'type','MATERIAL')
        sp.shading.use_scene_world=False;sp.shading.use_scene_lights=False
        enum_set(sp.region_3d,'view_perspective','PERSP')
        sp.region_3d.view_distance=.93;sp.region_3d.view_location=(0,0,.13)
        sp.region_3d.view_rotation=Vector((.72,-.97,.535)).to_track_quat('Z','Y')
        sp.region_3d.update();area.tag_redraw()
SC.render.filepath=os.path.join(OUT,'QX450_Hero.png')
# A scene library writes only this UAV's dependencies, excluding the open J20 project.
bpy.data.libraries.write(os.path.join(OUT,'QX450_Research_UAV.blend'),{SC,doc},fake_user=True,compress=True)
print(json.dumps({'file':os.path.join(OUT,'QX450_Research_UAV.blend'),'objects':len(SC.objects),'animation_frames':[1,400],'render_engine':SC.render.engine,'cycles_device':SC.cycles.device if hasattr(SC,'cycles') else None}))
