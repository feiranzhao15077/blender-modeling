import bpy
import sys
import importlib.util
import traceback

try:
    addon_path = r'C:\Users\15077\AppData\Roaming\Blender Foundation\Blender\5.2\scripts\addons\blender_mcp.py'
    spec = importlib.util.spec_from_file_location('blender_mcp', addon_path)
    bridge = importlib.util.module_from_spec(spec)
    sys.modules['blender_mcp'] = bridge
    spec.loader.exec_module(bridge)
    if not hasattr(bpy.types, 'BLENDERMCP_PT_Panel'):
        bridge.register()
    bpy.ops.blendermcp.start_server()
    for area in bpy.context.screen.areas:
        if area.type == 'CONSOLE':
            area.type='VIEW_3D'
except Exception:
    with open(r'E:\blender建模\J20\bootstrap_error.log','w',encoding='utf-8') as f:
        f.write(traceback.format_exc())
