"""Remove zero-area indexed triangles without changing visible geometry or normals."""
import struct, json, numpy as np

def clean(path):
    raw=open(path,'rb').read()
    n=struct.unpack_from('<I',raw,12)[0]
    j=json.loads(raw[20:20+n]); blob=raw[28+n:]
    dtypes={5126:np.float32,5125:np.uint32,5123:np.uint16,5121:np.uint8}
    def array(ai):
        a=j['accessors'][ai]; v=j['bufferViews'][a['bufferView']]
        dim={'VEC3':3,'VEC2':2,'SCALAR':1}[a['type']]; dt=dtypes[a['componentType']]
        return np.ndarray((a['count'],dim),dtype=dt,buffer=blob,
              offset=v.get('byteOffset',0)+a.get('byteOffset',0),
              strides=(v.get('byteStride',dim*np.dtype(dt).itemsize),np.dtype(dt).itemsize)).copy()
    replacements={}; removed=0
    for mesh in j['meshes']:
        for p in mesh['primitives']:
            pos=array(p['attributes']['POSITION']); idx=array(p['indices']).reshape(-1,3)
            verts=pos[idx]
            valid=np.linalg.norm(np.cross(verts[:,1]-verts[:,0],verts[:,2]-verts[:,0]),axis=1)>1e-15
            count=int((~valid).sum()); removed+=count
            if count:
                a=j['accessors'][p['indices']]; flat=idx[valid].reshape(-1)
                a['count']=len(flat)
                if 'min' in a: a['min']=[int(flat.min())]
                if 'max' in a: a['max']=[int(flat.max())]
                assert a.get('byteOffset',0)==0
                replacements[a['bufferView']]=flat.tobytes()
    out=bytearray()
    for vi,view in enumerate(j['bufferViews']):
        part=replacements.get(vi,blob[view.get('byteOffset',0):view.get('byteOffset',0)+view['byteLength']])
        while len(out)%4: out.append(0)
        view['byteOffset']=len(out); view['byteLength']=len(part); out.extend(part)
    while len(out)%4: out.append(0)
    j['buffers'][0]['byteLength']=len(out)
    js=json.dumps(j,separators=(',',':'),ensure_ascii=False).encode('utf-8')
    js+=b' '*((-len(js))%4)
    result=struct.pack('<III',0x46546c67,2,28+len(js)+len(out))+struct.pack('<II',len(js),0x4e4f534a)+js+struct.pack('<II',len(out),0x004e4942)+out
    with open(path,'wb') as f:f.write(result)
    return removed

if __name__=='__main__':
    import os
    pack=r'E:\blender建模\Radar_Car_Web_3D_Pack'
    r={name:clean(os.path.join(pack,name)) for name in ['radar-car.glb','radar-car-lite.glb']}
    with open(r'E:\blender建模\Radar_Car_Web_Work\geometry-cleanup.json','w') as f:json.dump(r,f)
    print(r)
