# finishing: haze, spray, drops, sparks, dust, fire, glow and film response over a linear picture
import numpy as np, cv2, ctypes as ct, os, threading, time
f32=np.float32; R=os.path.dirname(os.path.dirname(os.path.abspath(__file__))); NTH=int(os.environ.get('NTH',os.cpu_count() or 2)); cv2.setNumThreads(NTH)
import platform; BIN=R+('/bin-arm64' if platform.machine() in('aarch64','arm64') else '/bin'); A_=ct.CDLL(BIN+'/air.so'); X=ct.CDLL(BIN+'/fx.so'); P=lambda a:a.ctypes.data_as(ct.c_void_p)
class Car(ct.Structure): _fields_=[(k,ct.c_float) for k in('x','y','z','yaw','amt','seed','adv','kap')]
class Lamp(ct.Structure): _fields_=[('p',ct.c_float*3),('d',ct.c_float*3),('c',ct.c_float*3),('w',ct.c_float)]
class Air(ct.Structure): _fields_=[('W',ct.c_int),('H',ct.c_int),('nc',ct.c_int),('nl',ct.c_int),('cam',ct.c_float*12),('tx',ct.c_float),('ty',ct.c_float),('haze',ct.c_float),('hh',ct.c_float),('seed',ct.c_float),('far',ct.c_float),('amb',ct.c_float*3),('sun',ct.c_float*3),('eta',ct.c_float),('beam',ct.c_float),('hz',ct.c_float*3)]
def rgbd(fn,W,H,tan):
    a=np.fromfile(fn,np.float16).reshape(H,W,4).astype(f32); sx=(2*(np.arange(W)+.5)/W-1)*W/H*tan; sy=(1-2*(np.arange(H)+.5)/H)*tan; l=np.sqrt(1+sx[None]**2+sy[:,None]**2).astype(f32); i=a[...,3]/64*l; return np.ascontiguousarray(np.nan_to_num(a[...,:3])),(1/np.maximum(i,1e-10)).astype(f32)
def noise3(n=128):
    fn=R+'/work/noise.npy'
    if os.path.exists(fn): return np.load(fn)
    r=np.random.default_rng(2); a=np.zeros((n,n,n),f32); w=1.
    for k in(4,8,16,32,64):
        g=r.standard_normal((n,n,n)).astype(f32); F=np.fft.fftn(g); q=np.fft.fftfreq(n)*n; K=np.sqrt(q[:,None,None]**2+q[None,:,None]**2+q[None,None,:]**2); F*=np.exp(-((K-k)/(k*.45))**2); b=np.fft.ifftn(F).real.astype(f32); a+=w*b/b.std(); w*=.62
    a=(a-a.mean())/a.std(); a=np.clip(.5+a*.17,0,1).astype(f32); os.makedirs(R+'/work',exist_ok=True); np.save(fn,a); return a
_c={}
def const():
    if not _c: q=np.load(R+'/data/sky.npz'); _c.update(E=np.ascontiguousarray(q['E'],f32),Et=np.ascontiguousarray(q['Et'],f32),amb=q['amb'].astype(f32),N=noise3(),puff=np.ascontiguousarray(noise3()[::8,:,:].reshape(-1)[:65536].reshape(256,256),f32))
    return _c
def par(f,n):
    q=iter(range(n)); lk=threading.Lock()
    def w():
        while 1:
            with lk: k=next(q,None)
            if k is None: return
            f(k)
    t=[threading.Thread(target=w) for _ in range(NTH)]; [x.start() for x in t]; [x.join() for x in t]
def blur(a,s): return cv2.GaussianBlur(a,(0,0),s)
def over(img,V,T,z):
    # smooth the marched mist without crossing depth edges, then lay it over the picture
    if T.min()>.9995 and V.max()<1e-4: return img
    iz=1/np.minimum(z,1e4); a=np.dstack([V,1-T]); H,W=z.shape; n=8; out=np.empty_like(a); pd=2; ap=cv2.copyMakeBorder(a,pd,pd,pd,pd,cv2.BORDER_REPLICATE); ip=cv2.copyMakeBorder(iz,pd,pd,pd,pd,cv2.BORDER_REPLICATE); nb=NTH*2
    def job(b):
        y0,y1=b*H//nb,(b+1)*H//nb; c=iz[y0:y1]; k0=1/(c*.12+.002); acc=a[y0:y1].copy(); w=np.ones_like(c)
        for dy in range(-2,3):
            for dx in range(-2,3):
                if dx==0 and dy==0: continue
                s=(slice(y0+pd+dy,y1+pd+dy),slice(pd+dx,pd+dx+W)); k=np.exp(-(dx*dx+dy*dy)/5.-np.minimum(((ip[s]-c)*k0)**2,30)).astype(f32); acc+=ap[s]*k[...,None]; w+=k
        out[y0:y1]=acc/w[...,None]
    par(job,nb); return np.ascontiguousarray(img*(1-out[...,3:])+out[...,:3],f32)
