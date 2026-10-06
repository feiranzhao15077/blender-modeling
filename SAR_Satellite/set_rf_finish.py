"""Finish the nonreflective RF composite using standard glTF PBR parameters."""
import bpy, os
OUT=os.path.dirname(os.path.abspath(__file__))
s=bpy.context.scene;s.frame_set(1)
m=bpy.data.materials['RF_Composite']
n=next(n for n in m.node_tree.nodes if n.type=='BSDF_PRINCIPLED')
n.inputs['Metallic'].default_value=0
n.inputs['Roughness'].default_value=.90
n.inputs['Specular IOR Level'].default_value=.05
n.inputs['IOR'].default_value=1.15
s.camera=bpy.data.objects['Camera_Hero']
for name in ['91 | Earth horizon','92 | Star field']: bpy.data.collections[name].hide_render=False
s.cycles.samples=72;s.cycles.adaptive_threshold=.032;s.render.resolution_percentage=100
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT,'SAR_Satellite.blend'),compress=True)
s.camera=bpy.data.objects['Camera_Radar_Detail']
s.render.resolution_x=900;s.render.resolution_y=675
s.cycles.samples=24
s.render.filepath=os.path.join(OUT,'renders','RF_Surface_Check.png')
bpy.ops.render.render(write_still=True)
print('RF_FINISH_COMPLETE',flush=True)
