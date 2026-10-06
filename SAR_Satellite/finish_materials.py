"""Use explicit named UVs for glTF and refresh the packed RF pigment map."""
import bpy, os, json
import numpy as np
OUT=os.path.dirname(os.path.abspath(__file__))
s=bpy.context.scene;s.frame_set(1)
for name,file in [('RF_Composite','SAR_Array_Aperture.png'),('Solar_Blue','PV_Cell_Metallization.png')]:
    mat=bpy.data.materials[name];tree=mat.node_tree
    t=next(n for n in tree.nodes if n.type=='TEX_IMAGE')
    old=t.image
    print('OLD_TEXTURE',name,old.source,list(old.pixels[:4]),flush=True)
    if name=='RF_Composite':
        # Force replacement of the cached packed image with the current pigment.
        im=bpy.data.images.load(os.path.join(OUT,'textures',file),check_existing=False)
        im.pack();t.image=im
        if old.users==0: bpy.data.images.remove(old)
        im.name='SAR_Array_Aperture'
        print('REFRESHED_TEXTURE',im.source,list(im.pixels[:4]),flush=True)
    uv=next((n for n in tree.nodes if n.type=='UVMAP'),None) or tree.nodes.new('ShaderNodeUVMap')
    uv.uv_map='UVMap';tree.links.new(uv.outputs['UV'],t.inputs['Vector'])
for ob in s.objects:
    if ob.type=='MESH' and ob.data.uv_layers:
        ob.data.uv_layers.active_index=0
        ob.data.uv_layers[0].active_render=True
s.camera=bpy.data.objects['Camera_Hero']
s.cycles.samples=72;s.cycles.adaptive_threshold=.032
s.render.resolution_percentage=100
for name in ['91 | Earth horizon','92 | Star field']: bpy.data.collections[name].hide_render=False
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT,'SAR_Satellite.blend'),compress=True)
s.cycles.samples=24;s.render.resolution_percentage=50
s.render.filepath=os.path.join(OUT,'renders','SAR_Material_Check.png')
bpy.ops.render.render(write_still=True)
print('MATERIALS_FINALIZED',flush=True)
