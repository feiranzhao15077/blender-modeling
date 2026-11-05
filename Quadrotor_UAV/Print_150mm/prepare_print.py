"""Build, export and render the miniature from the original .blend in background."""
import os,bpy
folder=os.path.dirname(os.path.abspath(__file__))
namespace={'__name__':'__main__'}
filename='build_print_model.py'
exec(compile(open(os.path.join(folder,filename),encoding='utf-8').read(),filename,'exec'),namespace)
bpy.context.view_layer.update()
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(folder,'QX150_Parts_Checkpoint.blend'),compress=True,check_existing=False)
filename='export_and_stage.py'
exec(compile(open(os.path.join(folder,filename),encoding='utf-8').read(),filename,'exec'),namespace)
for scene_name,filename in [
 ('QX150 | Assembled display','QX150_Assembled.png'),
 ('QX150 | Exploded assembly','QX150_Assembly_Guide.png'),
 ('QX150 | Print layout in mm','QX150_Print_Layout.png'),
 ('QX150 | Fit coupons first','QX150_Fit_Test.png')]:
    scene=bpy.data.scenes[scene_name];bpy.context.window.scene=scene
    scene.render.filepath=os.path.join(folder,filename)
    bpy.ops.render.render(write_still=True,scene=scene.name)
    print('P150_RENDER_DONE '+filename,flush=True)
assembled=bpy.data.scenes['QX150 | Assembled display'];bpy.context.window.scene=assembled
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(folder,'QX150_Print_Model.blend'),compress=True,check_existing=False)
print('P150_DELIVERY_READY',flush=True)
