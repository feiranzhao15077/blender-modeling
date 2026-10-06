"""Apply presentation refinements to the completed editable source."""
import bpy, bmesh, os, json
import numpy as np
from mathutils import Vector
OUT=os.path.dirname(os.path.abspath(__file__))
s=bpy.context.scene;s.frame_set(1)
for name in ['Earth | Blue Marble','Earth | Atmospheric rim']:
    ob=bpy.data.objects[name]
    bm=bmesh.new();bm.from_mesh(ob.data)
    bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
    bm.to_mesh(ob.data);bm.free()
# Darken the intentionally matte microwave composite to match the written brief.
im=bpy.data.images['SAR_Array_Aperture']
pixels=np.empty(len(im.pixels),np.float32);im.pixels.foreach_get(pixels)
pixels=pixels.reshape((-1,4));pixels[:,:3]*=.42
im.pixels.foreach_set(pixels.ravel());im.save();im.pack()
# Strengthen only the physical blanket undulation, retaining a constrained edge.
for ob in s.objects:
    if ob.type=='MESH' and any(x in ob.name for x in ['thermal blanket','thermal wrap']):
        for v in ob.data.vertices: v.co.z*=1.85
# Nadir fins terminate at z=0; the low gain antenna terminates at z=3.2 m.
for ob in s.objects:
    if ob.name.startswith('Payload underside cooling fin'):
        ob.data.transform(__import__('mathutils').Matrix.Diagonal((1,1,.184/.060,1)))
        ob.location.z=.092
bpy.context.view_layer.update()
root=bpy.data.objects['SAR_Satellite'];dg=bpy.context.evaluated_depsgraph_get()
extents=[];tris=0;items=[]
for ob in root.children_recursive:
    if ob.type not in ['MESH','CURVE','FONT']: continue
    ev=ob.evaluated_get(dg);me=ev.to_mesh()
    if len(me.vertices):
        vv=np.empty(len(me.vertices)*3,np.float32);me.vertices.foreach_get('co',vv)
        vv=vv.reshape((-1,3));mat=np.array(ev.matrix_world)
        vv=vv@mat[:3,:3].T+mat[:3,3]
        lo=vv.min(axis=0);hi=vv.max(axis=0)
        extents.extend([lo,hi]);items.append((ob.name,lo.tolist(),hi.tolist()))
    me.calc_loop_triangles();tris+=len(me.loop_triangles);ev.to_mesh_clear()
arr=np.array(extents);size=arr.max(axis=0)-arr.min(axis=0)
with open(os.path.join(OUT,'Model_Report.json'),encoding='utf-8') as f: report=json.load(f)
report['spacecraft_envelope_m']=[round(float(x),4) for x in size]
report['evaluated_triangles']=tris
with open(os.path.join(OUT,'Model_Report.json'),'w',encoding='utf-8') as f: json.dump(report,f,indent=2,ensure_ascii=False)
print('ACTUAL_MESH_BOUNDS',size.tolist(),flush=True)
print('EXTREME_OBJECTS',json.dumps([min(items,key=lambda a:a[1][i]) for i in range(3)]+[max(items,key=lambda a:a[2][i]) for i in range(3)]),flush=True)
s.camera=bpy.data.objects['Camera_Hero']
s.cycles.samples=96;s.render.resolution_percentage=100
s.render.filepath=os.path.join(OUT,'renders','SAR_Hero.png')
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT,'SAR_Satellite.blend'),compress=True)
s.cycles.samples=32;s.render.resolution_percentage=65
s.render.filepath=os.path.join(OUT,'renders','SAR_Preview_Refined.png')
bpy.ops.render.render(write_still=True)
print('REFINEMENT_COMPLETE',flush=True)
