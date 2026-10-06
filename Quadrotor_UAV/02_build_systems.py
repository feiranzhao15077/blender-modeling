"""Continue 01_build_structure.py in the same Python namespace."""
fc,pdb,esc=G['Flight_Controller'],G['Power_Distribution'],G['ESC_System']
comm,sensors,battery,gimbal=G['Communication_Module'],G['Front_Sensor_Module'],G['Battery_Module'],G['Camera_Gimbal']

def pcb(name,loc,size,parent):
    o=box(name+' | soldermask PCB',loc,(size[0],size[1],.0015),'PCB Soldermask','05 Electronics',parent,w=.0012)
    z=loc[2]+.00105
    for sx in [-1,1]:
        for sy in [-1,1]:
            x,y=loc[0]+sx*(size[0]/2-.0033),loc[1]+sy*(size[1]/2-.0033)
            torus(name+' | plated mount',(x,y,z),.00165,.00035,'Gold Contacts','05 Electronics',parent,n=24,m=6)
            cylinder(name+' | mounting spacer',(x,y,loc[2]-.003),.0014,.005,'Safety Orange','05 Electronics',parent,n=16)
            screw(name+' | mount screw',(x,y,z+.0004),'05 Electronics',parent,r=.0011)
    return o

pcb('Power Distribution',(0,.008,.160),(.060,.092),pdb)
pcb('Flight Controller',(0,-.011,.177),(.054,.058),fc)
pcb('AI Perception',(0,.034,.180),(.046,.027),fc)
box('Flight Controller | main processor',(0,-.014,.1795),(.016,.016,.002),'Graphite Polymer','05 Electronics',fc,w=.00065)
text('Flight Controller | processor mark','FC',(0,-.014,.1807),.005,'Marking White','05 Electronics',fc)
box('Flight Controller | IMU shield',(.016,.005,.180),(.011,.010,.003),'Silver Machined','05 Electronics',fc,w=.0005)
box('Flight Controller | barometer',(-.016,.001,.179),(.009,.007,.0025),'Graphite Polymer','05 Electronics',fc,w=.0004)
for row in [-1,1]:
    for i in range(7):
        box('Flight Controller | SMD capacitor',(row*.019,-.030+i*.005,.179),(.0025,.0016,.0011),'Titanium Fastener','05 Electronics',fc,w=.00015)
        for offset in [-.0014,.0014]:
            box('Flight Controller | solder pad',(row*.019+offset,-.030+i*.005,.1787),(.0008,.0018,.0003),'Gold Contacts','05 Electronics',fc,w=.00005)
for i in range(10):
    box('Flight Controller | I/O header',(-.0255+i*.0057,.016,.180),(.0038,.0047,.0035),'Graphite Polymer','05 Electronics',fc,w=.0003)
    cylinder('Flight Controller | gold header pin',(-.0255+i*.0057,.016,.1823),.00035,.003,'Gold Contacts','05 Electronics',fc,n=10,bev=0)
box('AI Perception | shielded compute module',(0,.034,.183),(.033,.020,.0035),'Dark Anodized','05 Electronics',fc,w=.0008)
for i in range(7):box('AI Perception | heat sink fin',(-.014+i*.0047,.034,.1855),(.0013,.019,.0035),'Silver Machined','05 Electronics',fc,w=.00015)
text('AI Perception | board label','AI / VIO',(0,.050,.181),.0031,'Marking White','05 Electronics',fc)
for sx in [-1,1]:
    for sy in [-1,1]:
        x,y=sx*.019,sy*.031
        cylinder('Power Distribution | capacitor',(x,y,.164),.0031,.006,'Dark Anodized','05 Electronics',pdb,n=24)
        cylinder('Power Distribution | capacitor top',(x,y,.1672),.0027,.0003,'Silver Machined','05 Electronics',pdb,n=24,bev=0)
for side in [-1,1]:
    for i in range(5):box('Power Distribution | gold power pad',(side*.026,-.028+i*.016,.1611),(.0055,.007,.0003),'Gold Contacts','05 Electronics',pdb,w=.0001)

