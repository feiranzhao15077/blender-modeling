"""R-04 compact radar research rover; deterministic, metre-scale Blender build.

Run with Blender --background --factory-startup --python build_rover.py.
X is longitudinal (front = -X), Y is lateral, Z is up. Original blueprint
is interpreted as four wheels to match the written specification.
"""
import bpy
import bmesh
import math
import os
import json
import random
from math import sin, cos, pi, radians
from mathutils import Vector, Matrix

OUT = os.path.dirname(os.path.abspath(__file__))
os.makedirs(OUT, exist_ok=True)
random.seed(24)
SC = bpy.context.scene
SC.name = 'R-04 | Radar autonomy laboratory'
C, M, GROUPS = {}, {}, {}
ROOT = None
MODEL = []

def enum_set(obj, prop, value):
    valid = [i.identifier for i in obj.bl_rna.properties[prop].enum_items]
    if value in valid:
        setattr(obj, prop, value)
        return True
    return False

def collection(name):
    col = bpy.data.collections.new(name)
    SC.collection.children.link(col)
    C[name] = col
    return col

def link(obj, group, parent=None):
    C[group].objects.link(obj)
    if group not in ('90 | Studio', '99 | Blueprint'):
        MODEL.append(obj)
        obj.parent = parent if parent is not None else ROOT
    return obj

def empty(name, group, loc=(0, 0, 0), parent=None):
    ob = link(bpy.data.objects.new(name, None), group, parent)
    ob.location = loc
    enum_set(ob, 'empty_display_type', 'PLAIN_AXES')
    ob.empty_display_size = .035
    return ob

def mesh(name, verts, faces, mat, group, parent=None, smooth=False):
    data = bpy.data.meshes.new(name + ' | mesh')
    data.from_pydata(verts, [], faces)
    data.update()
    bm = bmesh.new()
    bm.from_mesh(data)
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    bm.to_mesh(data)
    bm.free()
    ob = link(bpy.data.objects.new(name, data), group, parent)
    if mat:
        data.materials.append(M[mat])
    for p in data.polygons:
        p.use_smooth = smooth
    return ob

def bevel(ob, width=.001, segments=3, normals=True):
    md = ob.modifiers.new('Manufactured edge radius', 'BEVEL')
    md.width, md.segments = width, segments
    enum_set(md, 'limit_method', 'ANGLE')
    if normals:
        n = ob.modifiers.new('Weighted corner normals', 'WEIGHTED_NORMAL')
        n.keep_sharp = True
    return ob

def box(name, pos, size, mat, group, parent=None, radius=.001, rotation=None):
    x,y,z = (s/2 for s in size)
    verts = [(-x,-y,-z),(-x,-y,z),(-x,y,-z),(-x,y,z),
             (x,-y,-z),(x,-y,z),(x,y,-z),(x,y,z)]
    faces = [(0,4,6,2),(1,3,7,5),(0,1,5,4),(2,6,7,3),(0,2,3,1),(4,5,7,6)]
    ob = mesh(name, verts, faces, mat, group, parent)
    ob.location = pos
    if rotation:
        ob.rotation_euler = rotation
    if radius:
        bevel(ob, radius)
    return ob

def cylinder(name, pos, radius, depth, mat, group, parent=None, axis=(0,0,1), n=48, bevel_width=.0005, r2=None):
    r2 = radius if r2 is None else r2
    verts = [(r*cos(2*pi*i/n),r*sin(2*pi*i/n),z) for r,z in [(radius,-depth/2),(r2,depth/2)] for i in range(n)]
    faces = [tuple(range(n-1,-1,-1)),tuple(range(n,2*n))]
    faces += [(i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n)]
    ob = mesh(name,verts,faces,mat,group,parent,True)
    ob.location = pos
    ob.rotation_euler = Vector(axis).to_track_quat('Z','Y').to_euler()
    for p in ob.data.polygons[:2]:
        p.use_smooth = False
    if bevel_width:
        bevel(ob,bevel_width,2)
    return ob

def ring(name, pos, outer, inner, depth, mat, group, parent=None, axis=(0,0,1), n=64):
    verts = [(r*cos(2*pi*i/n),r*sin(2*pi*i/n),z) for z in [-depth/2,depth/2] for r in [outer,inner] for i in range(n)]
    faces = []
    for i in range(n):
        j = (i+1)%n
        faces += [(i,j,j+2*n,i+2*n),(i+n,i+3*n,j+3*n,j+n),
                  (i,i+n,j+n,j),(i+2*n,j+2*n,j+3*n,i+3*n)]
    ob = mesh(name,verts,faces,mat,group,parent,True)
    ob.location = pos
    ob.rotation_euler = Vector(axis).to_track_quat('Z','Y').to_euler()
    bevel(ob,.00025,2)
    return ob

def rod(name, a, b, radius, mat, group, parent=None, r2=None, n=24):
    a,b = Vector(a),Vector(b)
    return cylinder(name,(a+b)/2,radius,(b-a).length,mat,group,parent,b-a,n,r2=r2)

def line(name, points, radius, mat, group, parent=None, cyclic=False):
    data = bpy.data.curves.new(name + ' | route','CURVE')
    enum_set(data,'dimensions','3D')
    data.resolution_u = 2 if 'coil spring' in name else 12
    data.bevel_depth, data.bevel_resolution = radius, 3
    spl = data.splines.new('BEZIER')
    spl.bezier_points.add(len(points)-1)
    for v,p in zip(spl.bezier_points,points):
        v.co = p
        enum_set(v,'handle_left_type','AUTO')
        enum_set(v,'handle_right_type','AUTO')
    spl.use_cyclic_u = cyclic
    return link(bpy.data.objects.new(name,data),group,parent) if not mat else curve_material(data,name,mat,group,parent)

def curve_material(data,name,mat,group,parent):
    ob = link(bpy.data.objects.new(name,data),group,parent)
    data.materials.append(M[mat])
    return ob

def poly_prism(name, outline, low, high, mat, group, parent=None, radius=.001):
    n=len(outline)
    verts=[(x,y,z) for z in [low,high] for x,y in outline]
    faces=[tuple(range(n-1,-1,-1)),tuple(range(n,2*n))]
    faces += [(i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n)]
    ob=mesh(name,verts,faces,mat,group,parent)
    if radius:
        bevel(ob,radius)
    return ob

def chamfer_rect(cx,cy,l,w,c):
    x,y=l/2,w/2
    return [(cx-x+c,cy-y),(cx+x-c,cy-y),(cx+x,cy-y+c),(cx+x,cy+y-c),
            (cx+x-c,cy+y),(cx-x+c,cy+y),(cx-x,cy+y-c),(cx-x,cy-y+c)]

def material(key,label,color,metal=0,rough=.5,grain=0,emission=0):
    mat=bpy.data.materials.new(label)
    mat.use_nodes=True
    mat.diffuse_color=(*color,1)
    nodes=mat.node_tree.nodes
    bs=next(n for n in nodes if n.type=='BSDF_PRINCIPLED')
    bs.inputs['Base Color'].default_value=(*color,1)
    bs.inputs['Metallic'].default_value=metal
    bs.inputs['Roughness'].default_value=rough
    if emission:
        bs.inputs['Emission Color'].default_value=(*color,1)
        bs.inputs['Emission Strength'].default_value=emission
    if grain:
        noise=nodes.new('ShaderNodeTexNoise')
        noise.inputs['Scale'].default_value=440 if key in ('rubber','rf') else 280
        noise.inputs['Detail'].default_value=2
        bump=nodes.new('ShaderNodeBump')
        bump.inputs['Strength'].default_value=grain
        bump.inputs['Distance'].default_value=.00012
        mat.node_tree.links.new(noise.outputs['Fac'],bump.inputs['Height'])
        mat.node_tree.links.new(bump.outputs['Normal'],bs.inputs['Normal'])
    M[key]=mat
    return mat

def text(name,body,pos,size,mat,group,parent=None,rotation=(0,0,0),font='sans'):
    data=bpy.data.curves.new(name+' | lettering','FONT')
    data.body=body
    data.size=size
    data.extrude=.000015
    data.space_character=1.15
    data.font=FONTS[font]
    ob=link(bpy.data.objects.new(name,data),group,parent)
    ob.location=pos
    ob.rotation_euler=rotation
    data.materials.append(M[mat])
    return ob

