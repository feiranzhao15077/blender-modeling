"""Render the final portfolio views from the editable R04 assembly."""
import bpy, os, json

OUT=os.path.dirname(os.path.abspath(__file__))
s=bpy.context.scene
root=bpy.data.objects['R04_Controls']
s.frame_set(1)
root['Explode']=0.0
root.update_tag()
bpy.context.view_layer.update()
try:
    p=bpy.context.preferences.addons['cycles'].preferences
    available=[i.identifier for i in p.bl_rna.properties['compute_device_type'].enum_items]
    if 'OPTIX' in available: p.compute_device_type='OPTIX'
    p.get_devices()
    for d in p.devices: d.use=d.type=='OPTIX'
except Exception as exc:
    print('Device discovery:',exc,flush=True)
s.cycles.samples=112
s.cycles.adaptive_threshold=.015
s.render.resolution_percentage=100
s.render.resolution_x=1800
s.render.resolution_y=1440
s.camera=bpy.data.objects['Camera_Hero']
s.render.filepath=os.path.join(OUT,'R04_Hero.png')
bpy.ops.file.pack_all()
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT,'R04_Radar_Rover.blend'))
bpy.ops.render.render(write_still=True)
print('RENDER hero complete',flush=True)

# Back view makes the heat sink, gimbal bearings, and elevation actuator legible.
s.camera=bpy.data.objects['Camera_Radar_Detail']
s.camera.location=(.44,-.58,.47)
from mathutils import Vector
target=Vector((-.030,0,.335))
s.camera.rotation_euler=(target-s.camera.location).to_track_quat('-Z','Y').to_euler()
s.camera.data.lens=82
s.render.resolution_x=1600; s.render.resolution_y=1280
s.render.filepath=os.path.join(OUT,'R04_Radar_Detail.png')
bpy.ops.render.render(write_still=True)
print('RENDER radar mechanics complete',flush=True)

root['Explode']=1.0
root.update_tag()
bpy.context.view_layer.update()
s.camera=bpy.data.objects['Camera_Exploded']
s.camera.data.ortho_scale=1.12
s.render.resolution_x=1600; s.render.resolution_y=1800
s.render.filepath=os.path.join(OUT,'R04_Exploded.png')
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT,'R04_Radar_Rover_Exploded.blend'))
bpy.ops.render.render(write_still=True)
print('RENDER exploded complete',flush=True)

root['Explode']=0.0
root.update_tag()
bpy.context.view_layer.update()
s.camera=bpy.data.objects['Camera_Hero']
s.render.resolution_x=1800; s.render.resolution_y=1440
s.render.filepath=os.path.join(OUT,'R04_Hero.png')
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT,'R04_Radar_Rover.blend'))
print('PRESENTATION_COMPLETE',flush=True)
