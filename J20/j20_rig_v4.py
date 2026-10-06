"""Object-based articulated controls and a reference-pose demonstration.

Run through Blender MCP on the current V3 scene. This is an exterior animation
rig, with editable visual hinge axes; it is not a flight dynamics simulation.
"""
import bpy,math,os,json
from mathutils import Vector,Matrix

OUT=r'E:\blender建模\J20'
PATH=os.path.join(OUT,'J20_可动姿态版_V4.blend')
PREFIX='J20 | '
SCN=bpy.context.scene
ROOT=SCN.objects[PREFIX+'AIRCRAFT ROOT']
CTRL=None
RIG=None

def enum_set(item,prop,value):
    valid=[i.identifier for i in item.bl_rna.properties[prop].enum_items]
    if value not in valid: raise ValueError((prop,value,valid))
    setattr(item,prop,value)

def empty(name,parent=None,location=(0,0,0),rotation=None,size=.3):
    ob=bpy.data.objects.new(PREFIX+name,None); RIG.objects.link(ob)
    ob.parent=parent; ob.location=location
    enum_set(ob,'empty_display_type','ARROWS'); ob.empty_display_size=size
    if rotation is not None:
        enum_set(ob,'rotation_mode','QUATERNION'); ob.rotation_quaternion=rotation
    return ob

def reparent_keep_world(ob,parent):
    world=ob.matrix_world.copy()
    ob.parent=parent; ob.matrix_parent_inverse=Matrix.Identity(4)
    ob.matrix_basis=parent.matrix_world.inverted()@world

def prop(key,value,low,high,description):
    CTRL[key]=float(value)
    CTRL.id_properties_ui(key).update(min=low,max=high,soft_min=low,soft_max=high,
                                     default=float(value),description=description)

def driver(joint,index,keys,expression):
    fc=joint.driver_add('rotation_euler',index)
    d=fc.driver; enum_set(d,'type','SCRIPTED')
    for name,key in keys:
        var=d.variables.new(); var.name=name; enum_set(var,'type','SINGLE_PROP')
        var.targets[0].id=CTRL; var.targets[0].data_path='['+json.dumps(key,ensure_ascii=False)+']'
    d.expression=expression
    return fc

def hinge(ob,label,pivot,axis,rot_index=1):
    axis=Vector(axis).normalized()
    canonical=Vector((0,1,0) if rot_index==1 else (0,0,1))
    base=empty(label+' / 转轴',ROOT,pivot,canonical.rotation_difference(axis),.18)
    joint=empty(label+' / 转动',base,size=.14)
    enum_set(joint,'rotation_mode','XYZ')
    bpy.context.view_layer.update(); reparent_keep_world(ob,joint)
    joint['role']='Articulated visual joint; motion is driven from the action master'
    return joint

def canard_material():
    mat=bpy.data.materials.new('J20 • Canard underside dark inset')
    mat.use_nodes=True; mat.diffuse_color=(.038,.053,.057,1)
    bs=next(n for n in mat.node_tree.nodes if n.type=='BSDF_PRINCIPLED')
    bs.inputs[0].default_value=(.038,.053,.057,1); bs.inputs[1].default_value=.12
    bs.inputs[2].default_value=.55
    for side in ['PORT','STARBOARD']:
        ob=SCN.objects[PREFIX+side+' all moving canard']; ob.data.materials.append(mat)
        index=len(ob.data.materials)-1; origin=ob.location.copy()
        for face in ob.data.polygons:
            center=sum((ob.data.vertices[i].co for i in face.vertices),Vector())/len(face.vertices)+origin
            y=abs(center.y); u=(y-1.11)/(3.84-1.11)
            le=-5.65+2.10*u; te=-2.64-.27*u
            c=(center.x-le)/(te-le)
            if face.normal.z<-.35 and 1.48<y<3.72 and .08<c<.94:
                face.material_index=index