def drops(J,o,E):
    S=[]; r=np.random.default_rng(11); t0=J['time']; st=J['step']
    for c,am in zip(J['cars'],o.get('dropamt',[.5]*8)):
        am=am*min(c[4]*4,1); n=int(6000*am); rr=np.random.default_rng(int(c[5]*1000)+7)
        if n<1: continue
        k=rr.integers(0,6,n); wx=np.array([-.83,.83,-.83,.83,-1.0,1.0])[k]; ax=np.where(k<4,1.36,-1.39); el=np.abs(rr.normal(.10,.16,n)); v=rr.uniform(4,13,n); life=rr.uniform(.12,.42,n); ph=(rr.random(n)+t0/life)%1; t=ph**1.2*life; d=v*np.cos(el)*t; h=np.maximum(.03+v*np.sin(el)*t-4.9*t*t,.02+.05*rr.random(n)); x=wx+rr.normal(0,1,n)*(.07+.10*d)+np.sign(wx)*(k>=4)*.35*d; y=ax+.12+d*1.5; w=.0006+.0022*rr.random(n)**5
        x=x+.5*c[7]*np.maximum(y,0)**2; cs,sn=np.cos(c[3]),np.sin(c[3]); px=c[0]+x*cs-y*sn; py=c[1]+x*sn+y*cs; pz=c[2]+h; f=st*rr.uniform(.06,.42,n); lum=(E[13:16].mean((0,1))*.9+np.array([.25,.22,.2]))[None]*(rr.uniform(.3,1.3,n)*np.exp(-h*2.2)*np.exp(-d*.25))[:,None]*o.get('dropl',.42); jx=f*rr.normal(0,.05,n); jz=f*rr.normal(.05,.06,n)
        S.append(np.stack([px+f/2*sn,py-f/2*cs,pz,px-f/2*sn+jx,py+f/2*cs,pz+jz,lum[:,0],lum[:,1],lum[:,2],w],1))
    return S