for code,(mx,my) in motor_positions.items():
    sx,sy=(1 if mx>0 else -1),(1 if my>0 else -1)
    eroot=empty('ESC_'+code,'05 Electronics',parent=esc)
    x,y=sx*.049,sy*.039
    pcb('ESC_'+code,(x,y,.165),(.018,.043),eroot)
    for dy in [-.012,0,.012]:
        box('ESC_'+code+' | MOSFET',(x,y+dy,.167),(.012,.008,.0023),'Graphite Polymer','05 Electronics',eroot,w=.0005)
    for k in range(4):box('ESC_'+code+' | cooling rib',(x+(-.006+k*.004),y,.170),(.001,.035,.002),'Silver Machined','05 Electronics',eroot,w=.00015)
    for k in range(3):
        offset=(k-1)*.003
        points=[(x+offset,y+sy*.016,.167),(sx*.060+offset,sy*.076,.187),(sx*.096+offset,sy*.105,.188),(mx+offset,my,.187)]
        wire('Motor_'+code+' | phase cable '+str(k),points,.00065,'Cable Black' if k!=1 else 'Safety Orange','05 Electronics',eroot)
    wire('ESC_'+code+' | DC feed red',[(x-.002,y,.162),(sx*.033,sy*.019,.163),(sx*.023,sy*.009,.162)],.00075,'Cable Red','05 Electronics',pdb)
    wire('ESC_'+code+' | DC feed black',[(x+.002,y,.162),(sx*.032,sy*.015,.160),(sx*.023,sy*.006,.162)],.00075,'Cable Black','05 Electronics',pdb)

# A real-sized removable LiPo enclosure below the composite deck.
box('Battery | 155 x 48 x 40 mm enclosure',(0,.009,.126),(.048,.155,.040),'Silver Machined','06 Battery',battery,w=.0035)
for sy in [-1,1]:
    box('Battery | polymer end cap',(0,.009+sy*.075,.126),(.0488,.008,.039),'Graphite Polymer','06 Battery',battery,w=.002)
for y in [-.031,.047]:
    box('Battery | retaining strap top',(0,y,.147),(.052,.012,.002),'Rubber','06 Battery',battery,w=.0005)
    box('Battery | retaining strap bottom',(0,y,.105),(.052,.012,.002),'Rubber','06 Battery',battery,w=.0005)
    for sx in [-1,1]:box('Battery | strap side',(sx*.025,y,.126),(.002,.012,.040),'Rubber','06 Battery',battery,w=.0006)
    box('Battery | latch buckle',(.028,y,.133),(.007,.015,.008),'Dark Anodized','06 Battery',battery,w=.001)
    box('Battery | orange latch release',(.031,y,.133),(.002,.006,.004),'Safety Orange','06 Battery',battery,w=.0004)
box('Battery | side identification plate',(-.0247,.009,.126),(.0003,.065,.020),'Graphite Polymer','06 Battery',battery,w=.0001)
text('Battery | pack rating','6S / 5000 mAh',(-.025,.009,.129),.0040,'Marking White','06 Battery',battery,(pi/2,0,-pi/2))
text('Battery | service mark','RESEARCH PACK  01',(-.025,.009,.122),.0025,'Marking White','06 Battery',battery,(pi/2,0,-pi/2))
box('Battery | XT60 housing',(.028,.081,.138),(.013,.013,.009),'Safety Orange','06 Battery',battery,w=.0018)
for sx in [-1,1]:cylinder('Battery | XT60 contact',(.028+sx*.0034,.088,.138),.00135,.002,'Gold Contacts','06 Battery',battery,n=20,axis=(0,1,0))
wire('Battery | power loom red',[(.026,.087,.136),(.036,.095,.143),(.039,.075,.158),(.025,.051,.162)],.0011,'Cable Red','06 Battery',battery)
wire('Battery | power loom black',[(.031,.087,.136),(.042,.096,.146),(.043,.071,.159),(.029,.051,.162)],.0011,'Cable Black','06 Battery',battery)
box('Battery | slide lock rail',(0,.003,.150),(.034,.140,.0035),'Dark Anodized','06 Battery',battery,w=.001)

# Front stereo/depth optics and a separate serviceable radar-payload interface.
box('Sensors | front machined bezel',(0,-.090,.188),(.083,.006,.031),'Silver Machined','08 Sensors',sensors,w=.006)
box('Sensors | front sealed sensor panel',(0,-.0935,.188),(.076,.003,.026),'Graphite Polymer','08 Sensors',sensors,w=.004)
for sx in [-1,1]:
    x=sx*.025
    cylinder('Sensors | '+('RGB' if sx<0 else 'depth')+' barrel',(x,-.096,.188),.0092,.006,'Dark Anodized','08 Sensors',sensors,axis=(0,-1,0))
    torus('Sensors | optical bezel',(x,-.0993,.188),.0076,.0008,'Silver Machined','08 Sensors',sensors,axis=(0,-1,0),n=40,m=8)
    cylinder('Sensors | optical glass',(x,-.0997,.188),.0068,.0008,'Optical Glass','08 Sensors',sensors,n=48,axis=(0,-1,0),bev=.0001)
    cylinder('Sensors | pupil',(x,-.1002,.188),.0029,.0003,'Lens Coating','08 Sensors',sensors,n=32,axis=(0,-1,0),bev=0)
    for sz in [-1,1]:screw('Sensors | panel captive fastener',(sx*.0355,-.0955,.188+sz*.009),'08 Sensors',sensors,axis=(0,-1,0),r=.0009)