def setup_controls():
    global RIG,CTRL
    if SCN.objects.get(PREFIX+'动作总控 ACTION MASTER'):
        raise RuntimeError('Rig already exists; do not stack another rig on top')
    RIG=bpy.data.collections.new(PREFIX+'Animation controls'); SCN.collection.children.link(RIG)
    CTRL=empty('动作总控 ACTION MASTER',size=.65)
    CTRL['description']='选择此对象，在自定义属性中调节角度；移动旋转此对象可带动整架飞机。'
    reparent_keep_world(ROOT,CTRL)
    props=[
        ('鸭翼同步角_deg',0,-85,85,'双鸭翼同步偏转，单位度。参考姿态使用78度。'),
        ('鸭翼差动角_deg',0,-30,30,'左右鸭翼反向差动，单位度。'),
        ('襟副翼角_deg',0,-30,30,'左右内侧襟副翼同步角度，单位度。'),
        ('副翼差动角_deg',0,-25,25,'外侧副翼左右差动，单位度。'),
        ('垂尾偏转角_deg',0,-18,18,'双垂尾外观转动演示，单位度。'),
        ('座舱盖开启角_deg',0,0,45,'座舱盖沿后部转轴抬起，单位度。')]
    for key,value,low,high,description in props: prop(key,value,low,high,description)
    canard_material()
    # Swept visual hinge frames give the reference's outward raised silhouette.
    sweep=math.radians(50)
    prop('鸭翼轴向后掠_deg',50,0,60,'姿态转轴的视觉后掠角，可调整参考姿态轮廓。')
    CTRL['axis_note']='鸭翼轴向是根据照片外观设置的可编辑姿态转轴，不是工程测量值。'
    for side,s in [('PORT',-1),('STARBOARD',1)]:
        can=SCN.objects[PREFIX+side+' all moving canard']
        joint=hinge(can,side+' 鸭翼',can.location.copy(),(math.sin(sweep),s*math.cos(sweep),0))
        base=joint.parent; euler=base.rotation_quaternion.to_euler('XYZ')
        enum_set(base,'rotation_mode','XYZ'); base.rotation_euler=euler
        driver(base,2,[('sweep','鸭翼轴向后掠_deg')],
               '('+('-sweep' if s>0 else 'sweep-180')+') * 0.017453292519943295')
        driver(joint,1,[('sync','鸭翼同步角_deg'),('diff','鸭翼差动角_deg')],
               str(s)+' * min(max(sync '+('+' if s>0 else '-')+' diff,-85),85) * 0.017453292519943295')
        for label,key,sign in [('Inboard flaperon','襟副翼角_deg',1),('Outboard aileron','副翼差动角_deg',s)]:
            ob=SCN.objects[PREFIX+side+' '+label]
            # The root and tip hinge points define the swept wing-control axis.
            y0,y1=(1.866,3.704) if label=='Inboard flaperon' else (3.856,6.164)
            span=s*(y1-y0)
            dx=-.71 if label=='Inboard flaperon' else -1.00
            axis=(dx,span,-.02)
            joint=hinge(ob,side+' '+label,ob.location.copy(),axis)
            driver(joint,1,[('angle',key)],str(s*sign)+' * angle * 0.017453292519943295')
        fin=SCN.objects[PREFIX+side+' outward canted vertical tail']
        pivot=Vector((6.74,s*1.70,2.405)); world=fin.matrix_world.copy()
        fin.data.transform(Matrix.Translation(-pivot)); fin.location=pivot
        bpy.context.view_layer.update()
        # Move existing fin seam curves along with the stabilizer.
        for curve in list(SCN.objects):
            if curve.type=='CURVE' and curve.name.startswith(PREFIX+side) and any(k in curve.name for k in ['tail aft control seam','tail cap joint']):
                reparent_keep_world(curve,fin)
        cant=math.radians(26.5)
        joint=hinge(fin,side+' 垂尾',pivot,(0,s*math.sin(cant),math.cos(cant)),2)
        driver(joint,2,[('angle','垂尾偏转角_deg')],str(s)+' * angle * 0.017453292519943295')
    # Glass, seals and perimeter frames stay together when opening the canopy.
    canopy=empty('座舱盖组件',ROOT,(-4.82,0,2.67),size=.14)
    enum_set(canopy,'rotation_mode','XYZ'); bpy.context.view_layer.update()
    for ob in list(bpy.data.collections[PREFIX+'Cockpit'].objects):
        if any(t in ob.name for t in ['Compound curved canopy glass','canopy gasket','canopy frame','Windshield bow','Aft canopy bow']):
            reparent_keep_world(ob,canopy)
    driver(canopy,1,[('angle','座舱盖开启角_deg')],'angle * 0.017453292519943295')
    SCN.name='J20 | V4 articulated reference pose'
    CTRL['scope']='外观关节动画：鸭翼、襟副翼、副翼、双垂尾、座舱盖和整机变换。'

