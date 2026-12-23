# the world around the cars: surf, wind, and everything that flies past the camera. Each has its own voice and its own time, so the ear can tell it from an engine
from ground import *
import math
R0,S0,R1=330.0,14.0,270.0
src=open('/home/claude/chase/bl/build.py').read(); i=src.index('def center(s)'); exec(src[i:src.index('def at(')],globals())
def pos(s,u): x,y,a=center(s); return np.array([x+u*math.cos(a),y-u*math.sin(a)])
ESC='/home/claude/chase/snd/dl/esc/%s-11.wav'
WAVES=[(-1.1,'5-208810-B',-1.5,.72),(5.6,'4-182613-A',0.,.82),(12.9,'4-182613-B',0.,.80),(20.4,'4-204618-A',0.,.66),(25.4,'2-125966-A',-2.,.60)]    # five real waves (all CC0), each once, with quiet water between them
def cams(shots=range(1,13)):                       # the camera through the chase, second by second in steps of 1 ms: place, right-hand side, and which way the sea is
    n=int(31.75*CTL)+2; t=np.arange(n)/CTL; M=np.zeros((n,3)); R=np.zeros((n,3)); q=np.zeros(n,int)
    for i in shots:
        s=Shot(i,0.,0.); tt=(s.a+s.g)/SR; m=(t>=F0[i-1]/24.)&(t<F0[i]/24.+(.51 if i==12 else 0)); q[m]=i
        for k in range(3): M[m,k]=np.interp(t[m],tt,s.M[:,k]); R[m,k]=np.interp(t[m],tt,s.R[:,k])
    return t,M,R,q
def sea(t,R,n):
    o=np.zeros((2,n),f32); x=np.arange(n)/SR
    for t0,f,g,ra in WAVES:
        y=rate(load(ESC%f),ra); m=len(y); y=bp(y,110,None,1); y=y+.6*bp(y,1700,7500,1)-.45*bp(y,300,900,1); k=int(.30*SR); e=np.sqrt(np.convolve(y**2,np.ones(k)/k,'same')); e=e/np.percentile(e,94); y=y/ (np.percentile(np.sqrt(np.convolve(y**2,np.ones(k)/k,'same')),94))*np.clip(e,.02,1.15)**.9*10**(g/20); w=np.clip(np.minimum(np.arange(m)/(.8*SR),(m-np.arange(m))/(1.0*SR)),0,1); y=y*np.sin(w*np.pi/2)          # the swell is drawn a little deeper than the microphone caught it
        b=bp(y,None,500,1); st=np.stack([y,b+np.r_[np.zeros(int(.019*SR),f32),(y-b)[:-int(.019*SR)]]]); a=int(t0*SR); q=max(-a,0); a=max(a,0); m=min(m-q,n-a)
        if m>0: o[:,a:a+m]+=st[:,q:q+m]
    side=np.interp(x,t,smo(R[:,0],250)); p=np.clip(side*.55,-.6,.6)                                    # the sea lies on the side of the guard rail
    return np.stack([o[0]*np.cos((p+1)*np.pi/4),o[1]*np.sin((p+1)*np.pi/4)]).astype(f32)*1.414
def wind(t,q,n,seed=61,rate_=.62):                  # gusts: each swells and dies on its own, the deep part first, the hiss when it is strongest; no two alike
    x=np.arange(n)/SR; r=np.random.default_rng(seed); lev_=np.array([0,.60,.9,.95,.8,.85,.95,.8,.9,.85,1.0,.95,.8])[q]; lv=np.interp(x,t,smo(lev_,350)); E=np.zeros((2,4,n),f32); u=-.5
    while u<n/SR+.5:
        W=r.uniform(.17,.42); A=np.clip(r.lognormal(-.05,.40),.45,1.9); p=np.clip(r.normal(0,.45),-.8,.8); a=max(int((u-3.2*W)*SR),0); e=min(int((u+3.6*W)*SR),n)
        if e>a+10:
            z=x[a:e]-u; gs=(1/(1+((z+.10*W)/(W*1.25))**2)**1.1,1/(1+(z/(W*.92))**2)**1.35,1/(1+((z-.05*W)/(W*.70))**2)**1.7,1/(1+((z-.07*W)/(W*.55))**2)**2.1); f=np.minimum(np.minimum((z-z[0])/.25,(z[-1]-z)/.25),1.)
            for c in(0,1): 
                k=(np.cos if c==0 else np.sin)((p+1)*np.pi/4)*1.414
                for b in range(4): E[c,b,a:e]+=(gs[b]*f*A*k).astype(f32)
        u+=r.exponential(1/rate_)*.55+.62
    o=[]
    for c in(0,1):
        z=noise(n,seed+10+c,'pink'); y=0
        for b,(lo,hi,w) in enumerate(((90,330,1.10),(330,950,.50),(950,3400,.85),(3400,8500,.36))): v=bp(z,lo,hi,1); y=y+v/v.std()*E[c,b]*w
        o.append(y*lv)
    return np.stack(o).astype(f32)
