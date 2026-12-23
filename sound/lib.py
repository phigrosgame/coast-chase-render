# tools: loading, filters, room, sampler
import numpy as np, subprocess, os, re, glob, hashlib
from scipy.signal import butter, sosfilt, sosfiltfilt, oaconvolve, resample_poly
SR=48000; f32=np.float32; HERE='/home/claude/chase/snd/mix/'; SRC='/home/claude/chase/snd/src/'; os.makedirs(HERE+'cache',exist_ok=True)
def load(p,ch=1,ss=None,t=None):
    p=p if p.startswith('/') else SRC+p; k=HERE+'cache/'+hashlib.md5(repr((p,ch,ss,t)).encode()).hexdigest()+'.npy'
    if os.path.exists(k): return np.load(k)
    a=['ffmpeg','-v','error']+(['-ss',str(ss)] if ss else [])+(['-t',str(t)] if t else [])+['-i',p,'-f','f32le','-ac',str(ch),'-ar',str(SR),'-']; r=subprocess.run(a,capture_output=True); x=np.frombuffer(r.stdout,f32); assert len(x),(p,r.stderr[:200]); x=x.reshape(-1,ch).T.copy() if ch==2 else x.copy(); np.save(k,x); return x
def bp(x,lo=None,hi=None,o=2): 
    if lo and hi: s=butter(o,[lo,hi],'band',fs=SR,output='sos')
    elif lo: s=butter(o,lo,'high',fs=SR,output='sos')
    else: s=butter(o,hi,'low',fs=SR,output='sos')
    return sosfilt(s,x).astype(f32)
def shelf(x,f,g,hi=False,o=1): y=bp(x,None,f,o) if not hi else bp(x,f,None,o); return (x+(10**(g/20)-1)*y).astype(f32)
def rate(x,r):                                    # play faster or slower
    n=int(len(x)/r); i=np.arange(n)*r; a=np.minimum(i.astype(int),len(x)-2); f=(i-a).astype(f32); return x[a]*(1-f)+x[a+1]*f
