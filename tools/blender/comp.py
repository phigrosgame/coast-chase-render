# finishing: haze, spray, drops, glow and film grade over a linear render. python3 comp.py base [json overrides]
import numpy as np, cv2, ctypes as ct, json, sys, os, threading, time, OpenEXR
os.environ['OPENCV_IO_ENABLE_OPENEXR']='1'; f32=np.float32; B='/home/claude/chase/bl/'; HQ='/home/claude/chase/hq/'
A_=ct.CDLL(B+'air.so'); X=ct.CDLL('/home/claude/chase/src/fx.so'); P=lambda a:a.ctypes.data_as(ct.c_void_p)
class Car(ct.Structure): _fields_=[(k,ct.c_float) for k in('x','y','z','yaw','amt','seed','vy')]
class Lamp(ct.Structure): _fields_=[('p',ct.c_float*3),('d',ct.c_float*3),('c',ct.c_float*3),('w',ct.c_float)]
class Air(ct.Structure): _fields_=[('W',ct.c_int),('H',ct.c_int),('nc',ct.c_int),('nl',ct.c_int),('cam',ct.c_float*12),('tx',ct.c_float),('ty',ct.c_float),('haze',ct.c_float),('hh',ct.c_float),('seed',ct.c_float),('far',ct.c_float),('amb',ct.c_float*3),('sun',ct.c_float*3),('eta',ct.c_float),('beam',ct.c_float),('hz',ct.c_float*3)]
def load(fn):
    ch={}
    for p in OpenEXR.File(fn).parts:
        for n,c in p.channels.items(): ch[n]=c.pixels; ch[p.name()+'.'+n]=c.pixels
    a=next(v for k,v in ch.items() if 'Combined' in k and v.ndim==3)[...,:3].astype(f32); z=next(v for k,v in ch.items() if 'Depth' in k).astype(f32); z=np.where(np.isfinite(z)&(z>0),z,1e10); i=(1/z).astype(f32); i=cv2.medianBlur(i,3); return np.nan_to_num(a),(1/np.maximum(i,1e-10)).astype(f32)
def clean(b,z):
    # crisp depth from a separate pass without lens blur, averaged over 2 x 2 points
    if not os.path.exists(b+'_z.exr'): return z
    ch={n:c.pixels for p in OpenEXR.File(b+'_z.exr').parts for n,c in p.channels.items()}; q=next(v for k,v in ch.items() if 'Depth' in k or k=='Z').astype(f32); q=np.where(np.isfinite(q)&(q>0),q,1e10); i=(1/q).reshape(z.shape[0],2,z.shape[1],2).mean((1,3)); return (1/np.maximum(i,1e-10)).astype(f32)
def noise3(n=128):
    fn=B+'noise.npy'
    if os.path.exists(fn): return np.load(fn)
    r=np.random.default_rng(2); a=np.zeros((n,n,n),f32); w=1.
    for k in(4,8,16,32,64):
        g=r.standard_normal((n,n,n)).astype(f32); F=np.fft.fftn(g); q=np.fft.fftfreq(n)*n; K=np.sqrt(q[:,None,None]**2+q[None,:,None]**2+q[None,None,:]**2); F*=np.exp(-((K-k)/(k*.45))**2); b=np.fft.ifftn(F).real.astype(f32); a+=w*b/b.std(); w*=.62
    a=(a-a.mean())/a.std(); a=np.clip(.5+a*.17,0,1).astype(f32); np.save(fn,a); return a
def skies(name,sun,s1=26,s2=9):
    a=cv2.imread(HQ+'sky/%s.hdr'%name,-1)[...,::-1]; a=cv2.resize(a,(512,256),interpolation=cv2.INTER_AREA); a=np.minimum(a,60); a[128:]=a[120:127].mean(0,keepdims=True)*.30
    a=np.roll(a,int(round(-(sun-37.6)*-1/360*512))*1,1) if False else np.roll(a,int(round((sun-37.6)/360*512)),1)     # column of bearing b
    o=[]
    for s in(s1,s2): k=s/360*512; t=np.hstack([a,a,a]); t=np.vstack([t[:40][::-1],t,t[-40:][::-1]]); t=cv2.GaussianBlur(t,(0,0),k)[40:296,512:1024]; o.append(cv2.resize(t,(64,32),interpolation=cv2.INTER_AREA).astype(f32).copy(order='C'))
    return o[0],o[1],a