def finish(img,z,J,o,fire=None):
    H,W=z.shape; C=const(); E,Et,N=C['E'],C['Et'],C['N']; img=np.ascontiguousarray(img,f32); cam=np.array(J['cam'],f32).ravel(); c0=np.ascontiguousarray(J.get('cam0',J['cam']),f32).ravel(); c1=np.ascontiguousarray(J.get('cam1',J['cam']),f32).ravel(); tan=J['tan']
    if fire is not None: img=fire(img,z,J,o,C)
    nc=len(J['cars']); cars=(Car*max(nc,1))(*[Car(*[float(v) for v in c]) for c in J['cars']]); L=[Lamp((ct.c_float*3)(*q[:3]),(ct.c_float*3)(*q[3:6]),(ct.c_float*3)(*q[6:9]),q[9]) for q in J['lamps']]; lamps=(Lamp*max(len(L),1))(*L); a=Air(W,H,nc,len(L),(ct.c_float*12)(*cam),tan*W/H,tan,o.get('haze',.0007),o.get('hh',28.),(.37+J['fr']*.618034)%1,3500.,(ct.c_float*3)(*C['amb']),(ct.c_float*3)(o.get('fwd',.34),o.get('amb',.34),0),o.get('eta',1.05),o.get('beam',.0025),(ct.c_float*3)(*o.get('hz',(1.,1.,1.))))
    T=np.ones((H,W),f32); V=np.zeros((H,W,3),f32); par(lambda k:A_.march(ct.byref(a),k*8,min(k*8+8,H),P(z),P(img),P(E),P(Et),P(N),cars,lamps,P(T),P(V),o.get('steps',110)),(H+7)//8); img=over(img,V,T,z)
    iz=np.ascontiguousarray(1/np.minimum(z,1e8),f32)
    if len(J.get('puffs',())):                       # dust and smoke puffs: optical depth and light, far ones first
        q=np.ascontiguousarray(J['puffs'],f32); tau=np.zeros((H,W),f32); rgb=np.zeros((H,W,3),f32); X.puffs(W,H,P(iz),P(c0),P(c1),ct.c_float(tan),len(q),P(q),12,P(C['puff']),P(tau),P(rgb),ct.c_float(1.2)); k=1-np.exp(-tau); img=np.ascontiguousarray(img*(1-k)[...,None]+rgb*(k/np.maximum(tau,1e-6))[...,None],f32)
    S=drops(J,o,E)
    if len(J.get('streaks',())): S.append(np.asarray(J['streaks'],np.float64))
    if S: S=np.ascontiguousarray(np.concatenate(S),f32); X.streaks(W,H,P(iz),P(c0),P(c1),ct.c_float(tan),len(S),P(S),P(img))
    # lens: glow, halation, faint horizontal flare
    k=W/1920; ex=o.get('exp',.72); q=np.minimum(cv2.resize(img,(W//2,H//2),interpolation=cv2.INTER_AREA),140/ex*.35); q4=cv2.resize(q,(W//8,H//8),interpolation=cv2.INTER_AREA); b1=blur(q,2.0*k); b2=blur(cv2.resize(q,(W//4,H//4),interpolation=cv2.INTER_AREA),4.5*k); b3=blur(q4,7*k); b4=blur(q4,24*k); up=lambda x:cv2.resize(x,(W,H),interpolation=cv2.INTER_LINEAR)
    bl=o.get('bloom',.75); hal=np.array([1.35,.85,.70],f32); img=img*(1-.13*bl)+bl*(.050*up(b1)+.040*up(b2)*hal+.030*up(b3)+.022*up(b4)); hot=np.maximum(q4-o.get('flt',9.)/ex*.42,0); kr=np.exp(-np.abs(np.arange(-90,91))/(26.*k)).astype(f32); kr/=kr.sum(); fl=cv2.sepFilter2D(hot,-1,kr,np.array([1.],f32)); img=img+up(fl)*np.array([.35,.6,1.],f32)*.045*o.get('flare',1.)
    yy,xx=np.mgrid[0:H,0:W].astype(f32); u=xx/W-.5; v=yy/H-.5; vg=1-.62*((u*1.0)**2+(v*.8)**2)*o.get('vig',1.); img=img*vg[...,None]*ex
    # film response: a little cross-talk between the layers, then a long S-curve in stops around middle grey
    K=o.get('xt',.10); M=np.full((3,3),K/2,f32)+np.eye(3,dtype=f32)*(1-1.5*K); x=np.maximum(img,1e-6)@M; x=x*(np.array(o.get('wb',(1.,1.,1.)),f32)); s=np.log2(x/.18); con=o.get('con',1.30); upr=o.get('up',5.2); dn=o.get('dn',8.5); y0=o.get('mid',.42)
    hi=1-(1-y0)*np.power(np.clip(1-s/upr,0,1),con*upr*.17/(1-y0)*1.0); lo=y0*np.power(np.clip(1+s/dn,0,1),con*dn*.17/y0*o.get('toe',.50)); x=np.where(s>0,hi,lo); Mi=np.linalg.inv(np.full((3,3),K*.8/2)+np.eye(3)*(1-1.5*K*.8)).astype(f32); x=np.clip(x@Mi,0,1); l=x@np.array([.2126,.7152,.0722],f32); x=l[...,None]+(x-l[...,None])*o.get('sat',1.18); w=np.clip(l/.8,0,1)[...,None]; w=w*w*(3-2*w); x=x*(np.array(o.get('shc',(.94,1.00,1.07)),f32)*(1-w)+np.array(o.get('hic',(1.02,1.,.965)),f32)*w); x=np.clip(x,0,1).astype(f32)
    x=x+o.get('sharp',.5)*(x-blur(x,1.0)); ca=o.get('ca',.0009)
    if ca:
        for ch,s in((0,1+ca),(2,1-ca)): M=np.array([[1/s,0,W/2*(1-1/s)],[0,1/s,H/2*(1-1/s)]],f32); x[...,ch]=cv2.warpAffine(x[...,ch],M,(W,H),flags=cv2.INTER_CUBIC|cv2.WARP_INVERSE_MAP,borderMode=cv2.BORDER_REPLICATE)
    return np.clip(x*J.get('fade',1.),0,1)
_g=[]
def grain(x,fr,amt=1.):
    if not _g:
        r=np.random.default_rng(5)
        for _ in range(4): g=blur(r.standard_normal((1000,2200)).astype(f32),.8); _g.append(g/g.std())
    H,W=x.shape[:2]; r=np.random.default_rng(fr+17); g=_g[fr%4]; j,i=int(r.integers(0,1000-H)),int(r.integers(0,2200-W)); g=g[j:j+H,i:i+W]; g=g[::-1] if r.random()<.5 else g; l=x.mean(2); return x+(g*(.0065*(1-l)*np.clip(l*4,0,1)+.002))[...,None]*amt
