# the engines in their place: every pipe end is a point on its car, heard by the camera directly, off the wet road and off the cliff
from eng import *; from drive import *; from cmp2 import jet; import sys
G=np.load('/home/claude/chase/snd/mix/geo.npz'); F0=G['F0']; K=int(G['K']); FPS=24.; LEN=1270/24+7; N=int(LEN*SR); C0=340.
def cub(s,x):                                       # read a sound between its samples (third-order)
    x=np.clip(x,1,len(s)-3.001); i=x.astype(np.int64); f=(x-i).astype(f32); a,b,c,d=s[i-1],s[i],s[i+1],s[i+2]; return ((((d-a)*.5+(b-c)*1.5)*f+(a-2.5*b+2*c-.5*d))*f+(c-a)*.5)*f+b
def smo(x,k): c=np.cumsum(np.pad(np.asarray(x,np.float64),(k//2+1,k-k//2-1),'edge')); return (c[k:]-c[:-k])[:len(x)]/k
class Shot:
    def __init__(s,i,pre=.0,post=.03):              # audio-rate tracks of camera and cars for shot i (1..17)
        s.i=i; a=F0[i-1]/FPS-pre; b=F0[i]/FPS+post; s.a=int(round(a*SR)); s.n=int(round(b*SR))-s.a; s.t=(np.arange(s.n)+s.a)/SR; u=(s.t*FPS-F0[i-1])*K; n=len(G['T%d'%(i-1)]); u=np.clip(u,0,n-1.001); g=np.arange(0,s.n+240,240); s.g=g; ug=np.interp(g,np.arange(s.n),u); s.up=lambda y:np.interp(np.arange(s.n),g,y)
        s.gi=lambda A:np.stack([np.interp(ug,np.arange(n),A[:,k]) for k in range(A.shape[1])],1); C=G['C%d'%(i-1)]; s.M=s.gi(C[:,:3]); s.R=s.gi(C[:,3:6]); s.R/=np.linalg.norm(s.R,axis=1,keepdims=True); s.car={}
        for w in 'HR':
            P=G['%s%d'%(w,i-1)]
            if np.isnan(P[0,0]): continue
            v=np.gradient(P,axis=0); q=np.linalg.norm(v,axis=1); ok=q>q.max()*.02
            if ok.any(): j=np.maximum.accumulate(np.where(ok,np.arange(len(v)),0)); j[:np.argmax(ok)]=np.argmax(ok); v=v[j]
            v=np.where(np.linalg.norm(v,axis=1,keepdims=True)<1e-9,np.array([[0,1.,0]]),v); f=v/np.linalg.norm(v,axis=1,keepdims=True); s.car[w]=(s.gi(P),s.gi(f))
    def hear(s,w,sig,t0,off,beam=0.,back=True,ground=.5,cliff=.33,tr=lambda t:t,lf=None):     # off: metres forward, left, up on the car; beam: how much louder behind (or in front) it is
        P,f=s.car[w]; f=f/np.linalg.norm(f,axis=1,keepdims=True); up=np.array([0,0,1.]); l=np.cross(up,f); l/=np.linalg.norm(l,axis=1,keepdims=True); S=P*[1,1,0]+f*off[0]+l*off[1]+up*off[2]+up*(P[:,2:3]*0+s.zr); out=np.zeros((2,s.n),f32)
        lo=[sig,bp(sig,None,5200,1),bp(sig,None,1900,1)]
        paths=[(S,1.,0.)]
        if ground: Q=S.copy(); Q[:,2]=2*s.zr-Q[:,2]; paths.append((Q,ground,1.15))
        if cliff:
            for D,g,d in((12.,cliff,.8),(17.,cliff*.7,1.),(26.,cliff*.45,1.)): paths.append((S-l*(2*(D-0*off[1])),g,d))                             # the rock face stands on the right of the road
        for Q,g,dull in paths:
            d=s.M-Q; r=np.linalg.norm(d,axis=1); c=-(d*f).sum(1)/np.maximum(r,.3); c=c if back else -c; dirg=1-beam*.5*(1-c)*1.; pan=-(d*s.R).sum(1)/np.maximum(r,.5); r_=s.up(r); amp=s.up(g*dirg/np.maximum(r,.8)); far=s.up(np.clip((r-25)/90,0,1)*.7+dull*.6+(.35*beam*(1-c)*.5)); far=np.clip(far,0,1.6); pan=s.up(pan)
            x=(tr(s.t)-t0)*SR; w0=np.clip(1-far,0,1); w2=np.clip(far-.7,0,1); w1=1-w0-w2
            for ch,sg in((0,-1),(1,1)):
                y=x-(r_-sg*pan*.09)/C0*SR; z=cub(lo[0],y)*w0+cub(lo[1],y)*np.clip(w1,0,1)+(cub(lo[2],y)*w2 if w2.max()>0 else 0); out[ch]+=(z*amp*np.sqrt(np.clip(.5*(1+sg*pan*.8),0,1))*1.414).astype(f32)
        return out
    zr=0.
def road_z(i):                                      # height of the road under the cars
    z=[G['%s%d'%(w,i-1)][:,2] for w in 'HR' if not np.isnan(G['%s%d'%(w,i-1)][0,0])]; return float(np.median(np.concatenate(z))) if z else 0.
def put(bus,y,a,L=.012):
    n=y.shape[1]; e=int(L*SR); y=y.copy(); y[:,:e]*=np.sin(np.linspace(0,np.pi/2,e)); y[:,-e:]*=np.cos(np.linspace(0,np.pi/2,e)); j=max(-a,0); a=max(a,0); m=min(n-j,bus.shape[1]-a); bus[:,a:a+m]+=y[:,j:j+m]
def rms(x,a=None,b=None): x=x[...,a:b]; return float(np.sqrt((np.asarray(x,np.float64)**2).mean()+1e-20))
db=lambda v:20*np.log10(v+1e-12)
