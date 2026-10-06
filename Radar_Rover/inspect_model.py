import bpy, json
from mathutils import Vector
s=bpy.context.scene
print('MATERIALS',json.dumps({m.name:{'base':list(next(n for n in m.node_tree.nodes if n.type=='BSDF_PRINCIPLED').inputs['Base Color'].default_value),
 'metal':next(n for n in m.node_tree.nodes if n.type=='BSDF_PRINCIPLED').inputs['Metallic'].default_value,
 'rough':next(n for n in m.node_tree.nodes if n.type=='BSDF_PRINCIPLED').inputs['Roughness'].default_value,
 'outputs':[(l.from_node.type,l.to_node.type,l.to_socket.name) for l in m.node_tree.links]}
 for m in bpy.data.materials if m.use_nodes and any(n.type=='BSDF_PRINCIPLED' for n in m.node_tree.nodes)},indent=1))
de=bpy.context.evaluated_depsgraph_get()
parts=[]
for ob in s.objects:
 if ob.type in ('MESH','CURVE','FONT') and 'Studio' not in ob.name:
  if any(c.name=='90 | Studio' for c in ob.users_collection): continue
  ev=ob.evaluated_get(de); me=ev.to_mesh()
  if me and len(me.vertices):
   pts=[ev.matrix_world@v.co for v in me.vertices]
   parts.append((ob.name,max(v.y for v in pts),max(v.z for v in pts)))
  ev.to_mesh_clear()
print('WIDEST',sorted(parts,key=lambda v:v[1],reverse=True)[:8])
print('HIGHEST',sorted(parts,key=lambda v:v[2],reverse=True)[:5])
print('LIGHTS',[(ob.name,ob.data.energy) for ob in s.objects if ob.type=='LIGHT'])