def bolt(name,pos,group,parent=None,axis=(0,0,1),r=.0024):
    # A recessed hex socket is modeled into the head rather than painted on it.
    ring(name+' | washer',pos,r*1.23,r*.50,.0005,'steel',group,parent,axis,n=24)
    q=Vector(axis).to_track_quat('Z','Y')
    pos=Vector(pos)
    points=[]
    for rad,z in [(r,-.00025),(r,.0012),(r*.48,.0012),(r*.48,.0003)]:
        for i in range(6):
            points.append(tuple(pos+q@Vector((rad*cos(i*pi/3),rad*sin(i*pi/3),z))))
    faces=[]
    for i in range(6):
        j=(i+1)%6
        faces += [(i,j,j+6,i+6),(i+6,j+6,j+12,i+12),(i+12,j+12,j+18,i+18)]
    faces.append(tuple(range(18,24)))
    ob=mesh(name+' | socket head',points,faces,'steel',group,parent)
    bevel(ob,.00012,2)
    return ob

def explode_driver(ob,offset):
    for i,amount in enumerate(offset):
        if amount:
            fc=ob.driver_add('location',i)
            d=fc.driver
            d.expression=f'{ob.location[i]:.9f}+e*{amount:.9f}'
            v=d.variables.new(); v.name='e'
            enum_set(v,'type','SINGLE_PROP')
            v.targets[0].id=ROOT
            v.targets[0].data_path='["Explode"]'

def custom_driver(ob,channel,index,prop,expression):
    fc=ob.driver_add(channel,index)
    d=fc.driver; d.expression=expression
    v=d.variables.new(); v.name='a'
    enum_set(v,'type','SINGLE_PROP')
    v.targets[0].id=ROOT
    v.targets[0].data_path=f'["{prop}"]'

def init():
    global ROOT,FONTS
    for ob in list(bpy.data.objects):
        bpy.data.objects.remove(ob,do_unlink=True)
    for co in list(bpy.data.collections):
        bpy.data.collections.remove(co)
    for name in ('00 | Controls','01 | Chassis','02 | Suspension','03 | Wheels',
                 '04 | Electronic trays','05 | Enclosure','06 | Radar','07 | Antennas',
                 '08 | Harness','90 | Studio','99 | Blueprint'):
        collection(name)
    enum_set(SC.unit_settings,'system','METRIC')
    enum_set(SC.unit_settings,'length_unit','MILLIMETERS')
    SC.unit_settings.scale_length=1
    material('alloy','6061-T6 | bead blasted aluminum',(.36,.41,.45),.84,.32,.16)
    material('steel','A4 | machined stainless fasteners',(.48,.53,.58),.94,.24)
    material('blackmetal','Hard anodized graphite',(.027,.037,.044),.75,.34,.10)
    material('shell','Matte carbon filled enclosure',(.064,.078,.087),.15,.52,.22)
    material('rubber','EPDM | all terrain rubber',(.018,.021,.024),0,.86,.30)
    material('rf','RF absorbing radome | fine ceramic polymer',(.040,.046,.049),.03,.88,.26)
    material('gasket','Elastomer | sealed seams',(.007,.011,.014),0,.92)
    material('pcb','FR4 | midnight green solder mask',(.025,.125,.085),.22,.43)
    material('gold','Gold plated RF / copper contacts',(.48,.29,.087),.82,.27)
    material('ceramic','GNSS | ceramic white',(.56,.61,.63),.08,.48)
    material('ink','Laser etched legends',(.57,.64,.68),.30,.52)
    material('led','Telemetry | ice blue diode',(.009,.28,.92),.08,.22,emission=5)
    material('amber','Caution | ochre powder coat',(.64,.34,.045),.18,.53)
    material('lens','Optical glass | dark sapphire',(.01,.04,.08),.35,.12)
    material('stage','Studio | charcoal ceramic',(.016,.025,.033),.45,.32)
    material('floor','Backdrop | midnight',(.009,.014,.019),.12,.5)
    FONTS={
        'sans':bpy.data.fonts.load(r'C:\Windows\Fonts\bahnschrift.ttf'),
        'mono':bpy.data.fonts.load(r'C:\Windows\Fonts\DejaVuSansMono.ttf')}
    ROOT=empty('R04_Controls','00 | Controls')
    ROOT['Explode']=0.0
    ROOT['Radar_Azimuth_deg']=0.0
    ROOT['Radar_Elevation_deg']=18.0
    ROOT['length_mm']=600.0; ROOT['width_mm']=400.0
    ROOT['height_mm']=450.0; ROOT['wheel_diameter_mm']=150.0
    ROOT['wheelbase_mm']=380.0
    ROOT['description']='Four wheel radar / wireless / AI laboratory prototype'
    ROOT.id_properties_ui('Explode').update(min=0,max=1,description='0 assembled; 1 exploded service configuration')
    ROOT.id_properties_ui('Radar_Azimuth_deg').update(min=-180,max=180,description='Yaw bearing axis')
    ROOT.id_properties_ui('Radar_Elevation_deg').update(min=-5,max=55,description='Radome look-up angle; assembly nominal at 18 degrees')
    ROOT.rotation_euler=(0,0,0)
    ROOT.keyframe_insert('rotation_euler',index=2,frame=1)
    ROOT.rotation_euler.z=2*pi
    ROOT.keyframe_insert('rotation_euler',index=2,frame=241)
    # Blender 5 layered actions store f-curves in action channel bags.
    if ROOT.animation_data and ROOT.animation_data.action:
        action=ROOT.animation_data.action
        for layer in action.layers:
            for strip in layer.strips:
                for bag in strip.channelbags:
                    for fc in bag.fcurves:
                        for key in fc.keyframe_points:
                            enum_set(key,'interpolation','LINEAR')
    SC.frame_start,SC.frame_end,SC.render.fps=1,240,24
    SC.frame_set(1)
    for frame,label in [(1,'HERO | assembled'),(61,'PORT PROFILE'),(121,'REAR SYSTEMS'),(181,'STARBOARD'),(240,'LOOP END')]:
        SC.timeline_markers.new(label,frame=frame)

def chassis():
    g='01 | Chassis'
    p=empty('Main_Chassis',g)
    GROUPS['chassis']=p
    for s in [-1,1]:
        box(f'Chassis | {s:+} longitudinal box rail',(0,s*.097,.115),(.500,.020,.028),'alloy',g,p,.0016)
        for x in [-.245,.245]:
            box('Chassis | corner joint block',(x,s*.097,.118),(.035,.032,.032),'blackmetal',g,p,.002)
            for dx in [-.009,.009]:
                bolt('Chassis | M4 corner screw',(x+dx,s*.097,.135),g,p)
        rod('Chassis | diagonal underside brace',(-.23,s*.085,.092),(.23,-s*.085,.092),.0045,'blackmetal',g,p)
    for x in [-.23,-.10,.065,.23]:
        box('Chassis | removable crossmember',(x,0,.116),(.018,.180,.026),'alloy',g,p,.0013)
    poly_prism('Chassis | skid / battery support',chamfer_rect(0,0,.466,.180,.016),.080,.085,'blackmetal',g,p,.001)
    for x in [-.206,-.08,.08,.206]:
        for y in [-.076,.076]:
            bolt('Skid | flush fastener',(x,y,.0798),g,p,axis=(0,0,-1),r=.002)
    for x in [-.282,.282]:
        box('Chassis | bumper cross bar',(x,0,.157),(.024,.269,.020),'blackmetal',g,p,.003)
        for y in [-.123,.123]:
            box('Bumper | machined end shoe',(x,y,.157),(.036,.025,.027),'alloy',g,p,.003)
            bolt('Bumper | through screw',(x,y,.172),g,p)
        rod('Bumper | lower impact rail',(x,-.128,.131),(x,.128,.131),.005,'steel',g,p)
    # Overall length is set by the end faces of the two tow clevises.
    for x in [-.300,.300]:
        for y in [-.075,.075]:
            axis=(1 if x>0 else -1,0,0)
            ring('Recovery | tow eye',(x-axis[0]*.006,y,.144),.011,.006,.012,'alloy',g,p,axis,n=40)
    for x in [-.20,.20]:
        for y in [-.080,.080]:
            cylinder('Electronics | isolated stand-off',(x,y,.146),.004,.035,'steel',g,p)
    print('STAGE chassis complete',flush=True)