def animation_and_save():
    keys=['鸭翼同步角_deg','鸭翼差动角_deg','襟副翼角_deg','副翼差动角_deg','垂尾偏转角_deg','座舱盖开启角_deg']
    states=[
        (1,[0,0,0,0,0,0]),(18,[10,0,0,0,0,0]),
        (55,[78,0,0,0,0,0]),(85,[78,0,0,0,0,0]),
        (115,[0,0,0,0,0,0]),(138,[0,14,16,10,7,18]),
        (165,[0,0,0,0,0,0])]
    for frame,values in states:
        for key,value in zip(keys,values):
            CTRL[key]=float(value); CTRL.keyframe_insert(data_path='['+json.dumps(key,ensure_ascii=False)+']',frame=frame,group='J20 动作控制')
    SCN.frame_start=1; SCN.frame_end=165; SCN.render.fps=30
    for name,frame in [('中立姿态',1),('参考照片 / 鸭翼竖起',65),('回到中立',115),('舵面与座舱动作示范',138),('循环结束',165)]:
        SCN.timeline_markers.new(name,frame=frame)
    # Reference-pose camera uses perspective, matching a front photograph better.
    name=PREFIX+'Camera 09 FRONT REFERENCE POSE'
    data=bpy.data.cameras.new(name); cam=bpy.data.objects.new(name,data)
    bpy.data.collections[PREFIX+'Studio'].objects.link(cam)
    enum_set(data,'type','PERSP'); data.lens=80
    cam.location=(-32,0,2.42); target=Vector((-3.5,0,2.42))
    cam.rotation_euler=(target-cam.location).to_track_quat('-Z','Y').to_euler()
    SCN.camera=cam; SCN.frame_set(65)
    SCN.render.resolution_x=1500; SCN.render.resolution_y=950
    SCN.render.filepath=os.path.join(OUT,'J20_V4_正面参考姿态.png')
    ref=r'C:\Users\15077\AppData\Local\Temp\codex-clipboard-fdd415d3-6095-4df5-ad9a-7ce5ae0465ad.png'
    img=bpy.data.images.load(ref,check_existing=True); img.pack()
    ob=bpy.data.objects.new(PREFIX+'Packed raised-canard photo reference',None)
    bpy.data.collections[PREFIX+'References'].objects.link(ob)
    enum_set(ob,'empty_display_type','IMAGE'); ob.data=img; ob.hide_render=True; ob.hide_set(True)
    for o in bpy.context.view_layer.objects: o.select_set(False)
    CTRL.select_set(True); bpy.context.view_layer.objects.active=CTRL
    for area in bpy.context.screen.areas:
        if area.type=='VIEW_3D':
            sp=area.spaces.active; enum_set(sp.region_3d,'view_perspective','CAMERA')
            sp.region_3d.view_camera_zoom=0; sp.overlay.show_overlays=False
    bpy.context.view_layer.update()
    readme=bpy.data.texts.new('J20_V4_动作说明.txt')
    readme.write('可动姿态版 V4\n\n空格播放1—165帧动作。第65帧为参考照片姿态。动作总控对象的自定义属性提供双鸭翼同步与差动、襟副翼、副翼、双垂尾和座舱盖角度。移动和旋转动作总控可带动整机。\n\n转轴可以在 Animation controls 集合中编辑。鸭翼轴向按照片的外观近似设置，控制角度是视觉参数，没有飞行动力学或真实操纵行程校准。\n\n保留主要曲面的细分修改器、舱口布尔和原始参考图。\n')
    bpy.ops.wm.save_as_mainfile(filepath=PATH,compress=True)
    print(json.dumps({'file':PATH,'controls':keys,'reference_frame':65,'range':[1,165],'fps':30,'objects':len(SCN.objects)},ensure_ascii=False))

def build_v4():
    setup_controls(); animation_and_save()
