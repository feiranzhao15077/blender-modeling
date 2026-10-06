"""Final glazing clearance and flush external seams. Idempotent live-scene finish."""
import bpy,os
from mathutils import Vector
from mathutils.bvhtree import BVHTree
import f22build as B
import f22systems as S

def finish():
    B.SC.frame_set(1);bpy.context.view_layer.update();parent=B.GROUP['Cockpit_Canopy']
    colors={'RAM gray':(.13,.15,.17),'RAM light':(.18,.20,.215),'RAM dark':(.08,.099,.118),'radome':(.12,.138,.153),'edge seal':(.22,.235,.245),'stencil gray':(.042,.057,.072)}
    for name,col in colors.items():
        m=B.MAT[name];bs=next(n for n in m.node_tree.nodes if n.type=='BSDF_PRINCIPLED');bs.inputs[0].default_value=(*col,1);m.diffuse_color=(*col,1)
    powers={'broad overhead key':3800,'warm forward fill':2080,'cool port strip':3120,'trailing edge rim':3720,'starboard soft fill':1520,'underbelly detail fill':272}
    for ob in B.COL['studio'].objects:
        if ob.type=='LIGHT':ob.data.energy=powers[ob.name.removeprefix('F22 | Studio ')]
    B.SC.view_settings.exposure=-.4
    B.enum(B.SC.cycles,'device','GPU')
    for ob in list(B.SC.objects):
        if ob.name.startswith(('F22 | Ejection seat guide rail ','F22 | Ejection seat backrest','F22 | Ejection seat headrest','F22 | Head-up display combiner','F22 | Canopy-to-fuselage sill ')):
            bpy.data.objects.remove(ob,do_unlink=True)
    seat=B.box('F22 | Ejection seat backrest',(0,-4.49,2.65),(.51,.15,.48),'seat fabric',parent,'systems',.035);seat.rotation_euler.x=-.13
    B.box('F22 | Ejection seat headrest',(0,-4.49,2.86),(.29,.18,.14),'cockpit charcoal',parent,'systems',.028)
    for side in [-1,1]:B.cylinder('F22 | Ejection seat guide rail '+str(side),(side*.29,-4.37,2.36),(side*.29,-4.37,2.87),.024,'aluminum',parent,'systems')
    B.prism('F22 | Head-up display combiner',[(-.155,-5.84,2.78),(.155,-5.84,2.78),(.145,-5.92,2.945),(-.145,-5.92,2.945)],.007,'canopy gold',parent,normal=(0,1,.3),coll='systems',bevel=0)
    # Collar fills the corners of the cockpit cut-out while following the glass footprint.
    for side in [-1,1]:
        verts=[];count=65
        for i in range(count):
            t=i/(count-1);y=-6.65+3.1*t
            w=max(.015,B.catmull(B.CANOPY,y,1));base=B.catmull(B.CANOPY,y,2)
            outer=.635+.11*__import__('math').sin(__import__('math').pi*t)
            verts.extend([(side*w,y,base+.007),(side*outer,y,B.body_top(side*outer,y)+.020)])
        faces=[(i*2,i*2+1,i*2+3,i*2+2) for i in range(count-1)]
        B.mesh('F22 | Canopy-to-fuselage sill '+str(side),verts,faces,'RAM gray',parent,smooth=True)
    mat=B.MAT['canopy gold'];bs=next(n for n in mat.node_tree.nodes if n.type=='BSDF_PRINCIPLED')
    bs.inputs[0].default_value=(.22,.14,.044,1);bs.inputs[1].default_value=.035;bs.inputs[2].default_value=.105
    bs.inputs[14].default_value=.35;bs.inputs[19].default_value=.95;bs.inputs[20].default_value=.30
    mat.diffuse_color=(.22,.14,.044,1)
    bpy.context.view_layer.update();deps=bpy.context.evaluated_depsgraph_get()
    body=BVHTree.FromObject(bpy.data.objects['F22 | Blended twin-engine fuselage'],deps)
    radome=BVHTree.FromObject(bpy.data.objects['F22 | Faceted radar-transparent nose'],deps)
    for ob in B.SC.objects:
        if ob.type!='CURVE' or not ob.data.materials or ob.data.materials[0]!=B.MAT['panel seam']:continue
        if ob.name.startswith(('F22 | Wing aligned inspection panel ','F22 | Wing spar seam ','F22 | Flaperon hinge line ')):
            side=-1 if 'Left_Wing' in ob.name or '(-1,' in ob.name else 1
            trees=B.WING_BVH.get(side)
            if not trees:
                gn='Left_Wing' if side==-1 else 'Right_Wing'
                trees=[BVHTree.FromObject(bpy.data.objects['F22 | '+gn+' '+s],deps) for s in ['main composite surface','flaperon','aileron']]
                B.WING_BVH[side]=trees
        elif ob.name.startswith(('F22 | Forward access panel ','F22 | Dorsal access joint ')):
            trees=[body,radome]
        else:
            ob.data.bevel_depth=min(ob.data.bevel_depth,.003)
            continue
        ob.data.bevel_depth=.0018
        for sp in ob.data.splines:
            for p in sp.points:
                co=Vector(p.co[:3]);hits=[t.ray_cast(Vector((co.x,co.y,7)),Vector((0,0,-1)))[0] for t in trees]
                hits=[p for p in hits if p is not None]
                if hits:p.co=(co.x,co.y,max(p.z for p in hits)+.0008,1)
    B.SC.camera=bpy.data.objects['F22_Camera_Hero'];B.viewport(B.SC.camera)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(B.OUT,'F22_Raptor.blend'),check_existing=False,compress=True)
    print('F22_FINISH: cockpit clearances repaired, integrated sill, transmissive gold glass, flush panel joints')

if __name__=='__main__':finish()
