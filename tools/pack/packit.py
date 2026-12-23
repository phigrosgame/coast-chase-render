# s1.scene -> small files for the repository: textures as JPEG (alpha apart), the rest as compressed half floats
import numpy as np, cv2, lzma, sys, struct, os, pickle
src,out=sys.argv[1:3]; b=np.memmap(src,np.uint8,'r'); hd=np.frombuffer(b[:128].tobytes(),np.int32).copy(); nT,nTx,nM,nMe,nI,ew,eh,pw,ph=hd[1:10]; p=128
def take(n):
    global p; q=b[p:p+n]; p+=(n+15)//16*16; return q
th=np.frombuffer(take(nT*20).tobytes(),np.int32).reshape(-1,5); tx=take(int(nTx)*4).reshape(-1,4); mat=take(int(nM)*160).tobytes(); lo=np.frombuffer(take(int(ew)*int(eh)*12).tobytes(),np.float32); hi=np.frombuffer(take(int(pw)*int(ph)*12).tobytes(),np.float32); rest=b[p:].tobytes()
F=[]; meta=[]; tot=0
SHARP=set(int(x) for x in hd[14:18])                 # lettering and road paint keep every pixel
for i,(off,w,h,nl,lin) in enumerate(th):
    a=tx[off:off+w*h].reshape(h,w,4); rgb=cv2.cvtColor(a[...,:3],cv2.COLOR_RGB2BGR); al=a[...,3]
    if i in SHARP: e=cv2.imencode('.png',rgb,[cv2.IMWRITE_PNG_COMPRESSION,7])[1].tobytes()
    else: e=cv2.imencode('.jpg',rgb,[cv2.IMWRITE_JPEG_QUALITY,95 if lin else 94,cv2.IMWRITE_JPEG_SAMPLING_FACTOR,0x111111])[1].tobytes()
    ea=b'' if al.min()==255 else cv2.imencode('.png' if i in SHARP or al.max()-al.min()>200 and w<2000 else '.jpg',al,[cv2.IMWRITE_JPEG_QUALITY,95])[1].tobytes(); meta.append((int(w),int(h),int(nl),int(lin),len(e),len(ea))); F+=[e,ea]; tot+=len(e)+len(ea)
print('textures %.0f MB'%(tot/1e6)); half=lambda x:np.minimum(x,60000).astype(np.float16)
def planes(x): v=np.frombuffer(x.tobytes(),np.uint8).reshape(-1,2); return v[:,0].tobytes()+v[:,1].tobytes()
R=np.frombuffer(rest,np.uint8); R=R[:len(R)//4*4].reshape(-1,4).T.tobytes()+rest[len(rest)//4*4:]                 # bytes of the same weight together pack better
sky=lzma.compress(planes(half(lo))+planes(half(hi)),preset=2); geo=lzma.compress(R,preset=3); print('sky %.0f MB geometry %.0f MB'%(len(sky)/1e6,len(geo)/1e6))
blob=pickle.dumps(dict(hd=hd.tobytes(),meta=meta,mat=mat,sky=len(sky),geo=len(geo),rest=len(rest)))
data=struct.pack('q',len(blob))+blob+b''.join(F)+sky+geo; n=90*10**6
for f in os.listdir(out):
    if f.startswith('scene.') and f[6:].isdigit(): os.remove(out+'/'+f)
for i in range(0,len(data),n): open(out+'/scene.%02d'%(i//n),'wb').write(data[i:i+n])
print('total %.0f MB'%(len(data)/1e6))