def suspension():
    g='02 | Suspension'
    p=empty('Suspension_System',g)
    GROUPS['suspension']=p
    for x,ax in [(-.19,'F'),(.19,'R')]:
        for s,side in [(-1,'L'),(1,'R')]:
            k=ax+side
            q=empty('Suspension_'+k,g,parent=p)
            for z,reach in [(.083,.156),(.108,.148)]:
                a=(x-.036,s*.099,z+.006); b=(x+.036,s*.099,z+.006); c=(x,s*reach,z-.011)
                rod(k+' | wishbone fore link',a,c,.0042,'blackmetal',g,q)
                rod(k+' | wishbone aft link',b,c,.0042,'blackmetal',g,q)
                rod(k+' | inboard pivot shaft',a,b,.0028,'steel',g,q)
                for v in [a,b,c]:
                    cylinder(k+' | pivot bearing',v,.006,.010,'alloy',g,q,axis=(1,0,0),n=24)
                    bolt(k+' | captive pivot screw',(v[0]-.006,v[1],v[2]),g,q,axis=(-1,0,0),r=.0018)
            box(k+' | upright knuckle',(x,s*.151,.075),(.023,.014,.044),'alloy',g,q,.003)
            cylinder(k+' | brushless hub motor',(x,s*.126,.075),.024,.026,'blackmetal',g,q,axis=(0,1,0))
            cylinder(k+' | axle drive',(x,s*.151,.075),.007,.035,'steel',g,q,axis=(0,1,0))
            for n in range(5):
                ring(k+' | CV boot bellows',(x,s*(.135+n*.003),.075),.010-n*.00045,.005,.0018,'rubber',g,q,axis=(0,1,0),n=28)
            top=Vector((x-.017,s*.112,.205))
            bottom=Vector((x+.018,s*.150,.086))
            vec=top-bottom; u=vec.normalized()
            rod(k+' | damper chromium piston',bottom,bottom+vec*.67,.0032,'steel',g,q)
            rod(k+' | anodized shock body',bottom+vec*.48,top,.0063,'blackmetal',g,q)
            quat=u.to_track_quat('Z','Y')
            helix=[]
            for i in range(241):
                t=i/240; a=2*pi*9*t
                helix.append(tuple(bottom+vec*(.12+.76*t)+quat@Vector((.010*cos(a),.010*sin(a),0))))
            line(k+' | nine turn coil spring',helix,.00115,'steel',g,q)
            for t in [.105,.90]:
                cylinder(k+' | spring seat',bottom+vec*t,.012,.004,'alloy',g,q,axis=u)
            for v in [top,bottom]:
                cylinder(k+' | shock eye',v,.006,.012,'blackmetal',g,q,axis=(0,1,0),n=28)
                bolt(k+' | shock pin',(v.x,v.y+s*.007,v.z),g,q,axis=(0,s,0),r=.002)
            if ax=='F':
                rod(k+' | steering tie rod',(x-.030,s*.112,.104),(x-.028,s*.156,.091),.0023,'steel',g,q)
    print('STAGE suspension complete',flush=True)

def wheels():
    g='03 | Wheels'
    # Lathed, closed shoulder/sidewall mesh, with radially patterned true tread.
    n=96
    profile=[(-.026,.038),(-.029,.043),(-.029,.055),(-.0255,.064),(-.019,.0695),
             (0,.070),( .019,.0695),(.0255,.064),(.029,.055),(.029,.043),(.026,.038)]
    verts=[(r*cos(2*pi*i/n),y,r*sin(2*pi*i/n)) for y,r in profile for i in range(n)]
    faces=[]
    for j in range(len(profile)):
        k=(j+1)%len(profile)
        for i in range(n):
            f=(i+1)%n
            faces.append((j*n+i,j*n+f,k*n+f,k*n+i))
    tyre_data=None; tread_data=None
    for x,ax in [(-.19,'F'),(.19,'R')]:
        for s,side in [(-1,'L'),(1,'R')]:
            k=ax+side
            p=empty('Wheel_'+k,g,(x,s*.17035,.0749496))
            p['diameter_mm']=150.0
            p['width_mm']=58.0
            p['wheelbase_mm']=380.0
            explode_driver(p,(0,s*.055,0))
            GROUPS['wheel_'+k]=p
            if tyre_data is None:
                ob=mesh(k+' | reinforced tire carcass',verts,faces,'rubber',g,p,True)
                tyre_data=ob.data
            else:
                ob=link(bpy.data.objects.new(k+' | reinforced tire carcass',tyre_data),g,p)
            if tread_data is None:
                tv,tf=[],[]
                for row in [-1,0,1]:
                    for i in range(36):
                        a=2*pi*(i+(0.48 if row==0 else 0))/36
                        yc=row*.016
                        w=.0145; d=.0090
                        # Chevron blocks follow the cylindrical crown.
                        local=[(-d/2,-w/2),(d/2,-w/2+.0024),(d/2+.0016,w/2),(-d/2+.0016,w/2-.0024)]
                        base=len(tv)
                        for r in [.0685,.075]:
                            for tangent,y in local:
                                theta=a+tangent/.073
                                rad=r-(.001 if row else 0)
                                tv.append((rad*cos(theta),yc+y,rad*sin(theta)))
                        tf += [(base,base+3,base+2,base+1),(base+4,base+5,base+6,base+7)]
                        for j in range(4):
                            tf.append((base+j,base+(j+1)%4,base+(j+1)%4+4,base+j+4))
                ob=mesh(k+' | 108 interlocked tread blocks',tv,tf,'rubber',g,p)
                bevel(ob,.00065,2)
                tread_data=ob.data
            else:
                ob=link(bpy.data.objects.new(k+' | 108 interlocked tread blocks',tread_data),g,p)
                bevel(ob,.00065,2)
            ring(k+' | open hub barrel',(0,0,0),.038,.032,.044,'blackmetal',g,p,axis=(0,1,0))
            cylinder(k+' | recessed brake / drive disc',(0,-s*.012,0),.032,.005,'blackmetal',g,p,axis=(0,1,0))
            for y in [-.0292,.0292]:
                ring(k+' | sidewall molded rib',(0,y,0),.0577,.0562,.0009,'rubber',g,p,axis=(0,1,0))
                ring(k+' | raised rim bead',(0,math.copysign(.02865,y),0),.0422,.0395,.0020,'rubber',g,p,axis=(0,1,0))
            y=s*.018
            ring(k+' | beadlock alloy rim',(0,y,0),.043,.036,.006,'alloy',g,p,axis=(0,1,0))
            ring(k+' | inner machined lip',(0,y+s*.0008,0),.035,.0328,.004,'steel',g,p,axis=(0,1,0))
            cylinder(k+' | central axle cap',(0,y+s*.003,0),.013,.010,'blackmetal',g,p,axis=(0,1,0))
            ring(k+' | cap collar',(0,y+s*.006,0),.0145,.0125,.002,'alloy',g,p,axis=(0,1,0),n=40)
            for i in range(8):
                a=2*pi*i/8
                spoke=box(k+' | forged Y spoke',( .025*cos(a),y-.003*s,.025*sin(a)),(.028,.006,.006),'alloy',g,p,.001)
                spoke.rotation_euler.y=-a
            for i in range(16):
                a=2*pi*i/16
                bolt(k+' | beadlock M2',(.0395*cos(a),y+s*.004,.0395*sin(a)),g,p,axis=(0,s,0),r=.00105)
            for i in range(6):
                a=2*pi*i/6
                bolt(k+' | axle lug',(.009*cos(a),y+s*.009,.009*sin(a)),g,p,axis=(0,s,0),r=.0013)
            # Sidewall markings face outwards on both vehicle sides.
            rot=(pi/2 if s<0 else -pi/2,0,0 if s<0 else pi)
            text(k+' | tire sidewall','FIELD / 150',( -.023,s*.0293,.054),.0054,'ink',g,p,rot,font='mono')
            text(k+' | tire pressure','UGV  0.8 BAR',(-.024,s*.0293,-.057),.0041,'rubber',g,p,rot,font='mono')
    print('STAGE wheels complete',flush=True)

def pcb_components(parent,center,size,label):
    g='04 | Electronic trays'
    cx,cy,z=center; l,w=size
    board=box(label+' | 4 layer PCB',(cx,cy,z),(l,w,.0022),'pcb',g,parent,.001)
    for dx in [-l*.42,l*.42]:
        for dy in [-w*.40,w*.40]:
            ring(label+' | plated mounting via',(cx+dx,cy+dy,z+.00125),.0024,.0012,.00025,'gold',g,parent,n=20)
            bolt(label+' | PCB mounting screw',(cx+dx,cy+dy,z+.0016),g,parent,r=.0012)
    for row in [-1,1]:
        for i in range(8):
            px=cx-l*.34+i*l*.092; py=cy+row*w*.35
            box(label+' | SMD passive',(px,py,z+.0022),(.003,.0016,.0014),'blackmetal',g,parent,.00018)
            for s in [-1,1]:
                box(label+' | solder termination',(px+s*.0013,py,z+.0022),(.00065,.00165,.00142),'steel',g,parent,.00008)
            line(label+' | routed copper trace',[(px,py,z+.00125),(px,cy+row*w*.24,z+.00125),
                 (cx+(i-3.5)*.002,cy+row*w*.17,z+.00125)],.00014,'gold',g,parent)
    return board

