"""Laboratory lighting, composition, camera details and exhibition animation."""
import bpy, math, json, os
from mathutils import Vector, Matrix
from math import pi, sin, cos
import f22build as B
import f22systems as S

CAM={}

def camera(name,position,target,lens=50,ortho=None):
    data=bpy.data.cameras.new('F22 Camera | '+name)
    ob=B.link(bpy.data.objects.new('F22_Camera_'+name,data),'studio')
    ob.location=position;ob.rotation_euler=(Vector(target)-ob.location).to_track_quat('-Z','Y').to_euler()
    data.lens=lens;data.clip_start=.03;data.clip_end=240
    if ortho:
        B.enum(data,'type','ORTHO');data.ortho_scale=ortho
    CAM[name]=ob
    return ob

def area(name,position,target,power,color,size,size_y=None):
    ids=[i.identifier for i in bpy.data.lights.bl_rna.functions['new'].parameters['type'].enum_items]
    data=bpy.data.lights.new('F22 Light | '+name,next(x for x in ids if x=='AREA'))
    data.energy=power;data.color=color;data.size=size
    if size_y is not None:B.enum(data,'shape','RECTANGLE');data.size_y=size_y
    ob=B.link(bpy.data.objects.new('F22 | Studio '+name,data),'studio')
    ob.location=position;ob.rotation_euler=(Vector(target)-ob.location).to_track_quat('-Z','Y').to_euler()
    return ob

def lighting():
    world=bpy.data.worlds.new('F22 | Dark aerospace laboratory');world.use_nodes=True
    bg=next(n for n in world.node_tree.nodes if n.type=='BACKGROUND')
    bg.inputs[0].default_value=(.045,.060,.085,1);bg.inputs[1].default_value=.20
    B.SC.world=world
    try:B.SC.render.engine='CYCLES'
    except TypeError:pass
    B.SC.cycles.samples=96;B.SC.cycles.use_denoising=True
    B.SC.cycles.max_bounces=8
    B.SC.render.resolution_x=1920;B.SC.render.resolution_y=1280;B.SC.render.resolution_percentage=100
    B.enum(B.SC.render.image_settings,'file_format','PNG')
    B.enum(B.SC.render.image_settings,'color_mode','RGBA')
    B.SC.view_settings.exposure=0
    area('broad overhead key',(1,-5,13),(0,0,1.9),9500,(.85,.91,1.0),9,12)
    area('warm forward fill',(-8,-10,7),(0,-4,2),5200,(1.0,.84,.65),7,8)
    area('cool port strip',(-10,3,9),(0,1,2),7800,(.50,.74,1.0),6,12)
    area('trailing edge rim',(5,12,10),(0,3,2.3),9300,(.73,.83,1.0),7,10)
    area('starboard soft fill',(11,-3,6),(0,1,1.8),3800,(.82,.90,1.0),6,9)
    area('underbelly detail fill',(0,-8,.6),(0,0,2),680,(.58,.76,1.0),5,3)
    print('F22_LIGHTING: Cycles area-light laboratory setup')

def stage():
    B.box('F22 | Laboratory floor',(0,0,-.19),(70,70,.14),'lab floor',coll='studio',bevel=0)
    B.box('F22 | Low exhibition platform',(0,0,-.07),(23.8,25.2,.13),'lab platform',coll='studio',bevel=.17)
    # Thin painted perimeter and a few restrained calibration ticks.
    border=[(-11.52,-12.14,.003),(11.52,-12.14,.003),(11.52,12.14,.003),(-11.52,12.14,.003)]
    B.line('F22 | Perimeter laboratory guide',border,.017,'lab accent',closed=True,coll='studio')
    for side in [-1,1]:
        for j in range(17):
            y=-10+1.25*j;length=.33 if j%4==0 else .18
            B.line('F22 | Floor measurement tick '+str((side,j)),[(side*11.0,y,.003),(side*(11-length),y,.003)],.008,'lab lettering',coll='studio')
    for y in [-11.05,11.05]:
        for x in [-8,8]:
            B.line('F22 | Platform registration corner '+str((x,y)),[(x-.4,y,.003),(x+.4,y,.003)],.009,'lab lettering',coll='studio')
            B.line('F22 | Platform registration cross '+str((x,y)),[(x,y-.25,.003),(x,y+.25,.003)],.009,'lab lettering',coll='studio')
    S.text('F22 | Floor aircraft title','F-22  /  RAPTOR',(-7.1,-11.2,.009),.48,'lab lettering',coll='studio')
    S.text('F22 | Floor exhibition caption','AEROSPACE   RESEARCH   /   AIRFRAME   STUDY',(-7.1,-11.65,.009),.16,'lab lettering',coll='studio')
    print('F22_STAGE: graphite exhibition deck and restrained laboratory markings')

def cameras():
    B.SC.camera=camera('Hero',(15.0,-22.0,12.0),(0,-.25,1.80),50)
    camera('Rear',(-12.0,19.5,8.7),(0,3.0,2.4),54)
    camera('Cockpit',(4.7,-8.9,5.15),(0,-5.07,2.53),61)
    camera('Nozzles',(4.9,13.4,4.4),(0,8.15,2.07),61)
    camera('Landing_Gear',(5.0,-7.8,2.35),(0,-5.86,.80),65)
    camera('Weapon_Bay',(5.8,-8.1,.65),(0,-.30,3.98),42)
    camera('Takeoff',(16,-25,13),(0,-4.0,5.5),45)
    camera('Top',(0,0,36),(0,0,2),ortho=22)
    camera('Front',(0,-35,2.60),(0,0,2.60),ortho=16.2)
    camera('Side',(35,0,2.60),(0,0,2.60),ortho=21)
    camera('Bottom',(0,0,-35),(0,0,2),ortho=22)
    print('F22_CAMERAS: hero, rear, four close-ups, takeoff and orthographic views')

