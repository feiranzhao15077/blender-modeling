"""V6 refinement of the user-approved flat-canard V3. Native editable source."""
import bpy,bmesh,math,json,os,numpy as np
from mathutils import Vector,Matrix
P='J20 | ';OUT=r'E:\blender建模\J20'
S=bpy.context.scene;ROOT=bpy.data.objects[P+'AIRCRAFT ROOT']

def enum(o,k,v):
    items=[i.identifier for i in o.bl_rna.properties[k].enum_items]
    if v not in items:raise ValueError((k,v,items))
    setattr(o,k,v)

def ease(a,b,x):
    t=max(0,min(1,(x-a)/(b-a)));return t*t*(3-2*t)

def deform(ob,fn):
    matrix=ROOT.matrix_world.inverted()@ob.matrix_world;inverse=matrix.inverted()
    if ob.type=='MESH':
        for v in ob.data.vertices:v.co=inverse@Vector(fn(matrix@v.co))
        ob.data.update()
    elif ob.type=='CURVE':
        for spl in ob.data.splines:
            for p in spl.points:p.co=(*(inverse@Vector(fn(matrix@Vector(p.co[:3])))),1)
            for p in spl.bezier_points:
                for k in ['co','handle_left','handle_right']:setattr(p,k,inverse@Vector(fn(matrix@getattr(p,k))))

def bsdf(label):
    m=next(m for m in bpy.data.materials if label in m.name)
    return m,next(n for n in m.node_tree.nodes if n.type=='BSDF_PRINCIPLED')

def surface(label,color,metal,rough):
    m,p=bsdf(label);p.inputs['Base Color'].default_value=(*color,1)
    p.inputs['Metallic'].default_value=metal;p.inputs['Roughness'].default_value=rough
    m.diffuse_color=(*color,1)

def measured_bounds():
    bpy.context.view_layer.update();graph=bpy.context.evaluated_depsgraph_get()
    minima=[];maxima=[];triangles=0
    for ob in ROOT.children_recursive:
        if ob.type not in ['MESH','CURVE'] or ob.hide_render:continue
        ev=ob.evaluated_get(graph);mesh=ev.to_mesh()
        if mesh is None or not mesh.vertices:continue
        points=np.empty(len(mesh.vertices)*3,dtype=np.float32);mesh.vertices.foreach_get('co',points)
        mat=np.array(ev.matrix_world,dtype=np.float64)
        world=points.reshape((-1,3))@mat[:3,:3].T+mat[:3,3]
        minima.append(world.min(axis=0));maxima.append(world.max(axis=0))
        mesh.calc_loop_triangles();triangles+=len(mesh.loop_triangles);ev.to_mesh_clear()
    return np.min(minima,axis=0),np.max(maxima,axis=0),triangles

def metal_grain(label,dark,light):
    mat,p=bsdf(label);nt=mat.node_tree
    coord=nt.nodes.new('ShaderNodeTexCoord');coord.object=ROOT
    noise=nt.nodes.new('ShaderNodeTexNoise');enum(noise,'noise_dimensions','3D');enum(noise,'noise_type','FBM');noise.inputs['Scale'].default_value=22
    noise.inputs['Detail'].default_value=2
    ramp=nt.nodes.new('ShaderNodeValToRGB')
    ramp.color_ramp.elements[0].color=(*dark,1);ramp.color_ramp.elements[1].color=(*light,1)
    bump=nt.nodes.new('ShaderNodeBump');bump.inputs['Strength'].default_value=.08
    bump.inputs['Distance'].default_value=.002
    nt.links.new(coord.outputs['Object'],noise.inputs['Vector'])
    nt.links.new(noise.outputs['Fac'],ramp.inputs['Fac'])
    nt.links.new(ramp.outputs['Color'],p.inputs['Base Color'])
    nt.links.new(noise.outputs['Fac'],bump.inputs['Height'])
    nt.links.new(bump.outputs['Normal'],p.inputs['Normal'])