def passing(t,M,R,q,n,seed=71):                      # poles, signs, posts and boulders, where they really stand in the picture: the nearer, the harder and shorter
    r=np.random.default_rng(seed); O=[(16+34*i,7.6,1.5,620,'pole',8.5) for i in range(-9,8)]+[(34+15*i,-6.2,1.0,900,'sign',2.0) for i in list(range(6))+list(range(-12,-4))]+[(r.uniform(-160,240),-r.uniform(7.2,9.),r.uniform(.5,1.2),r.uniform(380,640),'rock',2.5) for _ in range(20)]     # posts and rail joints come too often to be heard one by one; they are left out
    o=np.zeros((2,n),f32); log=[]; B={}
    for c in(0,1): z=noise(n,seed+5+c,'pink'); B[c]=[bp(z,120,420,1),bp(z,420,1300,1),bp(z,1300,3600,1),bp(z,3600,9000,1)]; B[c]=[b/b.std() for b in B[c]]
    for s,u,A,fc,kind,hz in O:
        P=pos(s,u); d=np.sqrt((M[:,0]-P[0])**2+(M[:,1]-P[1])**2+np.maximum(M[:,2]-hz,0)**2)
        for i in range(2,13):
            k=np.flatnonzero(q==i); dd=d[k]; j=int(np.argmin(dd)); 
            if j<25 or j>len(k)-25 or dd[j]>11.5: continue
            tc=t[k[j]]; v=np.hypot(*(M[k[min(j+20,len(k)-1)],:2]-M[k[max(j-20,0)],:2]))/.04
            if v<12: continue
            dm=max(dd[j],1.3); W=dm/v; a=max(int((tc-.42)*SR),0); e=min(int((tc+.55)*SR),n); x=np.arange(a,e)/SR-tc; g=1/(1+(x/(W*.95+.012))**2)**1.5; g2=1/(1+((x+.008)/(W*.62+.008))**2)**2.0; g0=1/(1+((x-.025)/(W*1.3+.028))**2)**1.5; am=A*(3.2/dm)**.85*r.uniform(.8,1.2); hi=min(fc/700.,1.6)
            side=((P-M[k[j],:2])*R[k[j],:2]).sum()/dm; p=np.clip(side*(.35+.45*np.clip(1-abs(side),0,1))+np.tanh(x/.10)*.15*np.sign(side+1e-6),-.85,.85)
            for c in(0,1): y=(B[c][0][a:e]*g0*.95+B[c][1][a:e]*g*.55+B[c][2][a:e]*g2*1.05*hi+B[c][3][a:e]*g2**1.4*.55*hi)*am; o[c,a:e]+=(y*(np.cos if c==0 else np.sin)((p+1)*np.pi/4)*1.414).astype(f32)
            log.append((round(float(tc),2),kind,round(float(dm),1),round(float(am),2)))
    return o,sorted(log)
if __name__=='__main__':
    t,M,R,q=cams(); n=int(31.75*SR); s=sea(t,R,n); w=wind(t,q,n); p,log=passing(t,M,R,q,n); np.savez('env.npz',sea=s,wind=w,passing=p); print(len(log),'objects pass the camera; the strongest:',sorted(log,key=lambda l:-l[3])[:24])
