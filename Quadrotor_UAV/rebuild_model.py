"""Run: blender --background --factory-startup --python rebuild_model.py."""
import bpy, os, re
folder=os.path.dirname(os.path.abspath(__file__))
ns={'__name__':'__main__'}
for filename in ['01_build_structure.py','02_build_systems.py','03_stage_animation.py']:
    path=os.path.join(folder,filename)
    exec(compile(open(path,encoding='utf-8').read(),filename,'exec'),ns)
path=os.path.join(folder,'QX450_Research_UAV.blend')
bpy.ops.wm.open_mainfile(filepath=path,load_ui=False,use_scripts=False)
scene=next(s for s in bpy.data.scenes if s.name.startswith('QX-450 |'))
bpy.context.window.scene=scene
for ob in scene.objects:
    if ob.type=='CAMERA' or (ob.type=='EMPTY' and ob.parent and ob.parent.name=='Quadrotor_UAV'):
        ob.name=re.sub(r'\.\d+$','',ob.name)
ns={'__name__':'__main__'}
exec(compile(open(os.path.join(folder,'load_qx.py'),encoding='utf-8').read(),'load_qx.py','exec'),ns)
exec(compile(open(os.path.join(folder,'04_refine_and_save.py'),encoding='utf-8').read(),'04_refine_and_save.py','exec'),ns)