def build():
    if 'V3' not in S.name:raise RuntimeError('Use preserved V3 as the source, not the rejected V5')
    S.frame_set(1)
    # Tighten the nose cross section while preserving a genuine sharp tapered tip.
    profiles=[(-11.15,.0025,2.153,2.147),(-10.98,.059,2.191,2.105),(-10.64,.169,2.277,2.034),(-10.15,.320,2.384,1.940),(-9.56,.478,2.503,1.842),(-8.92,.630,2.600,1.735),(-8.32,.790,2.654,1.665),(-7.7,.875,2.676,1.626),(-6.8,1,2.68,1.59),(-5.95,1.105,2.675,1.56)]
    def profile(x):
        for a,b in zip(profiles[:-1],profiles[1:]):
            if x<=b[0]:
                t=max(0,min(1,(x-a[0])/(b[0]-a[0])))
                return [a[k]*(1-t)+b[k]*t for k in [1,2,3]]
        return profiles[-1][1:]
    def nose(p):
        if p.x>=-5.95:return p
        w,t,b=profile(p.x);mid=(t+b)/2;r=min(1,abs(p.y)/max(w,.00001));k=min(1,(t-b)/.9)
        blend=.66*(1-ease(-7.25,-5.95,p.x))
        if p.z<mid:desired=b+(mid-.055*k-b)*r
        elif r<=.72:desired=t-.105*k*(r/.72)
        else:
            q=(r-.72)/.28;desired=(t-.105*k)*(1-q)+(mid+.10*k)*q
        return Vector((p.x,p.y,p.z*(1-blend)+desired*blend))
    hull=bpy.data.objects[P+'Chined blended fuselage'];deform(hull,nose)
    bm=bmesh.new();bm.from_mesh(hull.data)
    crease=bm.edges.layers.float.get('crease_edge') or bm.edges.layers.float.new('crease_edge')
    for edge in bm.edges:
        a,b=edge.verts[0].co,edge.verts[1].co
        if max(a.x,b.x)<-6.9 and abs(a.x-b.x)>.00001:
            ra=abs(a.y)/max(profile(a.x)[0],.001);rb=abs(b.y)/max(profile(b.x)[0],.001)
            if min(ra,rb)>.998:edge[crease]=.95
    bm.to_mesh(hull.data);bm.free()
    for ob in bpy.data.collections[P+'Surface details'].objects:
        if any(k in ob.name for k in ['Radome','nose','Nose','forebody']):deform(ob,nose)
    # Keep canards exactly in their original level orientation. No animation or new rig.
    for side in ['PORT','STARBOARD']:
        can=bpy.data.objects[P+side+' all moving canard']
        can['pose']='V3 level parked pose, retained in V6'
    # Modest enlargement of the true polygonal mouth, retaining the swept curved shell.
    parts=list(bpy.data.collections[P+'Intakes'].objects)
    parts += [o for o in bpy.data.collections[P+'Construction'].objects if 'angled DSI mouth' in o.name]
    for ob in parts:
        sign=-1 if 'PORT' in ob.name and 'STARBOARD' not in ob.name else 1
        bump='diverterless inlet bump' in ob.name
        deep=any(t in ob.name for t in ['inlet lining','compressor shadow','DSI mouth'])
        def inlet(p):
            strength=1-ease(-2.25,.55,p.x)
            width=.16*strength*(.4 if bump else 1)
            q=Vector((p.x,sign*(1.53+(abs(p.y)-1.53)*(1+width)),2.04+(p.z-2.04)*(1+.10*strength)))
            if deep:q.x+=.40*ease(-3.3,-.6,p.x)
            return q
        deform(ob,inlet)
    for ob in bpy.data.collections[P+'Cockpit'].objects:
        if any(k in ob.name.lower() for k in ['canopy','windshield','headrest','hud']):
            deform(ob,lambda p:Vector((p.x,p.y*.97,2.66+(p.z-2.66)*.90 if p.z>2.66 else p.z)))
    # Muted coherent camouflage rather than high-contrast polygon tiles.
    mat,p=bsdf('Cool gray polygon camouflage');p.inputs['Metallic'].default_value=.10;p.inputs['Roughness'].default_value=.53
    ramp=next(n for n in mat.node_tree.nodes if n.type=='VALTORGB')
    palette=[(.125,.15,.17,1),(.157,.184,.204,1),(.183,.208,.227,1),(.210,.235,.253,1)]
    for element,color in zip(sorted(ramp.color_ramp.elements,key=lambda x:x.position),palette):element.color=color
    bump=next(n for n in mat.node_tree.nodes if n.type=='BUMP');bump.inputs['Strength'].default_value=.035;bump.inputs['Distance'].default_value=.008
    surface('Radar nose dielectric gray',(.145,.165,.183),.02,.54)
    surface('Radome side facet variation',(.125,.145,.164),.02,.56)
    surface('Edge coating',(.177,.200,.219),.12,.51)
    surface('Recessed panel shadow',(.065,.081,.096),.06,.70)
    surface('Duct and exhaust interior',(.013,.019,.025),.08,.78)
    surface('Titanium nozzle petals',(.19,.185,.174),.93,.34)
    surface('Heat discolored nozzle petals',(.115,.126,.14),.90,.42)
    surface('Oxidized titanium collar',(.126,.115,.099),.90,.43)
    metal_grain('Titanium nozzle petals',(.14,.139,.135),(.225,.214,.193))
    metal_grain('Heat discolored nozzle petals',(.083,.094,.112),(.145,.156,.164))
    glass,p=bsdf('Smoked gold blue canopy');p.inputs['Base Color'].default_value=(.105,.16,.17,1)
    p.inputs['Transmission Weight'].default_value=.83;p.inputs['Roughness'].default_value=.12
    p.inputs['Metallic'].default_value=.025;p.inputs['IOR'].default_value=1.46
    # Calculate actual evaluated geometry (curves included), not stale bounding boxes.
    low,high,tri=measured_bounds();dims=high-low
    target=np.array([21.2,13.0,4.7])
    ROOT.scale=tuple(np.array(ROOT.scale)*target/dims)
    low,high,tri=measured_bounds();ROOT.location.z-=float(low[2])
    low,high,tri=measured_bounds()
    ROOT['reference_dimensions_m']=list(target);ROOT['revision']='V6 latest reference, flat canards'
    ROOT['dimension_status']='Illustration dimensions used as modeling targets, not engineering calibration'
    ROOT['pose']='Parked, gear down, level canards; no animations'
    S.name='J20 | V6 reference refinement, flat canards';S.frame_start=1;S.frame_end=1
    S.camera=bpy.data.objects[P+'Camera 01 FRONT THREE QUARTER']
    for cam in [o for o in bpy.data.collections[P+'Studio'].objects if o.type=='CAMERA']:
        if 'TOP' in cam.name:cam.data.ortho_scale=24.5
        elif 'SIDE' in cam.name:cam.data.ortho_scale=24.5
        elif 'ORTHOGRAPHIC' in cam.name:cam.data.ortho_scale=16.1
    for label,eye,target,lens in [('10 NOZZLE DETAIL',(16,-4.1,4.8),(9,0,2.25),65),('11 CANOPY DETAIL',(-12,-9,6.5),(-5.7,0,2.8),65)]:
        data=bpy.data.cameras.new(P+'Camera '+label);enum(data,'type','PERSP');data.lens=lens
        camera=bpy.data.objects.new(data.name,data);bpy.data.collections[P+'Studio'].objects.link(camera)
        camera.location=eye;camera.rotation_euler=(Vector(target)-camera.location).to_track_quat('-Z','Y').to_euler()
    S.render.resolution_x=1600;S.render.resolution_y=1000;S.render.resolution_percentage=100
    S.cycles.samples=64;S.cycles.use_denoising=True
    S.view_settings.exposure=.35
    for ob in S.objects:
        if ob.type!='EMPTY' and not ob.get('purpose'):ob.hide_set(False)
    for ob in bpy.data.collections[P+'Construction'].objects:ob.hide_render=True;ob.hide_set(True)
    image=bpy.data.images.load(r'C:\Users\15077\AppData\Local\Temp\codex-clipboard-e79f1f6c-1d75-4ed8-bfd5-022ee2f79eba.png',check_existing=True)
    image.pack();image.name='J20 | V6 supplied modeling reference'
    ref=bpy.data.objects.new(P+'V6 packed modeling reference',None)
    bpy.data.collections[P+'References'].objects.link(ref);enum(ref,'empty_display_type','IMAGE')
    ref.data=image;ref.hide_render=True;ref.hide_set(True)
    text=bpy.data.texts.new('J20_V6_说明.txt')
    text.write('V6 基于已确认的V3平放鸭翼版优化。\n按新图采用21.2×13.0×4.7米视觉目标；并非测绘校准。\n保留平放鸭翼、起落架放下、关闭的低矮座舱。优化鼻部折面、DSI开口和深部内衬；统一低对比迷彩和深色座舱玻璃、改进喷口钛合金材质。\n主要曲面保留未应用细分修改器，舱口布尔及原始参考图仍可编辑。\n')
    path=os.path.join(OUT,'J20_参考优化版_V6.blend')
    bpy.ops.wm.save_as_mainfile(filepath=path,compress=True)
    report={'file':path,'source':'J20_精修版_V3.blend','scene':S.name,'objects':len(S.objects),'dimensions_m':list(high-low),'triangles_evaluated':tri,'pose':'level canards, extended gear','blender':bpy.app.version_string}
    with open(os.path.join(OUT,'J20_V6_优化记录.json'),'w',encoding='utf-8') as f:json.dump(report,f,ensure_ascii=False,indent=2)
    print('V6_BUILD_COMPLETE',json.dumps(report,ensure_ascii=False),flush=True)

if __name__=='__main__':build()
