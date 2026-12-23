# the fires of the film: python3 src/fire.py boom   computes the cloud for every picture of a shot and keeps it in work/fire
import numpy as np, ctypes as ct, os, sys, time, math
R=os.path.dirname(os.path.dirname(os.path.abspath(__file__))); f32=np.float32; NTH=int(os.environ.get('NTH',os.cpu_count() or 2)); import platform; L=ct.CDLL(R+('/bin-arm64' if platform.machine() in('aarch64','arm64') else '/bin')+'/fire.so'); L.fire_new.restype=ct.c_void_p; L.fire_max.restype=ct.c_float; P=lambda a:a.ctypes.data_as(ct.c_void_p)
class Src(ct.Structure): _fields_=[(k,ct.c_float) for k in('x','y','z','r','t0','t1','fuel','temp','soot','vx','vy','vz','burst','noise')]
class Par(ct.Structure): _fields_=[(k,ct.c_float) for k in('h','dt','t','burn','heat','soot','expand','cool','buoy','conf','damp','amb','drag','cx','cy','cz')]
class View(ct.Structure): _fields_=[('cam',ct.c_float*12),('tx',ct.c_float),('ty',ct.c_float),('h',ct.c_float),('ox',ct.c_float),('oy',ct.c_float),('oz',ct.c_float),('ax',ct.c_float*3),('ay',ct.c_float*3),('kap',ct.c_float),('alb',ct.c_float),('gain',ct.c_float),('seed',ct.c_float),('amb',ct.c_float*3),('dir',ct.c_float*3),('sun',ct.c_float*3),('W',ct.c_int),('H',ct.c_int),('nx',ct.c_int),('ny',ct.c_int),('nz',ct.c_int),('m',ct.c_int),('amp',ct.c_float),('wob',ct.c_float),('tmod',ct.c_float),('p1',ct.c_float*6),('p2',ct.c_float*6),('w1',ct.c_float*6),('s1',ct.c_float*18),('s2',ct.c_float*18)]
def black(scale=1.):                              # glow of soot against temperature, as red, green and blue
    T=np.maximum(np.arange(1025)/1024*2.55,.3)*1000; a=np.stack([np.exp(-23200/T)*6.5e6,np.exp(-26640/T)*6.5e6*1.28,np.exp(-31270/T)*6.5e6*1.9],1); return np.ascontiguousarray(a*scale,f32)