box('Sensors | depth projector housing',(0,-.0957,.188),(.015,.003,.016),'Dark Anodized','08 Sensors',sensors,w=.002)
cylinder('Sensors | depth projector window',(0,-.0974,.189),.0033,.0006,'Lens Coating','08 Sensors',sensors,n=32,axis=(0,-1,0),bev=0)
box('Sensors | status indicator',(0,-.0975,.183),(.005,.0005,.001),'Status Teal','08 Sensors',sensors,w=.0002)
box('Radar Interface | aluminium payload bracket',(0,-.073,.154),(.035,.024,.003),'Silver Machined','08 Sensors',sensors,w=.001)
for sx in [-1,1]:
    torus('Radar Interface | M3 mounting eye',(sx*.012,-.075,.156),.002,.0006,'Dark Anodized','08 Sensors',sensors,n=24,m=8)
box('Radar Interface | shielded payload connector',(0,-.085,.153),(.015,.008,.007),'Graphite Polymer','08 Sensors',sensors,w=.001)
for i in range(6):box('Radar Interface | contact',(i*.0016-.004,-.0892,.153),(.0007,.0005,.002),'Gold Contacts','08 Sensors',sensors,w=.0001)

# Top GNSS radome and rear twin communication antennas.
cylinder('GNSS | elastomer mount',(0,.027,.216),.017,.004,'Rubber','08 Sensors',comm,n=48)
cylinder('GNSS | anodized pedestal',(0,.027,.221),.017,.009,'Dark Anodized','08 Sensors',comm,n=48)
cylinder('GNSS | ceramic radome',(0,.027,.227),.0152,.0045,'Ceramic Alloy','08 Sensors',comm,n=64,bev=.0011)
torus('GNSS | peripheral seal',(0,.027,.2245),.0155,.0007,'Rubber','08 Sensors',comm,n=48,m=8)
text('GNSS | radome marking','GNSS',(0,.027,.2295),.0040,'Dark Anodized','08 Sensors',comm)
for sx in [-1,1]:
    x,y=sx*.035,.068
    cylinder('Radio | SMA bulkhead',(x,y,.207),.0034,.009,'Gold Contacts','08 Sensors',comm,n=24)
    cylinder('Radio | antenna boot',(x,y,.215),.0042,.009,'Rubber','08 Sensors',comm,n=32)
    tube('Radio | flexible stub',(x,y,.219),(x+sx*.010,y+.014,.2475),.0018,'Graphite Polymer','08 Sensors',comm,n=24)
    cylinder('Radio | antenna end cap',(x+sx*.010,y+.014,.249),.00185,.002,'Rubber','08 Sensors',comm,n=24)
    wire('Radio | coaxial lead',[(x,y,.205),(sx*.041,.059,.185),(sx*.021,.047,.177)],.0007,'Cable Black','08 Sensors',comm)
box('Radio | shielded transceiver',(0,.059,.175),(.032,.022,.006),'Silver Machined','08 Sensors',comm,w=.0011)
text('Radio | RF module mark','RF / TELEMETRY',(0,.059,.1782),.0026,'Dark Anodized','08 Sensors',comm)

# Three-axis stabilized camera: yaw motor, roll cradle, independent pitch servos.
box('Gimbal | vibration isolation deck',(0,-.041,.141),(.063,.052,.004),'Carbon Fiber','07 Gimbal',gimbal,w=.004)
for sx in [-1,1]:
    for sy in [-1,1]:
        x,y=sx*.024,-.041+sy*.017
        cylinder('Gimbal | damper core',(x,y,.145),.0037,.010,'Rubber','07 Gimbal',gimbal,n=24)
        for z in [.142,.145,.148]:torus('Gimbal | isolation bellows',(x,y,z),.0044,.0012,'Rubber','07 Gimbal',gimbal,n=24,m=8)
        screw('Gimbal | damper stud',(x,y,.151),'07 Gimbal',gimbal,r=.0012)
