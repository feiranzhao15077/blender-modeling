"""Hold assembled transforms outside the exploded NLA clip."""
import bpy, os, json
import numpy as np
OUT=os.path.dirname(os.path.abspath(__file__))
s=bpy.context.scene;root=bpy.data.objects['SAR_Satellite']
root['surface_finish_applied']=True
for ob in root.children_recursive:
    if ob.animation_data:
        for track in ob.animation_data.nla_tracks:
            if track.name=='Exploded_Assembly':
                for strip in track.strips:
                    valid=[i.identifier for i in strip.bl_rna.properties['extrapolation'].enum_items]
                    if 'HOLD' in valid: strip.extrapolation='HOLD'
s.frame_set(1);bpy.context.view_layer.update()
dg=bpy.context.evaluated_depsgraph_get();extents=[]
for ob in root.children_recursive:
    if ob.type not in ['MESH','FONT','CURVE']: continue
    ev=ob.evaluated_get(dg);me=ev.to_mesh()
    if len(me.vertices):
        v=np.empty(len(me.vertices)*3,np.float32);me.vertices.foreach_get('co',v)
        v=v.reshape((-1,3));m=np.array(ev.matrix_world)
        v=v@m[:3,:3].T+m[:3,3];extents.extend([v.min(axis=0),v.max(axis=0)])
    ev.to_mesh_clear()
v=np.array(extents);size=v.max(axis=0)-v.min(axis=0)
with open(os.path.join(OUT,'Model_Report.json'),encoding='utf-8') as f: report=json.load(f)
report['spacecraft_envelope_m']=[round(float(x),4) for x in size]
with open(os.path.join(OUT,'Model_Report.json'),'w',encoding='utf-8') as f: json.dump(report,f,indent=2,ensure_ascii=False)
print('ASSEMBLED_BOUNDS_METRES',size.tolist(),flush=True)
assert abs(size[0]-12.5)<.01, 'Wing sensor span incorrect'
assert abs(size[2]-3.2)<.01, 'Spacecraft height incorrect'
s.camera=bpy.data.objects['Camera_Hero']
s.render.resolution_percentage=100;s.cycles.samples=96
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT,'SAR_Satellite.blend'),compress=True)
s.render.resolution_percentage=65;s.cycles.samples=32
s.render.filepath=os.path.join(OUT,'renders','SAR_Preview_Final.png')
bpy.ops.render.render(write_still=True)
print('ASSEMBLY_FINALIZED',flush=True)
