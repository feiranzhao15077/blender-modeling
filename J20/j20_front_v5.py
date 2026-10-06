"""Static front-reference revision. Run on a background copy of V4."""
import bpy,math,json,os,bmesh
from mathutils import Vector,Matrix
OUT=r'E:\blender建模\J20'
S=bpy.context.scene
ROOT=bpy.data.objects['J20 | AIRCRAFT ROOT']
P='J20 | '

def enum(o,k,v):
    valid=[i.identifier for i in o.bl_rna.properties[k].enum_items]
    if v not in valid:raise ValueError((k,v,valid))
    setattr(o,k,v)

def deform(ob,fn):
    mat=ROOT.matrix_world.inverted()@ob.matrix_world
    inv=mat.inverted()
    if ob.type=='MESH':
        for v in ob.data.vertices:v.co=inv@Vector(fn(mat@v.co))
        ob.data.update()
    elif ob.type=='CURVE':
        for spl in ob.data.splines:
            for p in spl.points:
                co=inv@Vector(fn(mat@Vector(p.co[:3])))
                p.co=(*co,1)
            for p in spl.bezier_points:
                for k in ['co','handle_left','handle_right']:
                    setattr(p,k,inv@Vector(fn(mat@getattr(p,k))))

def smoothstep(a,b,x):
    t=max(0,min(1,(x-a)/(b-a)))
    return t*t*(3-2*t)

def save():
    bpy.context.view_layer.update()
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT,'J20_正视构型修正版_V5.blend'),compress=True)