yaw=empty('Gimbal_Yaw','07 Gimbal',parent=gimbal)
roll=empty('Gimbal_Roll','07 Gimbal',parent=yaw)
pitch=empty('Gimbal_Pitch','07 Gimbal',parent=roll)
cylinder('Gimbal | yaw servo',(0,-.041,.131),.013,.012,'Dark Anodized','07 Gimbal',yaw,n=48)
torus('Gimbal | yaw servo machined rim',(0,-.041,.127),.0128,.0006,'Silver Machined','07 Gimbal',yaw)
box('Gimbal | crossbar',(0,-.049,.121),(.069,.015,.006),'Dark Anodized','07 Gimbal',roll,w=.002)
for sx in [-1,1]:
    box('Gimbal | fork arm',(sx*.032,-.052,.101),(.006,.018,.040),'Dark Anodized','07 Gimbal',roll,w=.003)
    cylinder('Gimbal | pitch motor',(sx*.035,-.060,.084),.011,.009,'Dark Anodized','07 Gimbal',roll,n=48,axis=(sx,0,0))
    torus('Gimbal | servo bezel',(sx*.040,-.060,.084),.0098,.00065,'Silver Machined','07 Gimbal',roll,axis=(sx,0,0),n=40,m=8)
    cylinder('Gimbal | servo cap',(sx*.0408,-.060,.084),.0067,.001,'Graphite Polymer','07 Gimbal',roll,n=32,axis=(sx,0,0))
    screw('Gimbal | pitch axis screw',(sx*.0417,-.060,.084),'07 Gimbal',roll,axis=(sx,0,0),r=.0017)
box('Camera | hard-surface optical housing',(0,-.060,.084),(.047,.034,.035),'Graphite Polymer','07 Gimbal',pitch,w=.006)
box('Camera | upper titanium bracket',(0,-.059,.104),(.036,.026,.005),'Dark Anodized','07 Gimbal',pitch,w=.002)
for sx in [-1,1]:
    for z in [.076,.091]:screw('Camera | shell screw',(sx*.021,-.078,z),'07 Gimbal',pitch,axis=(0,-1,0),r=.0011)
for y,r,d,mat in [(-.080,.018,.012,'Dark Anodized'),(-.087,.0185,.006,'Silver Machined'),(-.091,.0174,.007,'Dark Anodized')]:
    cylinder('Camera | lens barrel '+str(y),(0,y,.084),r,d,mat,'07 Gimbal',pitch,n=64,axis=(0,-1,0),bev=.00045)
for y,r in [(-.091,.0175),(-.094,.0172),(-.095,.0153)]:
    torus('Camera | optical focus ring',(0,y,.084),r,.00075,'Titanium Fastener','07 Gimbal',pitch,axis=(0,-1,0),n=64,m=8)
cylinder('Camera | front multi-coated lens',(0,-.0960,.084),.0148,.0012,'Optical Glass','07 Gimbal',pitch,n=64,axis=(0,-1,0),bev=.0001)
torus('Camera | coated internal lens ring',(0,-.0967,.084),.0102,.00065,'Lens Coating','07 Gimbal',pitch,axis=(0,-1,0),n=56,m=8)
cylinder('Camera | inner optical pupil',(0,-.0968,.084),.0078,.0003,'Lens Coating','07 Gimbal',pitch,n=48,axis=(0,-1,0),bev=0)
for k in range(9):box('Camera | rear cooling fin',(-.018+k*.0045,-.043,.084),(.001,.003,.022),'Dark Anodized','07 Gimbal',pitch,w=.0002)
wire('Gimbal | flex service loop',[(.024,-.040,.137),(.041,-.027,.116),(.044,-.038,.095),(.028,-.045,.084)],.001,'Safety Orange','07 Gimbal',gimbal)
wire('Gimbal | sensor harness',[(-.017,-.030,.139),(-.029,-.032,.152),(-.023,-.007,.173)],.0011,'Cable Black','07 Gimbal',gimbal)
SC['uav_build_stage']='2 / all systems complete'
for area in bpy.context.screen.areas:
    if area.type=='VIEW_3D':
        enum_set(area.spaces.active.shading,'type','SOLID')
        enum_set(area.spaces.active.shading,'color_type','MATERIAL')
        area.spaces.active.overlay.show_overlays=False
print(json.dumps({'stage':2,'model_objects':len(MODEL),'meshes':sum(o.type=='MESH' for o in MODEL),'groups':list(G)}))
