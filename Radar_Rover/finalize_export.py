"""Update curve tessellation and exact export names without rebuilding the model."""
import bpy, os, json, importlib.util
OUT=os.path.dirname(os.path.abspath(__file__))
spec=importlib.util.spec_from_file_location('rover_builder',os.path.join(OUT,'build_rover.py'))
lib=importlib.util.module_from_spec(spec); spec.loader.exec_module(lib)
s=bpy.context.scene
root=bpy.data.objects['R04_Controls']
s.frame_set(1); root['Explode']=0.0; root.update_tag()
lib.SC=s
lib.MODEL=[ob for ob in s.objects if any(c.name not in ['90 | Studio','99 | Blueprint'] for c in ob.users_collection)]
for ob in lib.MODEL:
    if ob.type=='CURVE':
        ob.data.resolution_u=2 if 'coil spring' in ob.name else 12
bpy.context.view_layer.update()
count=lib.export_web()
report_path=os.path.join(OUT,'Model_Report.json')
with open(report_path,encoding='utf-8') as f: report=json.load(f)
report['assembly_objects']=len(lib.MODEL)
report['web_objects']=count
report['glb_bytes']=os.path.getsize(os.path.join(OUT,'R04_Radar_Rover.glb'))
report['web_glb_bytes']=os.path.getsize(os.path.join(OUT,'R04_Radar_Rover_Web.glb'))
with open(report_path,'w',encoding='utf-8') as f: json.dump(report,f,indent=2)
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT,'R04_Radar_Rover.blend'))
root['Explode']=1.0; root.update_tag(); bpy.context.view_layer.update()
s.camera=bpy.data.objects['Camera_Exploded']; s.camera.data.ortho_scale=1.12
s.render.resolution_x=1600; s.render.resolution_y=1800
s.render.filepath=os.path.join(OUT,'R04_Exploded.png')
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT,'R04_Radar_Rover_Exploded.blend'))
print('EXPORT_FINALIZED',flush=True)
