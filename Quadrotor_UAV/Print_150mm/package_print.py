from pathlib import Path
import json,zipfile
folder=Path(__file__).resolve().parent
rendered=folder/'QX150_Assembly_Guide0001.png'
if rendered.exists():rendered.replace(folder/'QX150_Assembly_Guide.png')
files=list(sorted((folder/'STL').glob('*.stl')))
files += [folder/name for name in ['QX150_Print_Model.blend','QX150_Assembled.png',
 'QX150_Assembly_Guide.png','QX150_Print_Layout.png','QX150_Fit_Test.png',
 '开始打印与装配说明.md','print_manifest.json','build_print_model.py',
 'export_and_stage.py','prepare_print.py']]
missing=[str(p) for p in files if not p.is_file()]
if missing:raise FileNotFoundError(missing)
archive=folder/'QX150_Print_Pack.zip'
with zipfile.ZipFile(archive,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=6) as z:
    for file in files:z.write(file,arcname=str(Path('QX150_Print_150mm')/file.relative_to(folder)))
data=json.loads((folder/'print_manifest.json').read_text(encoding='utf-8'))
print(json.dumps({'archive':str(archive),'archive_bytes':archive.stat().st_size,
 'files':len(files),'size_mm':data['assembled_dimensions_mm'],
 'model_pieces':data['physical_model_pieces'],'layout_mm':data['layout_xy_mm'],
 'all_individual_parts_manifold':all(p['manifold'] and p['connected_solids']==1 and p['degenerate_faces']==0 for p in data['parts'])}))
