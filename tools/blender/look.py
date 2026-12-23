import OpenEXR,numpy as np,cv2,sys
f=OpenEXR.File(sys.argv[1]); P=f.parts; ch={}
for p in P:
    for n,c in p.channels.items(): ch[(p.name()+'.' if len(P)>1 else '')+n]=c.pixels
if len(sys.argv)>3: print({k:v.shape for k,v in ch.items()})
k=next(k for k in ch if 'Combined' in k or k in('RGB','RGBA')); a=ch[k]
if a.ndim==2: b=k.rsplit('.',1)[0]; a=np.stack([ch[b+'.'+c] for c in 'RGB'],-1)
a=a[...,:3].astype(np.float32); ex=float(sys.argv[2]) if len(sys.argv)>2 else 1.0
x=a*ex; x=(x*(2.51*x+.03))/(x*(2.43*x+.59)+.14); x=np.clip(x,0,1)**(1/2.2); cv2.imwrite(sys.argv[1][:-4]+'.png',(x[...,::-1]*255).astype(np.uint8)); print(a.mean(),np.percentile(a,[1,50,99]))