def heatsink(parent,center,size,label,mat='alloy',count=14):
    g='04 | Electronic trays'
    x,y,z=center; l,w,h=size
    box(label+' | thermal interface plate',(x,y,z),(l,w,.004),'blackmetal',g,parent,.001)
    for i in range(count):
        yy=y-w/2+.002+(w-.004)*i/(count-1)
        box(label+' | extruded cooling fin',(x,yy,z+h/2),(l,.00125,h),mat,g,parent,.00022)
    for dx in [-l*.43,l*.43]:
        for dy in [-w*.39,w*.39]:
            bolt(label+' | heat sink retention',(x+dx,y+dy,z+h+.001),g,parent,r=.0013)

def electronics():
    g='04 | Electronic trays'
    tray=empty('Electronics_Tray',g)
    explode_driver(tray,(0,0,.145))
    poly_prism('Electronics | removable carrier',chamfer_rect(0,0,.443,.175,.011),.170,.174,'alloy',g,tray,.001)
    for x in [-.214,.214]:
        box('Carrier | raised attachment flange',(x,0,.178),(.008,.178,.016),'blackmetal',g,tray,.0007)
        for y in [-.070,.070]:
            bolt('Carrier | captive tray screw',(x,y,.187),g,tray)
    GROUPS['tray']=tray
    p=empty('Battery_Module',g)
    GROUPS['battery']=p
    explode_driver(p,(0,0,.080))
    box('Battery | LiFePO4 24V sealed pack',(.105,0,.143),(.223,.152,.048),'blackmetal',g,p,.004)
    for x in [.007,.203]:
        box('Battery | reinforced end cap',(x,0,.143),(.016,.154,.050),'shell',g,p,.003)
    for y in [-.059,.059]:
        box('Battery | retention strap',(.104,y,.168),(.171,.009,.003),'steel',g,p,.0006)
    box('Battery | specification plate',(.105,0,.168),(.093,.041,.0006),'gasket',g,p,.001)
    text('Battery | voltage label','24 V  /  LiFePO4',(.065,-.005,.169),.006,'ink',g,p,font='mono')
    text('Battery | service label','R04-BAT  //  08',(.067,-.016,.169),.004,'ink',g,p,font='mono')
    box('Battery | HV connector',(-.012,-.043,.148),(.015,.022,.017),'amber',g,p,.002)
    for y in [-.047,-.039]:
        cylinder('Battery | plated terminals',(-.021,y,.148),.0025,.012,'gold',g,p,axis=(1,0,0),n=20)
    line('Battery | red power loom',[(-.020,-.043,.145),(-.038,-.050,.150),(-.054,-.043,.167)],.0022,'rubber',g,p)
    p=empty('AI_Computer',g)
    GROUPS['ai']=p
    explode_driver(p,(0,0,.205))
    pcb_components(p,(-.110,0,.182),(.148,.128),'AI SBC')
    for y in [-.041,.041]:
        for x in [-.144,-.124,-.104]:
            box('AI | DDR / memory package',(x,y,.186),(.014,.012,.005),'blackmetal',g,p,.0005)
    box('AI | edge inference SoC',(-.099,0,.189),(.039,.039,.008),'blackmetal',g,p,.001)
    heatsink(p,(-.098,0,.197),(.078,.066,.022),'AI compute',count=16)
    for y in [-.047,-.026,.014,.043]:
        box('AI | shielded edge IO',(-.187,y,.190),(.022,.016,.014),'alloy',g,p,.001)
        box('AI | IO aperture',(-.1985,y,.190),(.0006,.012,.009),'gasket',g,p,.0003)
    for i in range(12):
        for y in [-.059,.059]:
            box('AI | gold expansion contacts',(-.085+i*.0026,y,.1835),(.0014,.004,.00035),'gold',g,p,.00006)
    text('AI | board identifier','AI EDGE / R04',(-.162,-.055,.184),.0045,'ink',g,p,font='mono')
    p=empty('Communication_Board',g)
    GROUPS['comm']=p
    explode_driver(p,(0,0,.205))
    pcb_components(p,(.062,.046,.181),(.080,.062),'Wireless')
    box('Wireless | RF shield can',(.064,.050,.190),(.041,.032,.014),'steel',g,p,.0015)
    text('Wireless | can engraving','MIMO',(.048,.046,.1975),.006,'blackmetal',g,p,font='mono')
    box('Wireless | modem chip',(.042,.026,.185),(.015,.010,.006),'blackmetal',g,p,.0005)
    for y in [.035,.061]:
        cylinder('Wireless | SMA feedthrough',(.104,y,.188),.0031,.012,'gold',g,p,axis=(1,0,0),n=24)
        ring('Wireless | SMA collar',(.109,y,.188),.004,.002,.002,'steel',g,p,axis=(1,0,0),n=20)
    p=empty('Radar_Processor',g)
    GROUPS['processor']=p
    explode_driver(p,(0,0,.205))
    pcb_components(p,(.065,-.045,.181),(.097,.061),'Radar DSP')
    heatsink(p,(.066,-.043,.191),(.060,.040,.019),'Radar DSP',mat='blackmetal',count=11)
    for i in range(3):
        box('Radar DSP | RF MMIC',(.036+i*.019,-.067,.186),(.009,.008,.006),'blackmetal',g,p,.0006)
    box('Radar DSP | IF harness',(.118,-.043,.187),(.014,.032,.011),'shell',g,p,.0008)
    text('Radar DSP | identifier','RF / DSP',(.037,-.019,.183),.0043,'ink',g,p,font='mono')
    harness=empty('Power_Data_Harness','08 | Harness')
    explode_driver(harness,(0,0,.145))
    for i in range(3):
        line('Harness | braided bus '+str(i),[(-.184,.073-i*.004,.181),(-.080,.078-i*.004,.184),
             (.018,.077-i*.004,.180),(.127,.020-i*.004,.181),(.175,.043-i*.004,.167)],.0015,'rubber','08 | Harness',harness)
    for x in [-.136,-.010,.111]:
        box('Harness | loom clamp',(x,.072,.184),(.006,.019,.008),'shell','08 | Harness',harness,.0006)
    print('STAGE electronic trays complete',flush=True)

