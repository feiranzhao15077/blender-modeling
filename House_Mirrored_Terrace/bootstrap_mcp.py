import bpy
import traceback
from pathlib import Path

try:
    if not hasattr(bpy.types.Scene, "blendermcp_port"):
        bpy.ops.preferences.addon_enable(module="blender_mcp")
    bpy.context.scene.blendermcp_port = 9876
    if not getattr(bpy.context.scene, "blendermcp_server_running", False):
        bpy.ops.blendermcp.start_server()
except Exception:
    Path(r"E:\blender建模\House_Mirrored_Terrace\bootstrap_error.log").write_text(
        traceback.format_exc(), encoding="utf-8"
    )