def key(ob,frame,rotation=None,location=None):
    if rotation is not None:
        ob.rotation_euler=rotation;ob.keyframe_insert(data_path='rotation_euler',frame=frame)
    if location is not None:
        ob.location=location;ob.keyframe_insert(data_path='location',frame=frame)

def fcurves(action):
    try:return list(action.fcurves)
    except AttributeError:
        return [fc for layer in action.layers for strip in layer.strips for bag in strip.channelbags for fc in bag.fcurves]

def linear(ob):
    if not ob.animation_data or not ob.animation_data.action:return
    for fc in fcurves(ob.animation_data.action):
        for kp in fc.keyframe_points:B.enum(kp,'interpolation','LINEAR')

def animation():
    root=B.ROOT
    # 1-241: complete 8s revolution; 271-391: elevated bay inspection;
    # 421-660: takeoff, wheel retraction and return to the display pose.
    poses=[(1,(0,0,0),(0,0,0)),(241,(0,0,0),(0,0,2*pi)),
           (271,(0,0,2.45),(0,0,2*pi)),(371,(0,0,2.45),(0,0,2*pi)),
           (421,(0,0,0),(0,0,2*pi)),(465,(0,-.8,.08),(0,0,2*pi)),
           (491,(0,-2.7,.75),(-.16,0,2*pi)),(541,(0,-6.8,4.0),(-.24,-.045,2*pi)),
           (591,(0,-9.8,6.3),(-.12,-.045,2*pi)),(615,(0,-9.8,6.3),(0,0,2*pi)),
           (660,(0,0,0),(0,0,2*pi))]
    for frame,loc,rot in poses:key(root,frame,rot,loc)
    root.animation_data.action.name='F22 | 360 rotation + bay inspection + takeoff'
    linear(root)
    for ob,side,kind in S.BAY_DOORS:
        angle=-side*(1.69 if kind=='main' else 1.43)
        for frame,val in [(1,0),(271,0),(306,angle),(351,angle),(386,0),(660,0)]:key(ob,frame,(0,val,0))
        ob.animation_data.action.name='F22 | '+kind+' weapon bay opening '+str(side)
        linear(ob)
    for ob,side,kind in S.GEAR_RIGS:
        angle=1.44 if kind=='main' else -1.36
        for frame,val in [(1,0),(491,0),(526,angle),(615,angle),(645,0),(660,0)]:key(ob,frame,(val,0,0))
        ob.animation_data.action.name='F22 | '+kind+' landing gear retraction '+str(side)
        linear(ob)
    for ob,side,open_angle in S.GEAR_DOORS:
        for frame,val in [(1,-side*open_angle),(518,-side*open_angle),(544,0),(615,0),(631,-side*open_angle),(660,-side*open_angle)]:key(ob,frame,(0,val,0))
        ob.animation_data.action.name='F22 | landing gear door '+str(side)
        linear(ob)
    for ob,upper in S.NOZZLE_RIGS:
        for frame,val in [(1,0),(465,0),(491,-.10),(541,-.10),(591,0),(660,0)]:key(ob,frame,(val,0,0))
        ob.animation_data.action.name='F22 | 2D nozzle vectoring '+str(upper)
        linear(ob)
    for frame,name in [(1,'01 | 360-degree rotation'),(241,'02 | Bay inspection lift'),(271,'Weapon bays opening'),(306,'Weapon bays fully open'),(351,'Weapon bays closing'),(421,'03 | Takeoff and gear retraction'),(526,'Landing gear stowed'),(591,'Flight display'),(660,'Return to laboratory')]:
        B.SC.timeline_markers.new(name,frame=frame)
    B.SC['Animation_sections']='1-241: 360deg; 271-391: bay opening; 421-660: takeoff/retraction'
    B.SC.frame_set(1)
    B.SC.camera=CAM['Hero'];B.viewport(CAM['Hero'])
    print('F22_ANIMATION: 660-frame exhibition timeline, 30fps, separate system pivots')

def save():
    B.SC.frame_set(1);B.SC.camera=CAM['Hero'];B.viewport(CAM['Hero'])
    B.SC.render.filepath=os.path.join(B.OUT,'F22_Hero.png')
    # Writing only the new scene prevents the previous RQ4 from being copied into it.
    path=os.path.join(B.OUT,'F22_Raptor.blend')
    bpy.data.libraries.write(path,{B.SC},compress=True)
    metadata={'units':'m','length':18.9,'wingspan':13.6,'height':5.1,'sceneObjects':len(B.SC.objects),
              'animation':{'fps':30,'start':1,'end':660,'turntable':[1,241],'weaponBay':[271,391],'takeoff':[421,660]},
              'components':list(B.GROUP),'internalSystems':'Illustrative exterior-reference-based visualization',
              'dimensionsSource':B.ROOT['Source_dimensions']}
    with open(os.path.join(B.OUT,'model_manifest.json'),'w',encoding='utf-8') as f:json.dump(metadata,f,ensure_ascii=False,indent=2)
    print('F22_SAVED: '+path)

def run():
    lighting();stage();cameras();animation();save()

if __name__=='__main__':run()
