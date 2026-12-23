# what the road and the rock face answer. Both cars drive over the same wet road, so they meet the same puddles and the same joints, one after the other;
# the cliff on the right throws everything back 40 to 80 ms later, rock by rock
from engcont import *
WB=2.7; CTL_=1000
TYRE={50:-17,100:-15,200:-12.5,315:-9.5,500:-4.8,630:-3,800:-.5,1000:0,1250:-1,1600:-2.2,2000:-3.2,2500:-3.6,3150:-4.4,4000:-6,5000:-8.2,6300:-11.2,8000:-15.2,10000:-20,12700:-25,16000:-33}
def nz(n,step,seed): r=np.random.default_rng(seed); m=int(n/step)+4; k=np.arange(n)/step; i=k.astype(int); u=k-i; a=r.normal(0,1,m); u=u*u*(3-2*u); return a[i]*(1-u)+a[i+1]*u
class Road:                                         # the road itself, one value every 5 cm
    def __init__(s,L,seed,puddle=(28.,75.),joint=(48.,150.),deep=8.,film=1.):
        r=np.random.default_rng(seed); n=int(L/.05); s.n=n; s.film=film*(1.9*nz(n,140,seed+1)+1.7*nz(n,460,seed+2)+1.5*nz(n,1700,seed+3)); x=14.; s.pud=np.zeros(n)
        while x<L-8: w=r.uniform(1.6,6.5); i=int(x/.05); m=int(w/.05); s.pud[i:i+m]=np.maximum(s.pud[i:i+m],(np.sin(np.linspace(0,np.pi,m))**.35*r.uniform(.45,1.)*deep)[:max(0,n-i)][:m]); x+=w+r.uniform(*puddle)
        s.j=[]; x=30.
        while x<L-8: s.j.append((x,r.uniform(.4,1.))); x+=r.uniform(*joint)
    def wet(s,x): i=np.clip((x/.05).astype(np.int64),0,s.n-1); return s.film[i]+s.pud[i]
def tread(s,g_,seed,n,wheels=4,blocks=58,circ=2.12,rough=.55):    # s: metres along the road at audio rate; the pattern comes round again with every turn, 25 times a second, but no two contacts are equally hard
    r=np.random.default_rng(seed); o=np.zeros((2,n),f32); q=np.arange(0,n,48); sq=s[q]
    for w in range(wheels):
        c=circ*r.uniform(.985,1.015); b=np.cumsum(r.uniform(.72,1.28,blocks)); b=b/b[-1]*c; amp=r.uniform(.45,1.,blocks); R0,R1=int(sq[0]/c),int(sq[-1]/c)+1; p=(np.arange(R0,R1)[:,None]*c+b[None]).ravel(); A=np.tile(amp,R1-R0)*np.clip(1+rough*r.normal(0,1,len(p)),.05,3.)
        k=(p>sq[0])&(p<sq[-1]); t=np.interp(p[k],sq,q)/SR; A=A[k]*np.interp(t*SR,np.arange(0,n,64),g_[::64]); m=len(t); o+=grains(n,t,np.clip(r.lognormal(np.log(1020),.22,m),500,2600),r.uniform(.55,1.1,m),r.uniform(.0008,.0019,m),A,.00015,np.clip((-.5 if w%2 else .5)+r.normal(0,.1,m),-.9,.9),seed+w)
    return o/o.std()