def build():
    # Neutralize V4 before making a static reference scene. Freeze all aircraft geometry
    # in root coordinates; remove visual swept-axis drivers and their animated controls.
    S.frame_set(1);bpy.context.view_layer.update()
    objects=list(ROOT.children_recursive)
    snapshots={o:o.matrix_world.copy() for o in objects}
    world=ROOT.matrix_world.copy();ROOT.animation_data_clear();ROOT.parent=None;ROOT.matrix_world=world
    bpy.context.view_layer.update()
    for ob in objects:
        if ob.type not in ['MESH','CURVE']:continue
        ob.animation_data_clear();ob.parent=ROOT
        ob.matrix_parent_inverse=Matrix.Identity(4)
        ob.matrix_basis=ROOT.matrix_world.inverted()@snapshots[ob]
    controls=bpy.data.collections.get(P+'Animation controls')
    if controls:
        for ob in list(controls.objects):bpy.data.objects.remove(ob,do_unlink=True)
        bpy.data.collections.remove(controls)
    bpy.context.view_layer.update()
    # Canards: set a fixed mirrored display pose, with no automatic playback reset.
    # Smaller pitch and longer span make the raised panel read as an outward blade,
    # rather than a nearly vertical rectangular panel hiding the rear stabilizers.
    for side,sgn in [('PORT',-1),('STARBOARD',1)]:
        pivot=Vector((-4.1,sgn*1.18,2.425))
        axis=Vector((math.sin(math.radians(50)),sgn*math.cos(math.radians(50)),0))
        rot=Matrix.Rotation(math.radians(sgn*48),4,axis)
        def pose(p):
            q=p.copy()
            q.y=sgn*(1.18+(abs(q.y)-1.18)*1.16)
            q.x=pivot.x+(q.x-pivot.x)*.88
            result=pivot+rot.to_3x3()@(q-pivot)
            result.z=pivot.z+(result.z-pivot.z)*.72
            return result
        names=[side+' all moving canard',side+' canard narrow edge joint']
        for label in names:
            ob=bpy.data.objects.get(P+label)
            if ob:deform(ob,pose)
        ob=bpy.data.objects[P+side+' all moving canard']
        ob['pose_note']='V5 fixed mirrored outward raised reference pose; V4 animation removed'
        # Outward tails remain visible behind the lowered canards.
        def tail(p):
            q=p.copy();height=max(0,p.z-2.405)
            q.y=sgn*(abs(p.y)+.20+height*(math.tan(math.radians(29))-math.tan(math.radians(26.5))))
            return q
        for ob in list(S.objects):
            if ob.name.startswith(P+side) and any(t in ob.name for t in ['outward canted vertical tail','tail aft control seam','tail cap joint']):deform(ob,tail)
    # Larger angled inlet cross section. The side-dependent map is continuous along
    # the curved cowl and cutter, so the mouth is cut into the existing hull.
    intake_objects=list(bpy.data.collections[P+'Intakes'].objects)
    intake_objects += [o for o in bpy.data.collections[P+'Construction'].objects if 'angled DSI mouth' in o.name]
    for ob in intake_objects:
        side=-1 if 'PORT' in ob.name and 'STARBOARD' not in ob.name else 1
        is_bump='diverterless inlet bump' in ob.name
        deeper=any(k in ob.name for k in ['inlet lining','compressor shadow','DSI mouth'])
        def inlet(p):
            q=p.copy();w=1-smoothstep(-2.0,.6,p.x)
            expansion=.40*w*(.32 if is_bump else 1)
            q.y=side*(1+(abs(p.y)-1)*(1+expansion)-.22*w*(1-smoothstep(1.4,2.5,p.z)))
            q.z=p.z+(p.z-2.18)*.38*w
            if deeper:q.x+=.8*smoothstep(-3.3,-.6,p.x)
            return q
        deform(ob,inlet)
    # Low canopy with the entire perimeter and internal top components tracking it.
    for ob in list(bpy.data.collections[P+'Cockpit'].objects):
        if any(t in ob.name.lower() for t in ['canopy','windshield','headrest','hud']):
            deform(ob,lambda p:Vector((p.x,p.y,2.66+(p.z-2.66)*.80 if p.z>2.66 else p.z)))
    # Rework the radome and forebody underside into a wedge, with a defined chine.
    table=[(-11.15,.0025,2.153,2.147),(-10.98,.059,2.191,2.105),(-10.64,.169,2.277,2.034),(-10.15,.320,2.384,1.940),(-9.56,.478,2.503,1.842),(-8.92,.630,2.600,1.735),(-8.32,.790,2.654,1.665),(-7.70,.875,2.676,1.626),(-6.8,1,2.68,1.59),(-5.95,1.105,2.675,1.56),(-5.07,1.29,2.65,1.54)]
    def profile(x):
        for a,b in zip(table[:-1],table[1:]):
            if x<=b[0]:
                t=max(0,min(1,(x-a[0])/(b[0]-a[0])))
                return [a[k]*(1-t)+b[k]*t for k in [1,2,3]]
        return table[-1][1:]
    def nose(p):
        if p.x>=-5.95:return p
        width,top,bottom=profile(p.x);r=min(1,abs(p.y)/max(width,.0001));mid=(top+bottom)/2
        k=min(1,(top-bottom)/.9)
        q=p.copy();weight=1-smoothstep(-7.1,-5.95,p.x)
        if p.z<mid:
            desired=bottom+(mid-.045*k-bottom)*r
        elif r<.72:desired=top-.10*k*r/.72
        else:desired=(top-.10*k)*(1-(r-.72)/.28)+(mid+.075*k)*((r-.72)/.28)
        q.z=p.z*(1-weight)+desired*weight
        q.y*=1+.035*weight
        return q
    hull=bpy.data.objects[P+'Chined blended fuselage'];deform(hull,nose)
    # Preserve designed hard nose cross-section through subdivision crease lines.
    bm=bmesh.new();bm.from_mesh(hull.data)
    layer=bm.edges.layers.float.get('crease_edge') or bm.edges.layers.float.new('crease_edge')
    for e in bm.edges:
        a,b=e.verts[0].co,e.verts[1].co
        if a.x<-6.5 and b.x<-6.5 and abs(a.x-b.x)>.0001:
            ra=abs(a.y)/max(profile(a.x)[0],.001);rb=abs(b.y)/max(profile(b.x)[0],.001)
            if (ra>.995 and rb>.995) or (ra<.01 and rb<.01 and a.z<2.3 and b.z<2.3):e[layer]=.95
    bm.to_mesh(hull.data);bm.free();hull.data.update()
    for ob in bpy.data.collections[P+'Surface details'].objects:
        if ob.type=='CURVE' and any(t in ob.name for t in ['Radome','nose','Nose','forebody']):deform(ob,nose)
    # Keep subdued military surface materials; form is the main change.
    mat=next(m for m in bpy.data.materials if 'Smoked gold blue canopy' in m.name)
    bs=next(n for n in mat.node_tree.nodes if n.type=='BSDF_PRINCIPLED')
    bs.inputs['Base Color'].default_value=(.085,.135,.14,1)
    bs.inputs['Roughness'].default_value=.15
    bs.inputs['Transmission Weight'].default_value=.78
    S.name='J20 | V5 static frontal photo configuration'
    for marker in list(S.timeline_markers):S.timeline_markers.remove(marker)
    S.frame_start=1;S.frame_end=1;S.frame_set(1)
    cam=bpy.data.objects[P+'Camera 09 FRONT REFERENCE POSE']
    cam.location=(-34,0,3.05);cam.data.lens=78
    cam.rotation_euler=(Vector((-3.8,0,2.35))-cam.location).to_track_quat('-Z','Y').to_euler()
    S.camera=cam;S.render.resolution_x=1600;S.render.resolution_y=1050;S.render.resolution_percentage=100
    for ob in S.objects:
        if ob.type not in ['EMPTY'] and not ob.get('purpose'):ob.hide_set(False)
    for ob in bpy.data.collections[P+'Construction'].objects:ob.hide_set(True);ob.hide_render=True
    ref=r'C:\Users\15077\AppData\Local\Temp\codex-clipboard-3ae115cb-8de5-4c78-8e53-64c411fcef34.png'
    im=bpy.data.images.load(ref,check_existing=True);im.pack()
    text=bpy.data.texts.new('J20_V5_修改说明.txt')
    text.write('V5 正面静态参考构型\n保留旧V4文件。第1帧为静态停放姿态，起落架放下。\n旧V4是可编辑视觉转轴演示，不是工程操纵系统；此前过大的竖起角使鸭翼遮挡垂尾。V5去掉驱动和演示动画，固定左右镜像的上扬外展构型，扩大跨度并减小俯仰。\n扩大多边形DSI开口与深部弯曲内衬，保持曲面鼓包、尖锐楔形鼻部和低座舱。尺寸源自现有模型，照片用于视觉拟合而非实测。\n')
    save()
    print('V5_BUILD_COMPLETE',flush=True)

if __name__=='__main__':build()
