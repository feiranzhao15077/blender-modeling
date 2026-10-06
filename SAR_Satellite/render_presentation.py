"""Render the hero, exploded assembly and two engineering detail shots."""
import bpy, os, json, bmesh

OUT=os.path.dirname(os.path.abspath(__file__))
s=bpy.context.scene
s.frame_set(1)
# The initial preview build used inward sphere winding. Correct only if needed.
for name in ['Earth | Blue Marble','Earth | Atmospheric rim']:
    ob=bpy.data.objects.get(name)
    if ob is None: continue
    sample=next(p for p in ob.data.polygons if p.center.length>.1)
    if sample.center.dot(sample.normal)<0:
        bm=bmesh.new();bm.from_mesh(ob.data)
        bmesh.ops.reverse_faces(bm,faces=list(bm.faces));bm.to_mesh(ob.data);bm.free()
try:
    p=bpy.context.preferences.addons['cycles'].preferences
    allowed=[i.identifier for i in p.bl_rna.properties['compute_device_type'].enum_items]
    if 'OPTIX' in allowed: p.compute_device_type='OPTIX'
    p.get_devices()
    for d in p.devices: d.use=d.type=='OPTIX'
except Exception as ex: print('GPU setup',ex,flush=True)
s.cycles.samples=72
s.cycles.adaptive_threshold=.032
s.render.resolution_percentage=100

def render(camera,name,w,h,frame=1,earth=False):
    s.frame_set(frame);s.camera=bpy.data.objects[camera]
    for col in ['91 | Earth horizon','92 | Star field']:
        bpy.data.collections[col].hide_render=not earth
    s.render.resolution_x=w;s.render.resolution_y=h
    s.render.filepath=os.path.join(OUT,'renders',name+'.png')
    bpy.ops.render.render(write_still=True)
    print('RENDER_COMPLETE',name,flush=True)

render('Camera_Hero','SAR_Hero',2048,1440,earth=True)
render('Camera_Radar_Detail','SAR_Radar_Detail',1600,1200)
render('Camera_Bus_Detail','SAR_Bus_Detail',1600,1400)
render('Camera_Exploded','SAR_Exploded',1800,1600,397)
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT,'SAR_Satellite_Exploded.blend'),compress=True)
s.frame_set(1);s.camera=bpy.data.objects['Camera_Hero']
for col in ['91 | Earth horizon','92 | Star field']: bpy.data.collections[col].hide_render=False
s.render.resolution_x=2048;s.render.resolution_y=1440
s.render.filepath=os.path.join(OUT,'renders','SAR_Hero.png')
bpy.ops.file.pack_all()
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT,'SAR_Satellite.blend'),compress=True)
print('PRESENTATION_COMPLETE',flush=True)
