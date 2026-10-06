"""Final material finishing. Run with load_qx.py helpers loaded."""
for key,metal,rough,coat in [('Carbon Fiber',.20,.46,.16),('Carbon Propeller',.28,.34,.24)]:
    bs=next(n for n in M[key].node_tree.nodes if n.type=='BSDF_PRINCIPLED')
    for ident,value in [('Metallic',metal),('Roughness',rough),('Coat Weight',coat)]:socket(bs.inputs,ident).default_value=value
bs=next(n for n in M['Studio Floor'].node_tree.nodes if n.type=='BSDF_PRINCIPLED')
socket(bs.inputs,'Base Color').default_value=(.0025,.0045,.0065,1)
socket(bs.inputs,'Metallic').default_value=.08
socket(bs.inputs,'Roughness').default_value=.55
bs=next(n for n in M['Optical Glass'].node_tree.nodes if n.type=='BSDF_PRINCIPLED')
socket(bs.inputs,'Base Color').default_value=(.0015,.009,.013,1)
socket(bs.inputs,'Metallic').default_value=.18
socket(bs.inputs,'Roughness').default_value=.065
bs=next(n for n in M['Lens Coating'].node_tree.nodes if n.type=='BSDF_PRINCIPLED')
socket(bs.inputs,'Base Color').default_value=(.004,.019,.017,1)
socket(bs.inputs,'Metallic').default_value=.35
socket(bs.inputs,'Roughness').default_value=.09
for o in SC.objects:
    if 'inner optical pupil' in o.name or o.name.startswith('Sensors | pupil'):
        o.data.materials.clear();o.data.materials.append(M['Cable Black'])
SC.frame_set(1);SC.camera=bpy.data.objects['Camera_Hero']
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT,'QX450_Research_UAV.blend'),compress=True,check_existing=False)
print('QX final source saved')
