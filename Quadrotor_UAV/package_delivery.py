"""Create the delivery archive and a compact manifest, excluding logs/backups."""
from pathlib import Path
import struct, json, zipfile
folder=Path(__file__).resolve().parent

def boxes(data,start,end):
    at=start
    while at+8<=end:
        size,kind=struct.unpack_from('>I4s',data,at)
        header=8
        if size==1:
            size=struct.unpack_from('>Q',data,at+8)[0];header=16
        if size==0:size=end-at
        if size<header or at+size>end:break
        yield kind,at+header,at+size
        at+=size

def movie_info(path):
    data=path.read_bytes();info={}
    for kind,start,end in boxes(data,0,len(data)):
        if kind!=b'moov':continue
        for child,a,b in boxes(data,start,end):
            if child==b'mvhd':
                version=data[a]
                if version==0:
                    scale,duration=struct.unpack_from('>II',data,a+12)
                else:
                    scale=struct.unpack_from('>I',data,a+20)[0]
                    duration=struct.unpack_from('>Q',data,a+24)[0]
                info['duration_seconds']=round(duration/scale,3)
            elif child==b'trak':
                for item,c,d in boxes(data,a,b):
                    if item==b'tkhd':
                        w,h=struct.unpack_from('>II',data,d-8)
                        if w and h:info['resolution']=[w>>16,h>>16]
    return info

allowed={'.blend','.glb','.png','.mp4','.py','.md','.txt'}
files=sorted(p for p in folder.iterdir() if p.is_file() and p.suffix.lower() in allowed)
manifest=[]
for path in files:
    row={'file':path.name,'bytes':path.stat().st_size}
    if path.suffix=='.mp4':row.update(movie_info(path))
    if path.suffix=='.glb':
        raw=path.read_bytes();length=struct.unpack_from('<I',raw,12)[0]
        gltf=json.loads(raw[20:20+length])
        row.update(nodes=len(gltf.get('nodes',[])),meshes=len(gltf.get('meshes',[])),animations=len(gltf.get('animations',[])))
    manifest.append(row)
mp=folder/'delivery_manifest.json'
mp.write_text(json.dumps(manifest,ensure_ascii=False,indent=2),encoding='utf-8')
files.append(mp)
archive=folder/'QX450_Delivery.zip'
with zipfile.ZipFile(archive,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=6) as output:
    for path in files:output.write(path,arcname='QX450/'+path.name)
print(json.dumps({'archive':str(archive),'archive_bytes':archive.stat().st_size,'files':len(files),
                  'movies':[r for r in manifest if r['file'].endswith('.mp4')],
                  'web':[r for r in manifest if r['file'].endswith('.glb')]},ensure_ascii=False))