def enclosure():
    g='05 | Enclosure'
    p=empty('Body_Shell',g)
    GROUPS['shell']=p
    explode_driver(p,(0,0,.320))
    lower=chamfer_rect(0,0,.520,.246,.040)
    upper=chamfer_rect(0,0,.490,.220,.025)
    # A closed wall section with real openings on the two long sides.
    inner_lower=chamfer_rect(0,0,.510,.236,.040)
    inner_upper=chamfer_rect(0,0,.480,.210,.025)
    v=[(x,y,z) for outline,z in [(lower,.164),(upper,.237),(inner_lower,.164),(inner_upper,.237)] for x,y in outline]
    f=[]
    for i in range(8):
        j=(i+1)%8
        if i not in [0,4]:
            f.extend([(i,j,j+8,i+8),(i+16,i+24,j+24,j+16)])
        f.extend([(i,i+16,j+16,j),(i+8,j+8,j+24,i+24)])
    # Side panels consist of quad grids surrounding their ventilation aperture.
    for s in [-1,1]:
        xs=[-.220,.103,.215,.220]; zs=[.164,.178,.211,.237]
        def yy(z,inside=False):
            return s*(.123-(z-.164)/.073*.013-(.005 if inside else 0))
        for inside in [False,True]:
            for i in range(3):
                for j in range(3):
                    if i==1 and j==1:
                        continue
                    base=len(v)
                    v.extend([(xs[i],yy(zs[j],inside),zs[j]),(xs[i+1],yy(zs[j],inside),zs[j]),
                              (xs[i+1],yy(zs[j+1],inside),zs[j+1]),(xs[i],yy(zs[j+1],inside),zs[j+1])])
                    f.append(tuple(range(base,base+4)))
        corners=[(.103,.178),(.215,.178),(.215,.211),(.103,.211)]
        for i,(x,z) in enumerate(corners):
            x2,z2=corners[(i+1)%4]
            base=len(v)
            v.extend([(x,yy(z),z),(x2,yy(z2),z2),(x2,yy(z2,True),z2),(x,yy(z,True),z)])
            f.append(tuple(range(base,base+4)))
    ob=mesh('Enclosure | hollow chamfered composite housing',v,f,'shell',g,p)
    # Merge the quad-grid boundary vertices to keep a continuous watertight wall.
    bm=bmesh.new(); bm.from_mesh(ob.data)
    bmesh.ops.remove_doubles(bm,verts=list(bm.verts),dist=.00001)
    bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces)); bm.to_mesh(ob.data); bm.free()
    bevel(ob,.0012,3)
    poly_prism('Enclosure | sealed removable top cover',chamfer_rect(0,0,.486,.216,.025),.2375,.244,'shell',g,p,.0018)
    line('Enclosure | cover gasket',[(x,y,.2377) for x,y in chamfer_rect(0,0,.487,.217,.025)],.00065,'gasket',g,p,True)
    for x in [-.205,-.124,.130,.205]:
        for s in [-1,1]:
            bolt('Enclosure | captive cover M3',(x,s*.098,.245),g,p,r=.002)
    for x,length in [(-.179,.095),(.167,.106)]:
        poly_prism('Enclosure | service hatch gasket',chamfer_rect(x,0,length,.165,.008),.244,.2452,'gasket',g,p,.0006)
        poly_prism('Enclosure | recessed service hatch',chamfer_rect(x,0,length-.003,.161,.008),.2451,.2482,'blackmetal',g,p,.0012)
        for xx in [x-length/2+.010,x+length/2-.010]:
            for y in [-.067,.067]:
                bolt('Service hatch | flush screw',(xx,y,.2485),g,p,r=.0015)
    text('Top cover | AI hatch label','AI / SERVICE',(-.214,-.016,.249),.0055,'ink',g,p,font='mono')
    text('Top cover | battery hatch label','POWER / LINK',(.131,-.036,.249),.0052,'ink',g,p,font='mono')
    # Sloped satin alloy guards make the outer corners visibly structural.
    for s in [-1,1]:
        for x in [-.224,.224]:
            poly_prism('Cover | alloy corner protector',chamfer_rect(x,s*.096,.050,.038,.009),.244,.248,'alloy',g,p,.0015)
            bolt('Corner guard | countersunk screw',(x,s*.093,.249),g,p,r=.0017)
        # Slats span an actual opening, with visible gaps between them.
        for i in range(17):
            x=.108+i*.00625
            slat=box('Enclosure | cooling louver',(x,s*.1167,.1945),(.0026,.0052,.029),'blackmetal',g,p,.00045)
            slat.rotation_euler.x=s*radians(10)
        for x in [.106,.212]:
            bolt('Vent | frame fastening',(x,s*.120,.177),g,p,axis=(0,s,0),r=.0014)
        door=box('Enclosure | equipment access door',(-.041,s*.120,.194),(.131,.006,.038),'blackmetal',g,p,.002)
        door.rotation_euler.x=s*radians(10)
        gasket=box('Enclosure | access door gasket',(-.041,s*.117,.194),(.135,.005,.042),'gasket',g,p,.002)
        gasket.rotation_euler.x=s*radians(10)
        for x in [-.096,.014]:
            for z in [.183,.205]:
                bolt('Access door | socket screw',(x,s*.125,z),g,p,axis=(0,s,0),r=.0017)
        for z in [.184,.203]:
            cylinder('Access door | hinge barrel',(.030,s*.121,z),.003,.013,'alloy',g,p,axis=(0,0,1),n=24)
        rot=(pi/2 if s<0 else -pi/2,0,0 if s<0 else pi)
        text('Enclosure | model lettering','R-04',(-.194,s*.1225,.192),.016,'ink',g,p,rot)
        text('Enclosure | discipline lettering','RADAR / AUTONOMY',(-.194,s*.126,.176),.0037,'ink',g,p,rot,font='mono')
        text('Access door | laser serial','LAB  /  004',(-.083,s*.125,.191),.0048,'ink',g,p,rot,font='mono')
        # Fenders are short folded covers; wishbones and shock coils stay exposed.
        for x in [-.19,.19]:
            verts=[]
            profile=[(-.093,.156),(-.061,.183),(-.047,.189),(.047,.189),(.061,.183),(.093,.156)]
            for yy in [s*.139,s*.198]:
                verts.extend([(x+dx,yy,z) for dx,z in profile])
                verts.extend([(x+dx,yy,z-.004) for dx,z in profile])
            faces=[]
            for j in range(5):
                faces.extend([(j,j+1,j+13,j+12),(j+6,j+18,j+19,j+7),
                              (j,j+6,j+7,j+1),(j+12,j+13,j+19,j+18)])
            faces.extend([(0,12,18,6),(5,11,23,17)])
            fender=mesh('Fender | folded wheel arch',verts,faces,'shell',g,p)
            bevel(fender,.0018,3)
            rod('Fender | tubular outer edge',(x-.058,s*.198,.183),(x+.058,s*.198,.183),.0013,'alloy',g,p)
            for dx in [-.044,.044]:
                bolt('Fender | attachment screw',(x+dx,s*.154,.190),g,p,r=.0014)
    # Front sensing face: dark inset radar, optical camera, guarded cabling.
    box('Front | recessed sensor surround',(-.258,0,.194),(.018,.099,.048),'alloy',g,p,.004)
    box('Front | near field sensor radome',(-.268,0,.195),(.006,.087,.035),'rf',g,p,.003)
    for y in [-.038,.038]:
        for z in [.182,.208]:
            bolt('Front | sensor retention',(-.272,y,z),g,p,axis=(-1,0,0),r=.0012)
    cylinder('Front | camera housing',(-.272,0,.159),.012,.015,'blackmetal',g,p,axis=(-1,0,0))
    ring('Front | camera focus ring',(-.280,0,.159),.0105,.0068,.003,'steel',g,p,axis=(-1,0,0))
    cylinder('Front | AI perception optic',(-.282,0,.159),.0068,.001,'lens',g,p,axis=(-1,0,0),n=48)
    for s in [-1,1]:
        box('Front | telemetry light cluster',(-.253,s*.095,.213),(.012,.031,.015),'blackmetal',g,p,.002)
        for i in range(3):
            cylinder('Front | blue telemetry diode',(-.2595,s*(.085+i*.010),.213),.0020,.0018,'led',g,p,axis=(-1,0,0),n=24)
    line('Front | sensor impact guard',[(-.276,-.061,.193),(-.286,-.061,.172),(-.286,-.044,.139),
         (-.286,.044,.139),(-.286,.061,.172),(-.276,.061,.193)],.0028,'steel',g,p)
    # Rugged rear bulkhead ports.
    box('Rear | connection bulkhead',(.258,0,.192),(.019,.122,.044),'blackmetal',g,p,.003)
    for y,r in [(-.037,.009),(0,.012),(.037,.008)]:
        ring('Rear | IP67 circular port',(.269,y,.192),r,r*.61,.010,'alloy',g,p,axis=(1,0,0),n=32)
        cylinder('Rear | port dust cap',(.275,y,.192),r*.59,.003,'gasket',g,p,axis=(1,0,0),n=32)
        for i in range(5):
            a=i*2*pi/5
            cylinder('Rear | contact pin',(.277,y+r*.3*cos(a),.192+r*.3*sin(a)),.0007,.0015,'gold',g,p,axis=(1,0,0),n=12,bevel_width=0)
    print('STAGE enclosure complete',flush=True)