BB=black()
class Fire:
    def __init__(s,nx,ny,nz,h,par,amb=.29): s.n=(nx,ny,nz); s.h=h; s.p=Par(**dict(dict(h=h,dt=.01,t=0,burn=9.,heat=2.6,soot=1.7,expand=1.5,cool=1.,buoy=15.,conf=.9,damp=.05,amb=amb,drag=.10,cx=30.,cy=1.5,cz=2.0),**par)); s.s=ct.c_void_p(L.fire_new(nx,ny,nz,ct.c_float(h),NTH,ct.c_float(amb))); s.t=0.; s.src=[]
    def to(s,t,cfl=3.2,dmax=1/60.,cyc=2):
        while s.t<t-1e-6:
            v=L.fire_max(s.s); dt=min(dmax,cfl*s.h/max(v,1.),t-s.t); 
            if t-s.t-dt<dt*.3: dt=t-s.t if t-s.t<dt*1.3 else (t-s.t)/2
            s.p.dt=dt; s.p.t=s.t; q=[c for c in s.src if c.t0<=s.t+dt and c.t1>=s.t]; S=(Src*max(len(q),1))(*q); L.fire_step(s.s,ct.byref(s.p),S,len(q),cyc); s.t+=dt; s.steps=getattr(s,'steps',0)+1
    def vel(s,m): o=np.zeros((s.n[0]//m)*(s.n[1]//m)*(s.n[2]//m)*3,f32); L.fire_vel(s.s,P(o),m); return o.astype(np.float16)
    def snap(s): o=np.zeros(s.n[0]*s.n[1]*s.n[2]*2,np.uint8); L.fire_snap(s.s,P(o)); return o
# ---- the two fires. The grid lies along the road: x towards the sea, y back up the road, z up
Q=int(os.environ.get('FIREQ','2'))                # 2: full detail, 1: half, for quick looks
import film as fm
def place(s,u): a=fm.center(s)[2]; p=fm.at(s,u); return p[0],p[1],(math.cos(a),-math.sin(a),0),(math.sin(a),math.cos(a),0)
def boom(h0=.20):                                 # drums going up one after another while the wreck slides through them
    n=(128*Q,128*Q,128*Q); h=h0/Q; F=Fire(*n,h,dict(cool=.85,heat=2.7)); c=64*h0; f=2.1
    F.src=[Src(c+.2,c+1.6,1.1,2.4,0,.07,f,2.15,.4,0,-7,5,18,3),Src(c+1.6,c+.2,.9,2.0,.05,.12,f,2.05,.4,4,-4,7,15,3),Src(c-1.6,c-.6,.9,1.9,.11,.18,f,2.0,.4,-3,-3,8,15,3),Src(c+.6,c-2.6,1.,2.2,.22,.30,f,2.0,.4,1.5,-6,9,16,3),Src(c-.6,c+.4,.9,1.9,.48,.56,f,2.0,.4,-2,-1,10,15,3),Src(c,c-.2,.3,1.7,.3,30.,1.0,1.1,.5,0,0,1.5,1.5,5),Src(c+.8,c-2.4,.2,1.1,.4,30.,.9,1.1,.5,0,0,1.5,1.5,5)]
    return F,(-207.2,-6.0),-.15
def burn():                                       # a quarter of a minute later: steady flames, a leaning column of smoke
    n=(64*Q,64*Q,160*Q); h=.32/Q; F=Fire(*n,h,dict(cx=16.,cy=2.2,buoy=12.5,cool=1.15,soot=2.1,conf=.7)); c=64*.32/2; F.wind=(1.25,-.25); F.src=[Src(c-5.4,c,.4,1.7,0,99,1.05,1.15,.5,0,0,1.6,1.5,4),Src(c-5.0,c-2.3,.3,1.1,0,99,.9,1.1,.5,0,0,1.4,1.3,5),Src(c-6.0,c+1.9,.3,.8,0,99,.8,1.1,.5,0,0,1.4,1.2,6)]; F.pre=15.
    return F,(-209.0,-.6),-.2
class Cloud:
    kap,gain,alb,glow=2.8,.14,.22,.10; amp,wob,tmod,tau=.55,.16,.23,.11; shine=.55; VER=3
    def __init__(s,name,kind,times):              # times: seconds since the fire began, one for every picture (negative: nothing yet)
        s.t=np.asarray(times,float); s.dir='%s/work/fire/%s_%d'%(R,name,Q); s.F,s.at,s.oz=dict(boom=boom,wide=lambda:boom(.32),burn=burn)[kind](); [setattr(s,k,v) for k,v in dict(burn=dict(kap=2.0,gain=.55,tmod=.13,amp=.42)).get(kind,{}).items()]; s.n,s.h=s.F.n,s.F.h; s.tag=repr([s.VER,kind,Q,np.round(s.t,4).tolist(),[[round(getattr(c,k),3) for k,_ in Src._fields_] for c in s.F.src],[round(getattr(s.F.p,k),4) for k,_ in Par._fields_ if k not in('t','dt')]]); s.ox,s.oy,s.ax,s.ay=place(*s.at)
        if not(os.path.exists(s.dir+'/done') and open(s.dir+'/done').read()==s.tag): s.make()
        L.fire_free(s.F.s); s.F.s=None; s.lamps=np.load(s.dir+'/lamps.npy',allow_pickle=True)
    def fn(s,i): return '%s/%04d.npz'%(s.dir,i)
    def make(s):
        os.makedirs(s.dir,exist_ok=True); [os.remove(s.dir+'/'+f) for f in os.listdir(s.dir)]; t0=time.time(); lamps=[[[],[]] for _ in s.t]; pre=getattr(s.F,'pre',0.); w=getattr(s.F,'wind',None)
        if w: L.fire_wind(s.F.s,ct.c_float(w[0]),ct.c_float(w[1]))
        last=t0
        while s.F.t<pre-1e-6:
            s.F.to(min(s.F.t+.5,pre),dmax=1/30.)
            if time.time()-last>10: last=time.time(); print('fire: %.1f of %.1f s, %.0f s so far'%(s.F.t,pre+s.t.max(),last-t0),flush=True)
        for i in np.argsort(s.t,kind='stable'):
            if s.t[i]<0: continue
            s.F.to(s.t[i]+pre,dmax=1/60. if not pre else 1/30.); V=s.F.snap(); a=V.reshape(s.n[2],s.n[1],s.n[0],2); z=np.flatnonzero((a[...,1]>1).any((1,2))); y=np.flatnonzero((a[...,1]>1).any((0,2))); x=np.flatnonzero((a[...,1]>1).any((0,1)))
            if len(z)==0: continue
            b=[z[0],z[-1]+1,y[0],y[-1]+1,x[0],x[-1]+1]; np.savez(s.fn(i),b=b,a=a[b[0]:b[1],b[2]:b[3],b[4]:b[5]],v=s.F.vel(4 if Q==2 else 2)); lamps[i]=s.find(a)
            if time.time()-last>10: last=time.time(); print('fire: %.2f of %.2f s, %.0f s so far'%(s.F.t,pre+s.t.max(),last-t0),flush=True)
        o=np.empty(len(lamps),object); 
        for i,q in enumerate(lamps): o[i]=q
        np.save(s.dir+'/lamps.npy',o,allow_pickle=True); open(s.dir+'/done','w').write(s.tag); print('fire ready after %.0f s'%(time.time()-t0),flush=True)
    def find(s,a):                                # the brightest lumps, coarse ones as lamps and finer ones for reflections: place, colour, size
        T=a[::Q,::Q,::Q,0].astype(int); S=a[::Q,::Q,::Q,1].astype(f32); S=S*S*(6/65025.); w=1-np.exp(-S*s.kap*s.h*Q*2.2); e=BB[T*4]*w[...,None]*s.shine; h=s.h*Q; out=[]
        for m,most in((max(int(round(2.8/h)),2),10),(max(int(round(1.4/h)),1),36)):
            nz,ny,nx=[d//m*m for d in e.shape[:3]]; q=e[:nz,:ny,:nx]; sh=(nz//m,m,ny//m,m,nx//m,m); E=q.reshape(*sh,3).mean((1,3,5)); wt=q[...,1]+1e-9; Z,Y,X=np.meshgrid(np.arange(nz),np.arange(ny),np.arange(nx),indexing='ij'); W=wt.reshape(sh).sum((1,3,5)); c=[(v*wt).reshape(sh).sum((1,3,5))/W for v in(X,Y,Z)]; o=[]
            for i in np.argsort(-E[...,0].ravel())[:most]:
                j=np.unravel_index(i,E.shape[:3])
                if E[j][0]<.12: break
                gx,gy,gz=[(float(v[j])+.5)*h for v in c]; gx-=s.n[0]*s.h/2; gy-=s.n[1]*s.h/2; k=1.9 if most==10 else 1.25; o.append([s.ox+gx*s.ax[0]+gy*s.ay[0],s.oy+gx*s.ax[1]+gy*s.ay[1],max(gz+s.oz,.4),*[float(v)*k for v in E[j]],h*m*.52])
            out.append(o)
        return out
    def phase(s,t):                               # two layers of eddies of every size, carried along by the flow and renewed in turn, the small ones sooner
        P1,P2,W1,S1,S2=[],[],[],[],[]
        for o,l in enumerate((1.15,.52,.235,.107,.05,3.3)):
            tau=s.tau*(l/.235)**(2/3); k=[t/tau+.37*o,t/tau+.37*o+.5]; f=[v-math.floor(v) for v in k]; r=[np.random.default_rng(int(math.floor(v))+1000+j*5000+o*20000).uniform(-50,50,3) for j,v in enumerate(k)]; P1.append((f[0]-.5)*tau); P2.append((f[1]-.5)*tau); W1.append(1-abs(2*f[0]-1)); S1+=list(r[0]); S2+=list(r[1])
        return tuple((ct.c_float*len(x))(*[float(v) for v in x]) for x in(P1,P2,W1,S1,S2))
    def draw(s,i,img,z,J,C,gain=1.):
        if s.t[i]<0 or not os.path.exists(s.fn(i)): return img
        q=np.load(s.fn(i)); b=q['b']; V=np.zeros((s.n[2],s.n[1],s.n[0],2),np.uint8); V[b[0]:b[1],b[2]:b[3],b[4]:b[5]]=q['a']; H,W=z.shape; m=4 if Q==2 else 2; Lg=np.zeros((s.n[0]//m)*(s.n[1]//m)*(s.n[2]//m)*8,f32); U=np.ascontiguousarray(q['v'],f32); L.fire_light(P(V),*s.n,m,ct.c_float(s.h),ct.c_float(s.kap),ct.c_float(s.gain*gain),P(BB),P(Lg),NTH,ct.c_float(s.glow),P(U)); a3=lambda x:(ct.c_float*3)(*[float(v) for v in x])
        cam=np.asarray(J['cam'],f32); amb=C['amb']*.33; G=View((ct.c_float*12)(*cam),J['tan']*W/H,J['tan'],s.h,s.ox,s.oy,s.oz,a3(s.ax),a3(s.ay),s.kap,s.alb,s.gain*gain,(J['fr']*.618034)%1,a3(amb),a3((.545,.839,.05)),a3((.55,.36,.24)),W,H,*s.n,m,s.amp,s.wob,s.tmod,*s.phase(s.t[i])); img=np.ascontiguousarray(img,f32); L.fire_draw(ct.byref(G),P(V),P(Lg),P(BB),P(z),P(img),NTH); return img