def blur(a,s): return cv2.GaussianBlur(a,(0,0),s)
_r=np.random.default_rng(5); GR=[blur(_r.standard_normal((900,2050)).astype(f32),.8) for _ in range(3)]; GR=[g/g.std() for g in GR]
def over(img,V,T,z):
    # smooth the marched mist without crossing depth edges, then lay it over the picture
    iz=1/np.minimum(z,1e4); a=np.dstack([V,1-T]); w0=np.ones_like(z); acc=a.copy(); w=w0.copy(); R=2
    for dy in range(-R,R+1):
        for dx in range(-R,R+1):
            if dx==0 and dy==0: continue
            M=np.array([[1,0,dx],[0,1,dy]],f32); b=cv2.warpAffine(a,M,(z.shape[1],z.shape[0]),borderMode=cv2.BORDER_REPLICATE); q=cv2.warpAffine(iz,M,(z.shape[1],z.shape[0]),borderMode=cv2.BORDER_REPLICATE); k=np.exp(-(dx*dx+dy*dy)/5.-np.minimum(((q-iz)/(iz*.12+.002))**2,30)).astype(f32); acc+=b*k[...,None]; w+=k
    acc/=w[...,None]; return np.ascontiguousarray(img*(1-acc[...,3:])+acc[...,:3],f32)