def radar():
    g='06 | Radar'
    base=empty('Radar_Assembly',g)
    explode_driver(base,(0,0,.455))
    GROUPS['radar']=base
    cx=-.065
    cylinder('Radar | roof mounting flange',(cx,0,.250),.050,.010,'alloy',g,base,n=80)
    ring('Radar | fixed azimuth bearing',(cx,0,.263),.041,.031,.016,'blackmetal',g,base,n=80)
    for i in range(8):
        a=i*2*pi/8
        bolt('Radar | base flange M3',(cx+.043*cos(a),.043*sin(a),.256),g,base,r=.0017)
    yaw=empty('Radar_Gimbal',g,(cx,0,.263),base)
    custom_driver(yaw,'rotation_euler',2,'Radar_Azimuth_deg','a*pi/180')
    cylinder('Azimuth | rotating turntable',(0,0,.012),.035,.018,'alloy',g,yaw,n=80)
    ring('Azimuth | perimeter sealing ring',(0,0,.022),.0325,.0300,.004,'gasket',g,yaw,n=80)
    for i in range(12):
        a=i*2*pi/12
        bolt('Azimuth | bearing ring screw',(.029*cos(a),.029*sin(a),.025),g,yaw,r=.0014)
    panel_z=.450-(.089*cos(radians(18))+.0175*sin(radians(18)))
    hinge_x=.044
    pivot_height=panel_z-hinge_x*sin(radians(18))-.263
    for s in [-1,1]:
        # Open clevis with large visible side bearings; no floating radar parts.
        outline=[(-.026,.026),(.021,.026),(.038,.041),(.038,pivot_height-.017),
                 (.012,pivot_height+.011),(-.013,pivot_height+.011),(-.025,pivot_height-.007),(-.025,.057)]
        v=[(x+hinge_x,s*.095+dy,z) for dy in [-.005,.005] for x,z in outline]
        n=len(outline)
        f=[tuple(range(n-1,-1,-1)),tuple(range(n,2*n))]+[(i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n)]
        bracket=mesh('Gimbal | machined elevation clevis',v,f,'alloy',g,yaw)
        bevel(bracket,.0022,3)
        cylinder('Elevation | bearing housing',(hinge_x,s*.102,pivot_height),.018,.016,'blackmetal',g,yaw,axis=(0,1,0),n=64)
        ring('Elevation | sealed machined race',(hinge_x,s*.112,pivot_height),.016,.009,.003,'steel',g,yaw,axis=(0,1,0),n=48)
        cylinder('Elevation | shaft cap',(hinge_x,s*.114,pivot_height),.008,.005,'blackmetal',g,yaw,axis=(0,1,0),n=32)
        for i in range(4):
            a=i*pi/2
            bolt('Elevation | bearing cover screw',(hinge_x+.012*cos(a),s*.115,pivot_height+.012*sin(a)),g,yaw,axis=(0,s,0),r=.00125)
        rod('Gimbal | diagonal clevis brace',(.018,s*.026,.027),(.020+hinge_x,s*.090,.057),.0038,'blackmetal',g,yaw)
    box('Azimuth | geared drive housing',(.031,-.031,.036),(.044,.041,.026),'blackmetal',g,yaw,.003)
    box('Azimuth | drive cover',(.033,-.053,.036),(.035,.004,.020),'alloy',g,yaw,.001)
    for x in [.020,.045]:
        bolt('Azimuth | gearcase fastener',(x,-.056,.036),g,yaw,axis=(0,-1,0),r=.0014)
    elev=empty('Radar_Elevation_Pivot',g,(hinge_x,0,pivot_height),yaw)
    custom_driver(elev,'rotation_euler',1,'Radar_Elevation_deg','a*pi/180')
    GROUPS['elevation']=elev
    elev=empty('Radar_Panel_Frame',g,(-hinge_x,0,0),elev)
    case=box('Radar | sealed alloy back housing',(0,0,0),(.035,.294,.178),'alloy',g,elev,.0035)
    # The front radome is inset into the machined perimeter rather than a flat box.
    box('Radar | perimeter elastomer seal',(-.018,0,0),(.0015,.275,.162),'gasket',g,elev,.0015)
    panel=box('Radar_Panel',(-.019,0,0),(.0018,.266,.153),'rf',g,elev,.0016)
    panel['construction']='Rectangular sealed phased-array radome; RF absorbing polymer'
    panel['radome_width_mm']=266.0
    panel['radome_height_mm']=153.0
    # Subtle service seam divides the array into four replaceable subtiles.
    for y in [-.067,.067]:
        line('Radome | tile seam',[(-.0200,y,-.075),(-.0200,y,.075)],.00018,'gasket',g,elev)
    line('Radome | transverse seam',[(-.0200,-.131,0),(-.0200,.131,0)],.00017,'gasket',g,elev)
    for y in [-.140,.140]:
        for z in [-.079,.079]:
            bolt('Radome | perimeter retention',(-.0193,y,z),g,elev,axis=(-1,0,0),r=.0016)
    for y in [-.142,.142]:
        box('Radar | side bumper strip',(.002,y,0),(.021,.008,.117),'blackmetal',g,elev,.0016)
    # Backplate, radiating fins, wiring terminals and tactile seam.
    box('Radar | rear removable processor cover',(.020,0,0),(.006,.219,.121),'blackmetal',g,elev,.0025)
    for i in range(21):
        y=-.096+i*.0096
        box('Radar | backplate thermal fin',(.027,y,.006),(.012,.0026,.096),'alloy',g,elev,.0007)
    for y in [-.103,.103]:
        for z in [-.050,.050]:
            bolt('Radar | backplate screw',(.026,y,z),g,elev,axis=(1,0,0),r=.0015)
    for y,mat in [(-.073,'gold'),(.073,'alloy')]:
        cylinder('Radar | shielded rear connector',(.031,y,-.068),.005,.013,mat,g,elev,axis=(1,0,0),n=28)
        ring('Radar | connector locking collar',(.036,y,-.068),.006,.0035,.003,'steel',g,elev,axis=(1,0,0),n=24)
    text('Radar | lower lip identification','R04 / PHASED ARRAY',(-.0201,-.061,-.086),.0048,'blackmetal',g,elev,(pi/2,0,-pi/2),font='mono')
    # Linear elevation actuator tracks a moving clevis on the panel's back.
    target=empty('Elevation_Actuator_Target',g,(.035,.050,.048),elev)
    anchor=empty('Elevation_Actuator_Anchor',g,(.064,.050,.029),yaw)
    tr=anchor.constraints.new('DAMPED_TRACK'); tr.target=target
    enum_set(tr,'track_axis','TRACK_Z')
    cylinder('Elevation | actuator body',(0,0,.026),.0068,.049,'blackmetal',g,anchor,n=40)
    ring('Elevation | actuator gland',(0,0,.051),.0078,.0032,.005,'alloy',g,anchor,n=40)
    piston=cylinder('Elevation | polished extending piston',(0,0,.070),.0029,.070,'steel',g,anchor,n=32)
    for channel,expression in [('scale','max(0.008,d-0.044)/0.070'),('location','(d+0.044)/2')]:
        fc=piston.driver_add(channel,2); dr=fc.driver; dr.expression=expression
        v=dr.variables.new(); v.name='d'; enum_set(v,'type','LOC_DIFF')
        v.targets[0].id=anchor; v.targets[1].id=target
    cylinder('Elevation | moving clevis pin',(.035,.050,.048),.005,.014,'alloy',g,elev,axis=(0,1,0),n=24)
    line('Radar | braided coax service loop',[(.038,-.073,-.068),(.058,-.091,-.089),(.051,-.116,-.096),
          (.015,-.118,-.084),(-.003,-.111,-.066)],.0020,'rubber',g,elev)
    line('Radar | rotary power feed',[(.028,.070,.026),(.056,.073,.045),(.059,.069,.079),(.031,.070,.090)],.0022,'rubber',g,yaw)
    print('STAGE phased array and gimbal complete',flush=True)

def antennas():
    g='07 | Antennas'
    p=empty('Antenna_System',g)
    explode_driver(p,(0,0,.320))
    GROUPS['antenna']=p
    for x,y,h in [(.184,-.089,.169),(.219,.083,.132),(.117,.084,.084)]:
        cylinder('Radio | bulkhead antenna base',(x,y,.250),.008,.012,'blackmetal',g,p,n=32)
        ring('Radio | SMA locking nut',(x,y,.256),.0082,.0045,.003,'alloy',g,p,n=6)
        cylinder('Radio | flexible strain relief',(x,y,.263),.0048,.012,'rubber',g,p,n=32)
        rod('Radio | tapered communication whip',(x,y,.269),(x,y,.269+h),.00175,'blackmetal',g,p,r2=.00065,n=24)
        cylinder('Radio | sealed antenna tip',(x,y,.269+h),.0011,.003,'rubber',g,p,n=20)
        for z in [.276,.282]:
            ring('Radio | antenna ferrule',(x,y,z),.0023,.0015,.001,'steel',g,p,n=24)
    cylinder('GNSS | mounting puck',(.213,-.015,.255),.019,.012,'blackmetal',g,p,n=64)
    cylinder('GNSS_Antenna',(.213,-.015,.266),.017,.014,'ceramic',g,p,n=64,bevel_width=.003)
    ring('GNSS | environmental seal',(.213,-.015,.259),.0178,.016,.0015,'gasket',g,p,n=64)
    text('GNSS | roof legend','GNSS',(.200,-.018,.2735),.0045,'blackmetal',g,p,font='mono')
    for x,y in [(.184,-.089),(.219,.083)]:
        line('Radio | exposed shielded coax',[(x,y,.254),(x-.007,y*.84,.247),
             (x-.032,y*.81,.246)],.0016,'rubber',g,p)
        box('Radio | coax retention clip',(x-.020,y*.82,.247),(.006,.009,.003),'alloy',g,p,.0006)
    print('STAGE antennas complete',flush=True)

