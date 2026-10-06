import bpy, os
WORK=os.path.dirname(os.path.abspath(__file__))
PACK=r'E:\blender建模\Radar_Car_Web_3D_Pack'
s=bpy.context.scene
world=s.world; nodes=world.node_tree.nodes
bg=next(n for n in nodes if n.type=='BACKGROUND')
out=next(n for n in nodes if n.type=='OUTPUT_WORLD')
lp=nodes.new('ShaderNodeLightPath')
camera_bg=nodes.new('ShaderNodeBackground')
camera_bg.inputs['Color'].default_value=(.78,.80,.82,1)
camera_bg.inputs['Strength'].default_value=1.5
mix=nodes.new('ShaderNodeMixShader')
world.node_tree.links.new(lp.outputs['Is Camera Ray'],mix.inputs[0])
world.node_tree.links.new(bg.outputs[0],mix.inputs[1])
world.node_tree.links.new(camera_bg.outputs[0],mix.inputs[2])
world.node_tree.links.new(mix.outputs[0],out.inputs['Surface'])
s.camera=bpy.data.objects['WebCamera | radar-car-detail-side.png']
s.render.film_transparent=False
bpy.data.objects['Web | seamless light background.001'].hide_render=False
prefs=bpy.context.preferences.addons['cycles'].preferences
valid=[v.identifier for v in prefs.bl_rna.properties['compute_device_type'].enum_items]
if 'OPTIX' in valid: prefs.compute_device_type='OPTIX'
prefs.get_devices()
for d in prefs.devices:d.use=d.type=='OPTIX'
s.render.filepath=os.path.join(PACK,'radar-car-detail-side.png')
bpy.ops.render.render(write_still=True)
s.camera=bpy.data.objects['WebCamera | radar-car-cover.png']
s.render.film_transparent=True
bpy.data.objects['Web | seamless light background.001'].hide_render=True
s.render.filepath=os.path.join(PACK,'radar-car-cover.png')
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(WORK,'Radar_Car_Web_Preparation.blend'))
print('SIDE_BACKGROUND_COMPLETE',flush=True)