def tyres(road,s,V,g,pan,back,dull,seed,k=dict(roar=1.,hiss=.62,rumble=.55,joint=1.)):    # s: metres along the road, V: m/s, all at audio rate
    n=len(s); q=np.clip(V/52.,0,1.2); wf=road.wet(s); wr=road.wet(s-WB); a=10**(wf/20)*.8+10**(wr/20); a=smo(a,int(.007*SR)).astype(f32)*.55; o=np.zeros((2,n),f32); tex=(1+.42*wander(n,.011,seed+40)+.30*wander(n,.045,seed+41)).astype(f32); tex=np.clip(tex,.15,2.4)
    r=np.random.default_rng(seed); m=int(n/SR*2600); t=np.sort(r.uniform(0,n/SR,m)); ga=np.interp(t*SR,np.arange(0,n,64),(a*q.astype(f32)**1.2)[::64]); dr=grains(n,t,np.clip(r.lognormal(np.log(3600),.45,m),1300,11000),r.uniform(.5,1.3,m),r.uniform(.0006,.0026,m),heavy(r,m,1.3,.10)*ga,.00012,r.uniform(-.8,.8,m),seed+3)
    for c in(0,1):
        w=noise(n,seed+c,'pink'); h=noise(n,seed+7+c,'pink'); hs=bp(h,1900,9500,1); lo=bp(w,480,1350,2)+bp(w,780,1120,2)*.8; rb=bp(noise(n,seed+13+c,'pink'),42,165,1)
        o[c]=lo/lo.std()*tex*k['roar']*q**1.6*(.72+.28*a)+hs/hs.std()*a*k['hiss']*q**1.3*np.clip(.9+.35*back,.4,1.3)+rb/rb.std()*k['rumble']*q*(1+.5*wander(n,.06,seed+60+c))
    if k.get('tread',0): o=o+tread(s,q**1.4*np.ones(n),seed+90,n)*k['tread']*1.6
    o+=dr/dr.std()*k['hiss']*.62*np.clip(.9+.35*back,.4,1.3)
    o=match(o,TYRE)*float(o.std()); o=o/o.std()*1.15
    if dull.max()>0: o=(o*(1-dull)+np.stack([bp(c,None,1700,1) for c in o])*dull).astype(f32)
    for x,A in road.j:                              # a joint in the asphalt: front wheels, then the rear ones
        for ax,ga_ in((0.,1.),(WB,.86)):
            i=int(np.searchsorted(s,x+ax)); 
            if i<=0 or i>=n-SR//4: continue
            T=np.array([0,r.uniform(.0008,.004)]); f=r.uniform(58,86); y=np.zeros((2,SR//4),f32); y+=ticks(SR//4,T+.002,f*np.array([1,1.06]),r.uniform(.030,.048),1.9*A*ga_,.0022,np.array([-.3,.3])); m=26; y+=grains(SR//4,.002+r.exponential(.004,m),r.uniform(260,1500,m),1.2,r.uniform(.003,.010,m),r.uniform(.25,1,m)*A*ga_*.85,.0004,r.uniform(-.5,.5,m),seed+i%999); o[:,i:i+SR//4]+=y*k['joint']*min(float(q[i])**.6,1.)*1.5
    L,R=np.cos((pan+1)*np.pi/4)*1.414,np.sin((pan+1)*np.pi/4)*1.414; return np.stack([o[0]*L*g,o[1]*R*g]).astype(f32)
def mirror(w,shots,t0,t1,D,dif=False):                        # the way from a car to the rock face and back to the camera
    n=int((t1-t0)*CTL)+2; t=t0+np.arange(n)/CTL; r=np.zeros(n); p=np.zeros(n); have=np.zeros(n,bool); cut=[]
    for i in shots:
        s=Shot(i,0.,0.)
        if w not in s.car: continue
        P,f=s.car[w]; f=f/np.linalg.norm(f,axis=1,keepdims=True); l=np.cross(np.array([0,0,1.]),f); l/=np.linalg.norm(l,axis=1,keepdims=True); d=s.M-(P-l*2*D); q=np.linalg.norm(d,axis=1)-(np.linalg.norm(s.M-P,axis=1) if dif else 0); tt=(s.a+s.g)/SR; m=(t>=F0[i-1]/24.)&(t<F0[i]/24.); r[m]=np.interp(t[m],tt,q); p[m]=np.interp(t[m],tt,-(d*s.R).sum(1)/np.linalg.norm(d,axis=1)); have|=m; cut.append(F0[i-1]/24.)
    k=np.flatnonzero(have); r[:k[0]]=r[k[0]]; p[:k[0]]=p[k[0]]; r[k[-1]+1:]=r[k[-1]]; p[k[-1]+1:]=p[k[-1]]; return t,(r if dif else glide(t,r,cut[1:])),glide(t,p,cut[1:])
def speed(w,shots,t0,t1):
    n=int((t1-t0)*CTL)+2; t=t0+np.arange(n)/CTL; v=np.full(n,np.nan)
    for i in shots:
        s=Shot(i,0.,0.)
        if w not in s.car: continue
        P=s.car[w][0]; tt=(s.a+s.g)/SR; q=np.linalg.norm(np.gradient(P,axis=0),axis=1)/np.gradient(tt); q=smo(q,9); m=(t>=F0[i-1]/24.)&(t<F0[i]/24.); v[m]=np.interp(t[m],tt,q)
    k=np.flatnonzero(~np.isnan(v)); v=np.interp(np.arange(n),k,v[k]); return t,np.clip(v,0,62)
def cliff(dry,tau,gain,pan,seed,shots,taps=((0.,1.),(.008,.75),(.019,.62),(.034,.48),(.061,.36)),depth=.75):   # rock by rock: every slab answers a moment later than its neighbour, and only while the car is beside it
    n=len(dry); o=np.zeros((2,n),f32); d=bp(dry,150,3300,1); W=[(1+depth*(1.0*wander(n,.055+.012*j,seed+j)+.55*wander(n,.21,seed+j+20))).clip(0,3.2).astype(f32)*b for j,(a,b) in enumerate(taps)]; ED=[F0[i-1]/24. for i in shots]+[n/SR]; X=.13
    for q in range(len(shots)):                      # at a cut the old echo fades into the new one
        a0,b0=ED[q],ED[q+1]; i=max(int((a0-X)*SR),0); e=min(int((b0+X)*SR),n); x=np.arange(i,e); t=x/SR; w=np.ones(e-i); 
        if q: w*=np.sin(np.clip((t-a0+X)/(2*X),0,1)*np.pi/2)
        if q<len(shots)-1: w*=np.cos(np.clip((t-b0+X)/(2*X),0,1)*np.pi/2)
        ta=np.interp(np.clip(t,a0+.03,b0-.03),np.arange(len(tau))/CTL,tau); k=int(.12*SR); ta=smo(ta,k)
        for j,(a,b) in enumerate(taps):
            z=cub(d,np.clip(x-(ta+a)*SR,2,n-4))*W[j][i:e]*w; p=np.clip(pan[i:e]*.85+(-1)**j*.18,-.95,.95); o[:,i:e]+=np.stack([z*np.cos((p+1)*np.pi/4),z*np.sin((p+1)*np.pi/4)]).astype(f32)
    return (o*gain).astype(f32)
def build_ground(info,S=tuple(range(1,13)),t1=31.75,rk=dict(film=.8,deep=7.),tk=dict(roar=1.,hiss=.52,rumble=.40,joint=.68,tread=.5),echo=True):
    n=int(t1*SR); x=np.arange(n)/SR; t=info['red']['t']; up=lambda q:np.interp(x,np.arange(len(q))/CTL,q); road=Road(1900,71,**rk); out=np.zeros((2,N),f32); ech=np.zeros((2,N),f32)
    _,v=speed('H',S,0.,t1); sH=np.cumsum(v)/CTL+20; lag=np.zeros(len(t)); cut=[]
    for i in S:
        s=Shot(i,0.,0.); P,f=s.car['H']; Q=s.car['R'][0]; e=((P-Q)*f).sum(1); tt=(s.a+s.g)/SR; m=(t>=F0[i-1]/24.)&(t<F0[i]/24.); lag[m]=np.interp(t[m],tt,e); cut.append(F0[i-1]/24.)
    lag[np.flatnonzero(lag)[-1]+1:]=lag[np.flatnonzero(lag)[-1]]; lag=glide(t,lag,cut[1:],.05,.30); sR=np.maximum.accumulate(sH-lag)
    for k,car,s_,sd,D,amp in(('red','H',sH,801,8.5,1.),('black','R',sR,851,11.5,.80)):
        I=info[k]; rr=np.exp(I['lr']); rr=np.maximum(rr,2.6); far=np.clip((rr-22)/110,0,.85); g=(np.minimum(rr,22.)/7.)**-.58*(np.maximum(rr,22.)/22.)**-.55; pn=np.clip(I['p']*.55,-.7,.7); y=tyres(road,up(s_),up(v),up(g).astype(f32),up(pn),up(I['c']),up(far),sd,tk); out[:,:n]+=y*amp
        if not echo: continue
        _,rm,pm=mirror(car,S,0.,t1,D); tau=np.clip(mirror(car,S,0.,t1,D,True)[1]/C0,.010,.13); ge=I['g']*.84*(np.exp(I['lr'])/np.maximum(rm,np.exp(I['lr'])))**.14; dry=(I['z'][:n]/np.maximum(up(I['g']),1e-3)).astype(f32)*(1. if k=='red' else 10**(-6.5/20)); info[k]['mir']=(tau,ge,pm); ech[:,:n]+=cliff(dry,tau,up(ge).astype(f32),up(pm),sd+300,S)
        ty=(y*amp).mean(0)/np.maximum(up(g),1e-3); ech[:,:n]+=cliff(ty.astype(f32),tau,up(ge).astype(f32)*.42,up(pm),sd+400,S,depth=1.)
    fade=np.interp(x,[0,.5,t1-.5,t1],[0,1,1,0]).astype(f32); out[:,:n]*=fade; ech[:,:n]*=fade; return out,ech,road

def last_drive(info,t0=43.75,t1=57.2,seed=911):      # after the slide: rolling home over the same wet road at 30 to 55 km/h
    I=info['red2']; n=int((t1-t0)*SR); x=np.arange(n)/SR; up=lambda q:np.interp(x,np.arange(len(q))/CTL,q); t,v=speed('H',[16,17],t0,t1); c=F0[16]/24.; v=np.where(t<c,v*np.clip((c-.55-t)/.3,0,1),v*np.clip((t-c+.25)/.7,0,1)); k=np.hanning(301); k/=k.sum(); v=np.convolve(np.pad(v,150,'edge'),k,'valid')
    road=Road(400,83,puddle=(9.,30.),joint=(16.,44.),deep=6.5); s_=np.cumsum(v)/CTL+20; rr=np.exp(I['lr'][:len(t)]); g=(np.maximum(rr,4.)/7.)**-.62; q=np.clip(v/11.,0,1.5); y=tyres(road,up(s_),up(np.full(len(v),52.)*np.minimum(q,1.)),up(g).astype(f32),up(np.clip(I['p'][:len(t)]*.5,-.7,.7)),up(I['c'][:len(t)]),up(np.clip((rr-30)/90,0,.6)),seed,dict(roar=.62,hiss=1.,rumble=.45,joint=.8)); return y,int(t0*SR)