def uv_and_microtexture():
    import numpy as np
    # Shared packed tangent-space microfinish is supported by glTF as well as Cycles.
    rng=np.random.default_rng(62)
    noise=rng.random((256,256))
    for _ in range(2):
        noise=(noise+np.roll(noise,1,0)+np.roll(noise,-1,0)+np.roll(noise,1,1)+np.roll(noise,-1,1))/5
    dx=np.roll(noise,1,1)-np.roll(noise,-1,1)
    dy=np.roll(noise,1,0)-np.roll(noise,-1,0)
    v=np.stack([-dx*3,-dy*3,np.ones_like(dx)],axis=-1)
    v/=np.linalg.norm(v,axis=-1,keepdims=True)
    rgba=np.concatenate([v*.5+.5,np.ones((256,256,1))],axis=-1).astype(np.float32)
    im=bpy.data.images.new('R04 | microfinish tangent normal',width=256,height=256,alpha=False)
    enum_set(im.colorspace_settings,'name','Non-Color')
    im.filepath_raw=os.path.join(OUT,'Microfinish_Normal.png')
    enum_set(im,'file_format','PNG')
    im.pixels.foreach_set(rgba.ravel())
    im.update()
    im.save(); im.pack()
    for key,st in [('rf',.20),('rubber',.22),('alloy',.065),('shell',.10),('blackmetal',.05)]:
        mat=M[key]; nodes=mat.node_tree.nodes
        bs=next(n for n in nodes if n.type=='BSDF_PRINCIPLED')
        for lk in list(bs.inputs['Normal'].links):
            mat.node_tree.links.remove(lk)
        tex=nodes.new('ShaderNodeTexImage'); tex.image=im
        norm=nodes.new('ShaderNodeNormalMap'); norm.inputs['Strength'].default_value=st
        mat.node_tree.links.new(tex.outputs['Color'],norm.inputs['Color'])
        mat.node_tree.links.new(norm.outputs['Normal'],bs.inputs['Normal'])
    seen=set()
    for ob in MODEL:
        if ob.type!='MESH' or ob.data.as_pointer() in seen:
            continue
        seen.add(ob.data.as_pointer())
        data=ob.data
        uv=data.uv_layers.new(name='Manufacturing UV')
        mins=Vector([min(v.co[j] for v in data.vertices) for j in range(3)])
        maxs=Vector([max(v.co[j] for v in data.vertices) for j in range(3)])
        span=maxs-mins
        for poly in data.polygons:
            normal=poly.normal
            k=max(range(3),key=lambda i:abs(normal[i]))
            axes=[j for j in range(3) if j!=k]
            for li in poly.loop_indices:
                co=data.vertices[data.loops[li].vertex_index].co
                uv.data[li].uv=tuple((co[j]-mins[j])/max(.001,span[j]) for j in axes)
    print('STAGE packed web compatible microfinish complete',flush=True)

def aim(ob,target):
    ob.rotation_euler=(Vector(target)-ob.location).to_track_quat('-Z','Y').to_euler()

def camera(name,pos,target,lens=62,ortho=None):
    data=bpy.data.cameras.new(name)
    ob=link(bpy.data.objects.new(name,data),'90 | Studio')
    ob.location=pos
    aim(ob,target)
    data.lens=lens
    data.clip_start=.005; data.clip_end=30
    if ortho:
        enum_set(data,'type','ORTHO'); data.ortho_scale=ortho
    return ob

def area(name,pos,target,power,size,color=(1,1,1),shape='DISK',size_y=None):
    data=bpy.data.lights.new(name,'AREA')
    data.energy=power; data.color=color
    enum_set(data,'shape',shape)
    data.size=size
    if size_y is not None:
        data.size_y=size_y
    ob=link(bpy.data.objects.new(name,data),'90 | Studio')
    ob.location=pos; aim(ob,target)
    return ob

def studio():
    g='90 | Studio'
    stage=poly_prism('Studio | precision exhibition plinth',chamfer_rect(0,0,.820,.626,.038),-.032,-.001,'stage',g,radius=.004)
    line('Studio | thin inset perimeter',[(x,y,-.0003) for x,y in chamfer_rect(0,0,.790,.596,.032)],.0006,'alloy',g,cyclic=True)
    box('Studio | dark floor',(0,0,-.036),(200,200,.004),'floor',g,radius=0)
    # Fine engraved laboratory title is placed on the near edge of the cabinet base.
    text('Studio | exhibition plate','R-04  /  RADAR AUTONOMY',(-.218,-.260,.0002),.009,'ink',g,font='mono')
    text('Studio | scale plate','600 x 400 x 450 mm  //  LABORATORY PROTOTYPE',(-.218,-.277,.0002),.0049,'ink',g,font='mono')
    SC.world=bpy.data.worlds.new('Studio | midnight ambient')
    SC.world.use_nodes=True
    bg=next(n for n in SC.world.node_tree.nodes if n.type=='BACKGROUND')
    bg.inputs['Color'].default_value=(.12,.17,.23,1)
    bg.inputs['Strength'].default_value=.22
    area('Key | large neutral softbox',(-.55,-.65,1.10),(0,0,.18),16,.70,(.93,.96,1.0))
    area('Fill | warm neutral card',(-.70,.65,.65),(0,0,.22),8,.65,(1.0,.93,.84))
    area('Rim | overhead strip',(.43,.35,1.0),(-.04,0,.24),22,.54,(.68,.84,1.0),'RECTANGLE',.22)
    area('Port | mechanical edge',(.35,-.70,.47),(0,0,.13),7,.46,(.53,.72,1.0),'RECTANGLE',.18)
    area('Top | controlled reflection',(.10,0,1.4),(0,0,.25),10,.65,(1.0,1.0,1.0))
    area('Low | suspension fill',(-.46,-.50,.21),(-.10,0,.085),3.2,.32,(.79,.87,1.0))
    GROUPS['hero_cam']=camera('Camera_Hero',(-1.10,-1.06,.80),(0,0,.214),62)
    GROUPS['exploded_cam']=camera('Camera_Exploded',(-1.17,-1.36,1.18),(0,0,.445),58,1.12)
    GROUPS['radar_cam']=camera('Camera_Radar_Detail',(-.50,-.51,.57),(-.065,0,.325),78)
    GROUPS['ortho_front']=camera('Camera_Engineering_Front',(-2,0,.225),(0,0,.225),ortho=.73)
    GROUPS['ortho_side']=camera('Camera_Engineering_Side',(0,-2,.225),(0,0,.225),ortho=.73)
    SC.camera=GROUPS['hero_cam']
    try:
        SC.render.engine='CYCLES'
    except TypeError:
        pass
    SC.cycles.samples=96
    SC.cycles.use_denoising=True
    SC.cycles.max_bounces=8
    SC.cycles.diffuse_bounces=3
    SC.cycles.glossy_bounces=4
    SC.cycles.use_adaptive_sampling=True
    SC.cycles.adaptive_threshold=.025
    try:
        prefs=bpy.context.preferences.addons['cycles'].preferences
        enum_set(prefs,'compute_device_type','OPTIX')
        prefs.get_devices()
        for d in prefs.devices:
            d.use=d.type=='OPTIX'
        enum_set(SC.cycles,'device','GPU')
    except Exception as exc:
        print('GPU fallback:',exc,flush=True)
    try:
        SC.view_settings.view_transform='AgX'
    except TypeError:
        pass
    enum_set(SC.view_settings,'look','AgX - Medium High Contrast')
    SC.view_settings.exposure=0
    SC.render.resolution_x=1800; SC.render.resolution_y=1440; SC.render.resolution_percentage=100
    enum_set(SC.render.image_settings,'file_format','PNG')
    enum_set(SC.render.image_settings,'color_mode','RGBA')
    enum_set(SC.render.image_settings,'color_depth','8')
    SC.render.film_transparent=False
    # Opening the .blend displays the composed hero camera immediately.
    for screen in bpy.data.screens:
        for ar in screen.areas:
            if ar.type=='VIEW_3D':
                space=ar.spaces.active
                space.region_3d.view_perspective='CAMERA'
                enum_set(space.shading,'type','MATERIAL')
                space.overlay.show_overlays=False
    print('STAGE studio and turntable ready',flush=True)

def measured_bounds():
    bpy.context.view_layer.update()
    deps=bpy.context.evaluated_depsgraph_get()
    coords=[]
    for ob in MODEL:
        if ob.type not in ['MESH','CURVE','FONT']:
            continue
        ev=ob.evaluated_get(deps)
        data=ev.to_mesh()
        if data:
            coords.extend(ev.matrix_world@v.co for v in data.vertices)
            ev.to_mesh_clear()
    low=[min(v[i] for v in coords) for i in range(3)]
    high=[max(v[i] for v in coords) for i in range(3)]
    return {'min_m':low,'max_m':high,'dimensions_mm':[(high[i]-low[i])*1000 for i in range(3)]}

