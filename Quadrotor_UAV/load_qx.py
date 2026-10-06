"""Recover model helpers across stateless Blender MCP execute calls."""
import bpy, bmesh, math, os, json, ast, re
from math import sin, cos, pi, radians, sqrt
from mathutils import Vector
OUT=r'E:\blender建模\Quadrotor_UAV'
SC=bpy.data.scenes['QX-450 | Research Quadrotor']
bpy.context.window.scene=SC
ROOT=bpy.data.objects['Quadrotor_UAV']
C={c.name.removeprefix('QX | '):c for c in SC.collection.children}
M={m.name.removeprefix('QX | '):m for m in bpy.data.materials if m.name.startswith('QX | ')}
G={re.sub(r'\.\d+$','',o.name):o for o in SC.objects if o.type=='EMPTY' and o.parent==ROOT}
MODEL=[o for key,c in C.items() if key!='90 Studio' for o in c.objects]
PROPS=[o for o in SC.objects if o.type=='EMPTY' and o.name.startswith('Propeller_') and o.parent==G['Propeller_System']]
D=.450/(2*sqrt(2))
motor_positions={'FL':(-D,-D),'FR':(D,-D),'RL':(-D,D),'RR':(D,D)}
parsed=ast.parse(open(os.path.join(OUT,'01_build_structure.py'),encoding='utf-8').read())
defs=ast.Module(body=[n for n in parsed.body if isinstance(n,ast.FunctionDef)],type_ignores=[])
exec(compile(defs,'qx_helpers','exec'),globals())