def finish(img,z,J,o):
    H,W=z.shape; t0=time.time(); img=np.ascontiguousarray(img,f32); E,Et,full=skies(o.get('sky','belfast_sunset'),J['sun']); C=J['cam']; cam=np.array(C[0]+C[1]+C[2]+C[3],f32); d2=np.pi/180
    cars=(Car*2)(Car(J['hero'][0],J['hero'][1],J['hero'][2],J['hyaw']*d2,o.get('spray',1.),.13,0),Car(J['riv'][0],J['riv'][1],J['riv'][2],J['ryaw']*d2,o.get('spray2',.9),.61,0)); L=[]
    def lamp(c,yaw,x,y,h,col,pw):
        cs,sn=np.cos(yaw*d2),np.sin(yaw*d2); return Lamp((ct.c_float*3)(c[0]+x*cs-y*sn,c[1]+x*sn+y*cs,c[2]+h),(ct.c_float*3)(sn,-cs,-.05),(ct.c_float*3)(*[pw*q for q in col]),.030)
    for sx in(-1,1): L.append(lamp(J['hero'],J['hyaw'],sx*.735,-2.2,.555,(1,.93,.82),o.get('lamp',60)))
    for sx in(-1,1): L.append(lamp(J['riv'],J['ryaw'],sx*.62,-2.35,.66,(.84,.92,1),o.get('lamp2',75)))
    lamps=(Lamp*len(L))(*L); amb=full[:120].mean((0,1))*.9; a=Air(W,H,2,len(L),(ct.c_float*12)(*cam),J['tan']*W/H,J['tan'],o.get('haze',.0007),o.get('hh',28.),.37,3500.,(ct.c_float*3)(*amb),(ct.c_float*3)(o.get('fwd',.34),o.get('amb',.34),0),o.get('eta',1.05),o.get('beam',.0025),(ct.c_float*3)(*o.get('hz',(1.,1.,1.))))
    N=noise3(); T=np.ones((H,W),f32); V=np.zeros((H,W,3),f32)
    def run(k): 
        for y in range(k*8,H,16): A_.march(ct.byref(a),y,min(y+8,H),P(z),P(img),P(E),P(Et),P(N),cars,lamps,P(T),P(V),o.get('steps',110))
    th=[threading.Thread(target=run,args=(k,)) for k in(0,1)]; [t.start() for t in th]; [t.join() for t in th]
    img=over(img,V,T,z)
    # drops flung back by the tyres, drawn as short streaks
    r=np.random.default_rng(o.get('gi',3)); S=[]; st=J['speed']/24*J['sh']
    for c,yaw,am in((J['hero'],J['hyaw'],o.get('drops',1.)),(J['riv'],J['ryaw'],o.get('drops',1.)*.8)):
        # water thrown off the tyres: short ballistic arcs, thinning out with height and distance
        n=int(6000*am); k=r.integers(0,6,n); wx=np.array([-.83,.83,-.83,.83,-1.0,1.0])[k]; ax=np.where(k<4,1.36,-1.39); el=np.abs(r.normal(.10,.16,n)); v=r.uniform(4,13,n); t=r.random(n)**1.5*.42; d=v*np.cos(el)*t; h=np.maximum(.03+v*np.sin(el)*t-4.9*t*t,.02+.05*r.random(n)); x=wx+r.normal(0,1,n)*(.07+.10*d)+np.sign(wx)*(k>=4)*.35*d; y=ax+.12+d*1.5; w=.0006+.0022*r.random(n)**5
        cs,sn=np.cos(yaw*d2),np.sin(yaw*d2); px=c[0]+x*cs-y*sn; py=c[1]+x*sn+y*cs; pz=c[2]+h; f=st*r.uniform(.06,.42,n); lum=(E[13:16].mean((0,1))*.9+np.array([.25,.22,.2]))[None]*(r.uniform(.3,1.3,n)*np.exp(-h*2.2)*np.exp(-d*.25))[:,None]*o.get('dropl',.42)
        S.append(np.stack([px,py-f/2,pz,px+f*r.normal(0,.05,n),py+f/2,pz+f*r.normal(.05,.06,n),lum[:,0],lum[:,1],lum[:,2],w],1))
    S=np.ascontiguousarray(np.concatenate(S),f32); iz=np.ascontiguousarray(1/np.minimum(z,1e8),f32); X.streaks(W,H,P(iz),P(cam),P(cam),ct.c_float(J['tan']),len(S),P(S),P(img)); t1=time.time()
    # lens: glow, halation, faint horizontal flare
    k=W/1920; ex=o.get('exp',.30); q=np.minimum(cv2.resize(img,(W//2,H//2),interpolation=cv2.INTER_AREA),140/ex*.35); q4=cv2.resize(q,(W//8,H//8),interpolation=cv2.INTER_AREA); b1=blur(q,2.0*k); b2=blur(cv2.resize(q,(W//4,H//4),interpolation=cv2.INTER_AREA),4.5*k); b3=blur(q4,7*k); b4=blur(q4,24*k); up=lambda x:cv2.resize(x,(W,H),interpolation=cv2.INTER_LINEAR)
    bl=o.get('bloom',.75); hal=np.array([1.35,.85,.70],f32); img=img*(1-.13*bl)+bl*(.050*up(b1)+.040*up(b2)*hal+.030*up(b3)+.022*up(b4)); hot=np.maximum(q4-o.get('flt',9.)/ex*.42,0); kr=np.exp(-np.abs(np.arange(-90,91))/(26.*k)).astype(f32); kr/=kr.sum(); fl=cv2.sepFilter2D(hot,-1,kr,np.array([1.],f32)); img=img+up(fl)*np.array([.35,.6,1.],f32)*.045*o.get('flare',1.)
    yy,xx=np.mgrid[0:H,0:W].astype(f32); u=xx/W-.5; v=yy/H-.5; vg=1-.62*((u*1.0)**2+(v*.8)**2)*o.get('vig',1.); img=img*vg[...,None]*ex
    # film response: a little cross-talk between the layers, then a long S-curve in stops around middle grey
    K=o.get('xt',.10); M=np.full((3,3),K/2,f32)+np.eye(3,dtype=f32)*(1-1.5*K); x=np.maximum(img,1e-6)@M; x=x*(np.array(o.get('wb',(1.,1.,1.)),f32)); s=np.log2(x/.18); con=o.get('con',1.30); up=o.get('up',5.2); dn=o.get('dn',8.5); y0=o.get('mid',.42)
    hi=1-(1-y0)*np.power(np.clip(1-s/up,0,1),con*up*.17/(1-y0)*1.0); lo=y0*np.power(np.clip(1+s/dn,0,1),con*dn*.17/y0*o.get('toe',.50)); x=np.where(s>0,hi,lo); Mi=np.linalg.inv(np.full((3,3),K*.8/2)+np.eye(3)*(1-1.5*K*.8)).astype(f32); x=np.clip(x@Mi,0,1); l=x@np.array([.2126,.7152,.0722],f32); x=l[...,None]+(x-l[...,None])*o.get('sat',1.18); w=np.clip(l/.8,0,1)[...,None]; w=w*w*(3-2*w); x=x*(np.array(o.get('shc',(.94,1.00,1.07)),f32)*(1-w)+np.array(o.get('hic',(1.02,1.,.965)),f32)*w); x=np.clip(x,0,1).astype(f32)
    x=x+o.get('sharp',.5)*(x-blur(x,1.0)); ca=o.get('ca',.0009)
    if ca: 
        for ch,s in((0,1+ca),(2,1-ca)): M=np.array([[1/s,0,W/2*(1-1/s)],[0,1/s,H/2*(1-1/s)]],f32); x[...,ch]=cv2.warpAffine(x[...,ch],M,(W,H),flags=cv2.INTER_CUBIC|cv2.WARP_INVERSE_MAP,borderMode=cv2.BORDER_REPLICATE)
    g=GR[o.get('gi',3)%3][:H,:W]; l=x.mean(2); x=x+(g*(.0065*(1-l)*np.clip(l*4,0,1)+.002))[...,None]*o.get('grain',1.); print('air %.2f s, finish %.2f s'%(t1-t0,time.time()-t1)); return np.uint8(np.clip(x*255+_r.random((H,W,1))*.8-.15,0,255))
if __name__=='__main__':
    b=sys.argv[1]; o=json.loads(sys.argv[2]) if len(sys.argv)>2 else {}; img,z=load(b+'.exr'); z=clean(b,z); J=json.load(open(b+'.json')); r=finish(img,z,J,o); cv2.imwrite(b+o.get('tag','')+'.png',r[...,::-1])
