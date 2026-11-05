import bpy, sys, importlib.util, traceback, os
try:
    module=sys.modules.get('blender_mcp')
    if module is None:
        path=r'C:\Users\15077\AppData\Roaming\Blender Foundation\Blender\5.2\scripts\addons\blender_mcp.py'
        spec=importlib.util.spec_from_file_location('blender_mcp',path)
        module=importlib.util.module_from_spec(spec);sys.modules['blender_mcp']=module
        spec.loader.exec_module(module)
    if not hasattr(bpy.types,'BLENDERMCP_PT_Panel'):module.register()
    server=getattr(bpy.types,'blendermcp_server',None)
    if server is None or not server.running:bpy.ops.blendermcp.start_server()
except Exception:
    open(r'E:\blender建模\Quadrotor_UAV\Print_150mm\bootstrap_error.log','w',encoding='utf-8').write(traceback.format_exc())