def export_web():
    # Merge only static surfaces sharing a material and the same parent assembly.
    # The editable .blend remains fully modular; this export has far fewer draw calls.
    bpy.context.view_layer.update()
    deps=bpy.context.evaluated_depsgraph_get()
    exported=bpy.data.scenes.new('R04 | glTF export workspace')
    original_names={ob:ob.name for ob in MODEL}
    temporarily_renamed={}
    for ob in MODEL:
        if ob.type=='EMPTY' or ob.name=='Radar_Panel':
            temporarily_renamed[ob]=ob.name
            ob.name='__EDITABLE__'+ob.name
    originals=[ob for ob in MODEL if ob.type=='EMPTY']
    copied={}
    for ob in originals:
        new=bpy.data.objects.new(original_names[ob],None)
        exported.collection.objects.link(new)
        copied[ob]=new
        for key in ob.keys():
            if key!='_RNA_UI':
                new[key]=ob[key]
    for ob,new in copied.items():
        if ob.parent in copied:
            new.parent=copied[ob.parent]
        new.matrix_local=ob.matrix_local.copy()
    batches={}
    for ob in MODEL:
        if ob.type not in ('MESH','CURVE','FONT'):
            continue
        ev=ob.evaluated_get(deps); data=ev.to_mesh(preserve_all_data_layers=True,depsgraph=deps)
        if not data or not len(data.polygons):
            ev.to_mesh_clear(); continue
        parent=ob.parent
        while parent is not None and parent not in copied:
            parent=parent.parent
        mat=data.materials[0] if len(data.materials) else None
        key=(parent,mat,'Radar_Panel' if original_names[ob]=='Radar_Panel' else '')
        batch=batches.setdefault(key,{'verts':[],'faces':[],'uv':[],'smooth':[]})
        transform=parent.matrix_world.inverted()@ev.matrix_world if parent else ev.matrix_world
        offset=len(batch['verts'])
        batch['verts'].extend(tuple(transform@v.co) for v in data.vertices)
        active_uv=data.uv_layers.active
        for poly in data.polygons:
            batch['faces'].append(tuple(offset+i for i in poly.vertices))
            batch['smooth'].append(poly.use_smooth)
            for li in poly.loop_indices:
                batch['uv'].append(tuple(active_uv.data[li].uv) if active_uv else (0,0))
        ev.to_mesh_clear()
    for (parent,mat,explicit),batch in batches.items():
        name=explicit if explicit else f'{original_names[parent] if parent else "R04"} | {mat.name if mat else "surface"}'
        data=bpy.data.meshes.new(name)
        data.from_pydata(batch['verts'],[],batch['faces']); data.update()
        if mat:
            data.materials.append(mat)
        for poly,smooth in zip(data.polygons,batch['smooth']):
            poly.use_smooth=smooth
        uv=data.uv_layers.new(name='Manufacturing UV')
        for li,val in enumerate(batch['uv']):
            uv.data[li].uv=val
        new=bpy.data.objects.new(name,data)
        exported.collection.objects.link(new)
        new.parent=copied.get(parent)
    original_scene=bpy.context.window.scene
    bpy.context.window.scene=exported
    kwargs={'filepath':os.path.join(OUT,'R04_Radar_Rover.glb'),
            'export_animations':False,'export_cameras':False,'export_lights':False,
            'export_extras':True,'export_apply':False,'use_active_scene':True}
    props=bpy.ops.export_scene.gltf.get_rna_type().properties
    enum_values=[i.identifier for i in props['export_format'].enum_items]
    if 'GLB' in enum_values:
        kwargs['export_format']='GLB'
    bpy.ops.export_scene.gltf(**kwargs)
    if 'export_draco_mesh_compression_enable' in props:
        kwargs['filepath']=os.path.join(OUT,'R04_Radar_Rover_Web.glb')
        kwargs['export_draco_mesh_compression_enable']=True
        kwargs['export_draco_mesh_compression_level']=6
        bpy.ops.export_scene.gltf(**kwargs)
    bpy.context.window.scene=original_scene
    count=len(exported.objects)
    for ob in list(exported.objects):
        bpy.data.objects.remove(ob,do_unlink=True)
    bpy.data.scenes.remove(exported)
    for ob,name in temporarily_renamed.items():
        ob.name=name
    print('STAGE GLB export complete;',count,'web objects',flush=True)
    return count

def finish():
    # Nominal envelope includes tire tread, bolt heads and the tilted radar bezel.
    bounds=measured_bounds()
    delta=.450-bounds['max_m'][2]
    if abs(delta)<.005:
        # Shifting only the radar corrects the bevel-reduced top edge.
        fc=GROUPS['radar'].animation_data.drivers.find('location',index=2)
        fc.driver.expression=f'{delta:.9f}+e*0.455'
        GROUPS['radar'].location.z=delta
        GROUPS['radar'].update_tag()
        bounds=measured_bounds()
    print('ENVELOPE',json.dumps(bounds),flush=True)
    # Embedded guide travels with the Blender file.
    readme=bpy.data.texts.new('START_HERE | R04 laboratory rover')
    readme.write('R-04 RADAR AUTONOMY RESEARCH ROVER\n\n'
      'Units: metres, UI millimetres. Front = -X. Four wheels.\n'
      '600 x 400 x 450 mm; wheel diameter 150 mm; wheelbase 380 mm.\n\n'
      'Select R04_Controls > Object properties > Custom properties:\n'
      '  Explode: 0 = assembled, 1 = separated electronic trays and enclosure.\n'
      '  Radar_Azimuth_deg: bearing yaw.\n'
      '  Radar_Elevation_deg: elevation and tracking linear actuator.\n\n'
      'Turntable: frames 1-240, 24 fps, 10 second seamless loop.\n'
      'Frame 241 duplicates frame 1 at 360 degrees; do not render frame 241.\n'
      'Choose Camera_Hero / Camera_Radar_Detail / Camera_Exploded.\n'
      'Camera_Exploded works with Explode=1.\n\n'
      'GLB export uses a material-batched, static assembled pose.\n'
      'The studio is excluded. Rotate the root in your website viewer.\n'
      'The original blueprint contains six wheels; the requested four-wheel\n'
      'layout and 380 mm wheelbase take precedence.\n'
      'Conceptual visual prototype: no EM performance is claimed.\n')
    # Pack the provided guide; it stays hidden in renders and off the model origin.
    refpath=r'C:\Users\15077\AppData\Local\Temp\codex-clipboard-142cb945-8950-4ed1-9f55-1a260b595ca9.png'
    if os.path.exists(refpath):
        image=bpy.data.images.load(refpath); image.pack()
        ref=bpy.data.objects.new('Blueprint | supplied reference',None)
        C['99 | Blueprint'].objects.link(ref)
        enum_set(ref,'empty_display_type','IMAGE')
        ref.data=image; ref.empty_display_size=.8; ref.location=(1.2,0,.5)
        ref.hide_render=True; ref.hide_viewport=True
    bpy.context.preferences.filepaths.save_version=0
    bpy.context.view_layer.objects.active=ROOT
    for ob in bpy.context.selected_objects:
        ob.select_set(False)
    ROOT.select_set(True)
    SC.render.filepath=os.path.join(OUT,'R04_Hero.png')
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT,'R04_Radar_Rover.blend'))
    web_count=export_web()
    report={'model':'R04_Radar_Rover','blender':bpy.app.version_string,
            'assembly_objects':len(MODEL),'material_count':len(M),
            'web_objects':web_count,'bounds':bounds,'wheel_count':4,
            'wheelbase_mm':380,'animation':{'start':1,'end':240,'fps':24,'loop_seconds':10},
            'glb_bytes':os.path.getsize(os.path.join(OUT,'R04_Radar_Rover.glb')),
            'web_glb_bytes':os.path.getsize(os.path.join(OUT,'R04_Radar_Rover_Web.glb'))}
    with open(os.path.join(OUT,'Model_Report.json'),'w',encoding='utf-8') as f:
        json.dump(report,f,indent=2)
    # Initial preview is fast; final stills are rendered in a dedicated job.
    SC.cycles.samples=40
    SC.render.resolution_percentage=60
    SC.render.filepath=os.path.join(OUT,'R04_Preview.png')
    bpy.ops.render.render(write_still=True)
    print('BUILD_COMPLETE',json.dumps(report),flush=True)

if __name__=='__main__':
    init()
    chassis()
    suspension()
    wheels()
    electronics()
    enclosure()
    radar()
    antennas()
    uv_and_microtexture()
    studio()
    finish()
