# a running engine from recorded loops, roughened the way a real one is
from lib import *
def wander(n,sec,seed):
    r=np.random.default_rng(seed); m=max(int(n/SR/sec)+4,6); p=r.standard_normal(m); x=np.linspace(0,m-3.01,n); i=x.astype(int); f=(x-i).astype(f32); f=f*f*(3-2*f); return (p[i]*(1-f)+p[i+1]*f).astype(f32)
def loops(k,ty):
    o=[]
    for f in glob.glob(SRC+k+'_%s_*.ogg'%ty)+glob.glob(SRC+k+'_idle_*.ogg'): x=load(f); o.append((int(re.search(r'_(\d+)\.ogg',f)[1]),x/np.sqrt((x**2).mean())*.1))
    return sorted(o,key=lambda q:q[0])
LP={(k,t):loops(k,t) for k in('v10','v8','svj','gt3rs','765lt') for t in('on','off')}; R=np.random.default_rng(7)
CY=dict(v10=5.,v8=4.,svj=6.,gt3rs=3.)
CY['765lt']=4.                             # firings in a turn of the crank
def engine(k,rpm,ld,seed,jit=.006,rasp=.0,growl=.030,whine=.0,drive=3.2,tscale=1.,mis=.0):
    n=len(rpm); r=np.random.default_rng(seed*31+5); rp=rpm*tscale; rp=rp*(1+jit*wander(n,.045,seed)+jit*.6*wander(n,.011,seed+50)); y=np.zeros(n,f32)
    for ty in('on','off'):
        L=LP[(k,ty)]; lr=np.log([q[0] for q in L]); x=np.log(np.maximum(rp,500)); a=np.sqrt(ld) if ty=='on' else np.sqrt(np.maximum(1-ld,0))*.85
        if a.max()<1e-3: continue
        for i,(q0,w_) in enumerate(L):
            u=np.ones(n)
            if i>0: q=np.clip((x-lr[i-1])/(lr[i]-lr[i-1]),0,1); q=np.clip((q-.32)/.36,0,1); u*=np.sin(q*np.pi/2)
            if i<len(L)-1: q=np.clip((x-lr[i])/(lr[i+1]-lr[i]),0,1); q=np.clip((q-.32)/.36,0,1); u*=np.cos(q*np.pi/2)
            if u.max()<1e-3: continue
            ph=(np.cumsum(rp/q0)+r.integers(0,len(w_)))%(len(w_)-1); j=ph.astype(int); f=(ph-j).astype(f32); y+=(w_[j]*(1-f)+w_[j+1]*f)*(u*a).astype(f32)
    fo=rp/60*CY[k]; p=np.cumsum(fo)/SR; am=1+mis*wander(n,.02,seed+7)                                               # every firing is a little different
    if rasp:                                        # gas tearing out of the pipes: noise in time with the firings
        c=np.floor(p).astype(int); c-=c[0]; g=r.lognormal(0,.45,c[-1]+2)[c].astype(f32); e=np.exp(-(p%1)*3.2).astype(f32)*g; z=noise(n,seed+90); z=bp(z,500,5200)*.6+bp(z,2500,9000)*.35; y=y+z*e*rasp*(.25+.75*ld)*np.clip(rp/6500,.3,1.3)
    q=p*2*np.pi; y=y*am+growl*np.clip((rp-1500)/4500,.02,1).astype(f32)*(np.sin(q*.5+1)*.8+np.sin(q)*.6+.35*np.sin(q*.2+2)*np.sin(q)).astype(f32)*(.4+.6*ld)
    if whine: w=np.cumsum(rp/60*7.3)/SR*2*np.pi; y=y+(whine*np.sin(w)+.4*whine*np.sin(2*w)).astype(f32)*np.clip((rp-2500)/3500,0,1)*ld
    d=(drive*np.interp(rp,[900,1800,4200],[.28,.5,1.])).astype(f32); return (np.tanh(y*d)*np.interp(rp,[900,1800,4200],[.9,.95,1.])).astype(f32)/np.tanh(1.)*.33
