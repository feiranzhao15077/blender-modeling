"""Read the saved deliverable independently of a shared live Blender session."""
import bpy, os, json
OUT=os.path.dirname(os.path.abspath(__file__))
root=bpy.data.objects.get('SAR_Satellite')
if root is None:
    # The frozen exploded scene is also a complete, independent source copy.
    bpy.ops.wm.open_mainfile(filepath=os.path.join(OUT,'SAR_Satellite_Exploded.blend'))
    root=bpy.data.objects.get('SAR_Satellite')
    assert root is not None, 'Missing satellite source'
    s=bpy.context.scene;s.frame_set(1);s.camera=bpy.data.objects['Camera_Hero']
    for c in ['91 | Earth horizon','92 | Star field']: bpy.data.collections[c].hide_render=False
    s.render.resolution_x=2048;s.render.resolution_y=1440
    s.render.filepath=os.path.join(OUT,'renders','SAR_Hero.png')
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT,'SAR_Satellite.blend'),compress=True)
print('SAVED_DELIVERABLE',json.dumps({'scene':bpy.context.scene.name,'satellite_objects':1+len(root.children_recursive)},ensure_ascii=False),flush=True)
assert len(root.children_recursive)>1500, 'Incomplete satellite source'