def fade(x,a=.003,b=.02): x=x.copy(); n=min(int(a*SR),len(x)//2); m=min(int(b*SR),len(x)//2); x[...,:n]*=np.linspace(0,1,n) if n else 1; x[...,x.shape[-1]-m:]*=np.linspace(1,0,m) if m else 1; return x
def norm(x,p=.9): return x/(np.abs(x).max()+1e-9)*p
def soft(x,d=1.5): return np.tanh(x*d)/np.tanh(d)
def noise(n,seed,ty='white'):
    r=np.random.default_rng(seed); x=r.standard_normal(n).astype(f32)
    if ty=='pink': F=np.fft.rfft(x); f=np.maximum(np.arange(len(F)),1); x=np.fft.irfft(F/np.sqrt(f),n).astype(f32); x/=x.std()
    if ty=='brown': F=np.fft.rfft(x); f=np.maximum(np.arange(len(F)),20); x=np.fft.irfft(F/f,n).astype(f32); x/=x.std()
    return x
def ir(sec,seed,lo=150,hi=6500,early=(),pre=.0,dec=6.9,width=1.):       # room or cliff: scattered early echoes and a tail that darkens
    n=int((sec+pre)*SR); o=np.zeros((2,n),f32); t=np.arange(int(sec*SR))/SR; k=int(pre*SR)
    for c in(0,1):
        a=noise(len(t),seed+c*(1 if width else 0)); hi_=bp(a,None,hi); md=bp(a,None,hi*.35); w=np.clip(t/sec,0,1); y=(hi_*(1-w)**2+md*(1-(1-w)**2)*1.6)*np.exp(-dec*t/sec); o[c,k:k+len(t)]=y
    r=np.random.default_rng(seed+9)
    for d,g in early:
        for c in(0,1): i=int((d+r.uniform(-.004,.004)*(1+c))*SR); m=int(.018*SR); q=noise(m,int(d*1e4)+c)*np.exp(-np.arange(m)/(.004*SR)); 
        for c in(0,1): i=int((d+r.uniform(-.005,.005))*SR); o[c,i:i+m]+=bp(noise(m,int(d*1e4)+c)*np.exp(-np.arange(m)/(.004*SR)),lo,hi)*g*3
    o=np.stack([bp(c,lo,None,1) for c in o]); return o/np.sqrt((o**2).sum(1).mean())
def conv(x,h): x=np.atleast_2d(x); return np.stack([oaconvolve(x[min(c,len(x)-1)],h[c])[:x.shape[1]] for c in(0,1)]).astype(f32)
class Track:
    def __init__(s,sec): s.n=int(sec*SR); s.b=np.zeros((2,s.n),f32)
    def add(s,x,t,g=1.,pan=0.,w=1.):
        i=int(round(t*SR)); a=(pan+1)*np.pi/4; L,R=np.cos(a)*1.414,np.sin(a)*1.414; y=x if x.ndim==2 else np.stack([x,x]); j=0
        if i<0: j=-i; i=0
        m=min(y.shape[1]-j,s.n-i)
        if m>0: s.b[0,i:i+m]+=y[0,j:j+m]*g*L; s.b[1,i:i+m]+=y[1,j:j+m]*g*R
def curve(n,pts,sm=True):                         # (second, value) pairs to an audio-rate curve
    t=np.arange(0,n,64)/SR; x=np.array([p[0] for p in pts],float); y=np.array([p[1] for p in pts],float); i=np.clip(np.searchsorted(x,t,side='right')-1,0,len(x)-2); q=np.clip((t-x[i])/np.maximum(x[i+1]-x[i],1e-9),0,1); q=q*q*(3-2*q) if sm else q; v=y[i]+(y[i+1]-y[i])*q; v[t<x[0]]=y[0]; v[t>x[-1]]=y[-1]; return np.interp(np.arange(n),np.arange(len(v))*64,v).astype(f32)
# ---- instruments
NN={'C':0,'D':2,'E':4,'F':5,'G':7,'A':9,'B':11}
def midi(s): m=re.match(r'([A-G])(#|b)?(-?\d)',s); return NN[m[1]]+(1 if m[2]=='#' else -1 if m[2]=='b' else 0)+12*(int(m[3])+1)
V='/home/claude/chase/snd/lib/vsco/'; C_='/home/claude/film/sfx/dl/VCSL/'
class Inst:
    def __init__(s,dirs,shift=0,trim=True):
        s.z={}; s.rr=0; s.shift=shift; s.c={}
        for d in dirs if isinstance(dirs,list) else [dirs]:
            for f in sorted(glob.glob(glob.escape(d)+'/*.wav')):
                b=os.path.basename(f)[:-4]; m=re.findall(r'(?:^|_)([A-G]#?-?\d)(?=_|$)',b); v=re.search(r'_v(\d)',b)
                if m: s.z.setdefault(midi(m[0])+shift,{}).setdefault(int(v[1]) if v else 1,[]).append(f)
        assert s.z,dirs
    def note(s,m,vel=.8,dur=None,rel=.12,att=.0,oct_=None):
        ks=np.array(sorted(s.z)); k=int(ks[np.argmin(np.abs(ks-m)+(ks>m)*.3)]); L=s.z[k]; vs=sorted(L); v=vs[min(int(vel*len(vs)),len(vs)-1)]; s.rr+=1; f=L[v][s.rr%len(L[v])]; key=(f,m-k)
        if key not in s.c:
            x=load(f,2); a=np.abs(x).max(0); i=int(np.argmax(a>a.max()*.02)); x=x[:,max(i-120,0):]; r=2**((m-k)/12); s.c[key]=np.stack([rate(c,r) for c in x]) if m!=k else x
        x=s.c[key]
        if dur is not None: n=int((dur+rel)*SR); x=x[:,:n].copy(); q=int(rel*SR); i=int(dur*SR); 
        else: x=x.copy(); n=x.shape[1]
        if dur is not None and x.shape[1]>i: m_=x.shape[1]-i; x[:,i:]*=np.linspace(1,0,m_)**1.6
        if att: q=min(int(att*SR),x.shape[1]); x[:,:q]*=np.linspace(0,1,q)**1.3
        return x*(.25+.75*vel)

def wander(n,step,seed): k=np.arange(0,n/SR+2*step,step); return np.interp(np.arange(n)/SR,k,np.random.default_rng(seed).normal(0,1,len(k))).astype(f32)
def box(x,k): c=np.cumsum(np.pad(x.astype(np.float64),(k//2+1,k-k//2-1),'edge')); return ((c[k:]-c[:-k])/k)[:len(x)]
