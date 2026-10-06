"""Package reviewable final assets, excluding caches and build logs."""
from pathlib import Path
import zipfile, json

root=Path(__file__).resolve().parent
files=['SAR_Satellite.blend','SAR_Satellite_Exploded.blend','SAR_Satellite_Web.glb',
       'README.md','Model_Report.json','GLB_Validation.json','Reference_Blueprint.png','Original_Brief.txt',
       'index.html','exhibition.css','exhibition.js','preview_server.py',
       'build_satellite.py','export_web.py','render_presentation.py','package_delivery.py',
       'package.json','package-lock.json','validate_asset.cjs']
files += ['renders/'+x for x in ['SAR_Hero.png','SAR_Radar_Detail.png','SAR_Bus_Detail.png','SAR_Exploded.png','SAR_Web_Preview.png']]
files += ['textures/'+x for x in ['NASA_BlueMarble.jpg','PV_Cell_Metallization.png','SAR_Array_Aperture.png']]
files += ['vendor/model-viewer.min.js','vendor/model-viewer-LICENSE.txt']
destination=root/'SAR_Satellite_Delivery.zip'
with zipfile.ZipFile(destination,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=6) as z:
    for name in files:
        p=root/name
        if not p.is_file(): raise FileNotFoundError(p)
        z.write(p,'SAR_Satellite/'+name)
print(json.dumps({'package':str(destination),'bytes':destination.stat().st_size,'files':len(files)}))
