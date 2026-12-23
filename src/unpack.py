# data/scene.* -> work/s1.scene (about 1 GB)
import numpy as np, cv2, lzma, struct, os, pickle, sys, shutil
R=os.path.dirname(os.path.dirname(os.path.abspath(__file__))); f32=np.float32
def mips(a,lin):
    m=[np.ascontiguousarray(a)]
    while min(m[-1].shape[:2])>1:
        q=m[-1]; H,W=max(q.shape[0]//2,1),max(q.shape[1]//2,1); x=q.astype(f32)/255
        if not lin: x[...,:3]=x[...,:3]**2.2
        x=cv2.resize(x,(W,H),interpolation=cv2.INTER_AREA).reshape(H,W,4)
        if not lin: x[...,:3]=np.clip(x[...,:3],0,1)**(1/2.2)
        m.append(np.uint8(np.clip(x*255+.5,0,255)))
    return np.concatenate([x.reshape(-1,4) for x in m])
def main():
    W=os.path.join(R,'work'); os.makedirs(W,exist_ok=True); out=W+'/s1.scene'; fs=sorted(f for f in os.listdir(R+'/data') if f.startswith('scene.') and f!='scene.idx'); tag=str([(f,os.path.getsize(R+'/data/'+f)) for f in fs])
    shutil.copy(R+'/data/scene.idx',out+'.idx')
    if os.path.exists(out) and os.path.exists(out+'.tag') and open(out+'.tag').read()==tag: return
    d=b''.join(open(R+'/data/'+f,'rb').read() for f in fs); n,=struct.unpack('q',d[:8]); J=pickle.loads(d[8:8+n]); p=8+n; hd=np.frombuffer(J['hd'],np.int32); ew,eh,pw,ph=[int(x) for x in hd[6:10]]; pad=lambda b:b+b'\0'*(-len(b)%16)
    with open(out+'.part','wb') as f:
        H=[];off=0
        for w,h,nl,lin,a,b in J['meta']: H+=[off,w,h,nl,lin]; off+=sum(max(w>>k,1)*max(h>>k,1) for k in range(nl))
        f.write(J['hd']); f.write(pad(np.array(H,np.int32).tobytes())); t=0
        for w,h,nl,lin,a,b in J['meta']:
            im=cv2.cvtColor(cv2.imdecode(np.frombuffer(d[p:p+a],np.uint8),1),cv2.COLOR_BGR2RGB); p+=a; al=np.full((h,w),255,np.uint8) if not b else cv2.imdecode(np.frombuffer(d[p:p+b],np.uint8),0); p+=b; m=mips(np.dstack([im,al]),lin); f.write(m.tobytes()); t+=m.nbytes
        assert t==int(hd[2])*4,(t,int(hd[2])*4); f.write(b'\0'*(-t%16)); f.write(pad(J['mat']))
        def un(x): v=np.frombuffer(x,np.uint8); k=len(v)//2; return np.stack([v[:k],v[k:]],1).tobytes()
        s=lzma.decompress(d[p:p+J['sky']]); p+=J['sky']; k=ew*eh*3*2
        for q in(s[:k],s[k:]): f.write(pad(np.frombuffer(un(q),np.float16).astype(f32).tobytes()))
        g=np.frombuffer(lzma.decompress(d[p:p+J['geo']]),np.uint8); k=J['rest']//4*4; f.write(np.ascontiguousarray(g[:k].reshape(4,-1).T).tobytes()); f.write(g[k:].tobytes())
    os.replace(out+'.part',out); open(out+'.tag','w').write(tag); print('scene ready, %.0f MB'%(os.path.getsize(out)/1e6),flush=True)
if __name__=='__main__': main()
