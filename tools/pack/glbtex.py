import json,struct,numpy as np,cv2,sys
def read(fn):
    b=open(fn,'rb').read(); n=struct.unpack('<I',b[12:16])[0]; j=json.loads(b[20:20+n]); o=20+n; m=struct.unpack('<I',b[o:o+4])[0]; bin=b[o+8:o+8+m]; im=[]
    for i in j.get('images',[]):
        v=j['bufferViews'][i['bufferView']]; s=v.get('byteOffset',0); im.append(cv2.imdecode(np.frombuffer(bin[s:s+v['byteLength']],np.uint8),-1))
    def ti(t):
        if t is None: return None
        x=j['textures'][t['index']]; k=x.get('source'); e=x.get('extensions',{}); 
        for q in e.values(): k=q.get('source',k)
        return k
    M={}
    for q_,m in enumerate(j['materials']):
        m.setdefault('name','Material_%d'%q_)
        p=m.get('pbrMetallicRoughness',{}); M[m['name']]=dict(base=ti(p.get('baseColorTexture')),mr=ti(p.get('metallicRoughnessTexture')),nor=ti(m.get('normalTexture')),bf=p.get('baseColorFactor',[1,1,1,1]),mf=p.get('metallicFactor',1),rf=p.get('roughnessFactor',1),ns=(m.get('normalTexture') or {}).get('scale',1),tt=((p.get('baseColorTexture') or {}).get('extensions') or {}).get('KHR_texture_transform'),nt=((m.get('normalTexture') or {}).get('extensions') or {}).get('KHR_texture_transform'),emi=m.get('emissiveFactor'),alpha=m.get('alphaMode'))
    return M,im
if __name__=='__main__':
    M,im=read(sys.argv[1])
    for k,v in M.items():
        if any(v[q] is not None for q in('base','mr','nor')): print(k,{a:b for a,b in v.items() if b is not None})
    print([i.shape for i in im])
