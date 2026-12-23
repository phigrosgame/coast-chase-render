# tyres, steel, stone, glass and fire, made fresh every time
from eng import *
KL=ct.CDLL('/home/claude/chase/snd/sim/libkit.so'); vp=lambda a:a.ctypes.data_as(ct.c_void_p)
def ticks(n,t,f,d,g,at=0.,pan=0.):                  # many damped tones at once: times and decays in seconds
    m=len(t); f_=lambda a:np.broadcast_to(np.asarray(a,np.float64),(m,)); p=(f_(pan)+1)*np.pi/4; q=np.ascontiguousarray(np.stack([np.asarray(t)*SR,f_(f),f_(d),f_(g),f_(at),np.cos(p)*1.414,np.sin(p)*1.414],1),np.float64); L=np.zeros(n,f32);R=np.zeros(n,f32); KL.ticks(vp(L),vp(R),ct.c_long(n),ct.c_long(m),vp(q),ct.c_double(SR)); return np.stack([L,R])
def grains(n,t,f,bw,d,g,at=.0002,pan=0.,seed=1):  # many short bursts of coloured noise
    m=len(t); f_=lambda a:np.broadcast_to(np.asarray(a,np.float64),(m,)); p=(f_(pan)+1)*np.pi/4; q=np.ascontiguousarray(np.stack([np.asarray(t)*SR,np.clip(f_(f),25,18000),f_(bw),f_(d),f_(g),f_(at),np.cos(p)*1.414,np.sin(p)*1.414],1),np.float64); L=np.zeros(n,f32);R=np.zeros(n,f32); KL.grains(vp(L),vp(R),ct.c_long(n),ct.c_long(m),vp(q),ct.c_double(SR),ct.c_uint64(seed)); return np.stack([L,R])
def heavy(r,m,a=1.5,lo=.03):                        # sizes of cracks: many small, few large
    u=r.random(m); return np.clip(lo*(1-u)**(-1/a),0,1.)
def wake(y,seed,d=.6,ms=5.,bw=28.):                 # sound scattered by the torn air behind a fast car: every tone is smeared and flutters
    y=np.atleast_2d(y); n=y.shape[1]; r=np.random.default_rng(seed); o=y*(1-.45*d); x=np.arange(n)
    for k in range(6): tau=(r.uniform(.25,ms)+.22*wander(n,.11,seed*7+k))*1e-3*SR; g=wander(n,1/bw,seed*7+k+20)*d/6**.5*1.25; q=np.clip(x-np.maximum(tau,1),1,n-3); i=q.astype(np.int64); f=(q-i).astype(f32); o=o+np.stack([(c[i]*(1-f)+c[i+1]*f)*g for c in y])
    return o.astype(f32)
def tilt(x,db,f0=1000.):                            # so many dB an octave, above and below f0
    n=x.shape[-1]; F=np.fft.rfft(x); f=np.maximum(np.fft.rfftfreq(n,1/SR),30); return np.fft.irfft(F*(f/f0)**(db/6.02),n).astype(f32)
def match(x,pts,smooth=True):                       # bend the spectrum of x to third-octave levels pts {Hz: dB}
    fc=1000*2.**(np.arange(-15,14)/3); n=x.shape[-1]; X=np.fft.rfft(x); f=np.maximum(np.fft.rfftfreq(n,1/SR),20); P=(np.abs(np.atleast_2d(X))**2).mean(0); L=np.array([10*np.log10(P[(f>=c/2**(1/6))&(f<c*2**(1/6))].sum()+1e-9) for c in fc]); k=sorted(pts); T=np.interp(np.log(fc),np.log(k),[pts[q] for q in k]); g=T-L; g-=g.max(); g=np.maximum(g,-60); g=np.convolve(np.pad(g,1,'edge'),[.25,.5,.25],'valid') if smooth else g; H=10**(np.interp(np.log(f),np.log(fc),g)/20); return np.fft.irfft(X*H,n).astype(f32)
def env(n,pts): return np.interp(np.arange(n)/SR,[p[0] for p in pts],[p[1] for p in pts]).astype(f32)
CRL={63:-9,125:-9,250:-12,500:-12.5,1000:-12.5,2000:-15,4000:-18,8000:-22,12000:-26,16000:-33}                       # how real car crashes spread over the spectrum
def crash(E,seed,sec=1.6,size=1.,metal=1.,glass=.5,plastic=.5,tail=.5,sl=1.):
    """a car body being folded: E 0..1 how hard, sl > 1 slowed down. The body's thump, sheets buckling one after another, cracking plastic, glass, bits falling"""
    r=np.random.default_rng(seed); n=int(sec*sl*SR); dur=(.035+.12*E)*sl; o=np.zeros((2,n),f32)
    # thump: the whole mass is stopped; low, dull, over at once
    m=int(10+8*E); f=r.uniform(42,230,m)*size**-.3/sl; o+=grains(n,r.exponential(.010*sl,m),f,1.1,r.uniform(.018,.055,m)*sl*(1+.7*E),r.uniform(.5,1.,m)*(110/(f*sl+70)),.0025*sl,r.uniform(-.3,.3,m),seed)*2.6*E**.6
    # sheets buckle: the hardest first, hundreds of them, each a tearing snap of its own colour, no two alike
    k=int(520*E+160); t=np.sort(r.gamma(1.25,dur*.62,k)); a=heavy(r,k,1.15,.05)*np.exp(-t/(dur*1.9)); a[0]=1.; t[0]=.0004*sl; f=np.clip(r.lognormal(np.log(1150*size**-.4),.95,k),140,9500)/sl; o+=grains(n,t,f,r.uniform(.7,2.4,k),np.clip(r.lognormal(np.log(.0085),.65,k)*(900/(f*sl))**.35,.0012,.05)*sl,a,.0002*sl,r.uniform(-.75,.75,k),seed+1)*1.5
    # a few sheets ring for a moment, slightly
    k=int(26*metal*(.4+E)); 
    if k: t=r.gamma(1.4,dur*.6,k); q=5; fr=(r.uniform(260,1500,k)[:,None]*np.sort(r.uniform(1,5.5,(k,q)),1)); o+=ticks(n,np.repeat(t,q),np.clip(fr,200,9000).ravel()/sl,(np.clip(r.uniform(.006,.022,k)[:,None]*(700/fr)**.5,.0015,.03)).ravel()*sl,(heavy(r,k,1.2,.06)[:,None]*r.uniform(.2,1,(k,q))).ravel(),0,np.repeat(r.uniform(-.7,.7,k),q))*.30*metal
    k=int(70*plastic*(.4+E))                        # plastic and carbon: dry cracks
    if k: o+=grains(n,r.gamma(1.5,dur*.8,k),r.uniform(1400,6500,k)/sl,r.uniform(1.,2.,k),r.uniform(.0012,.006,k)*sl,heavy(r,k,1.2,.06),.0001,r.uniform(-.8,.8,k),seed+2)*1.1*plastic**.5
    if glass:                                       # a pane goes, then the shards land
        k=int(1500*glass); t=np.concatenate([r.exponential(.030*sl,k//2)+.010*sl,.09*sl+r.gamma(1.6,.15*sl,k-k//2)]); f=np.clip(r.lognormal(np.log(6800),.40,k),2400,16000)/sl; g=heavy(r,k,1.4,.05)*np.exp(-t/(.38*sl)); o+=ticks(n,t,f,r.uniform(.0012,.012,k)*sl,g,0,r.uniform(-.9,.9,k))*.26*glass**.5; o+=grains(n,t,f,1.2,r.uniform(.0008,.004,k)*sl,g,0,r.uniform(-.9,.9,k),seed+3)*.5*glass**.5
    if tail:                                        # loose parts hit the road and hop, each with its own size and stuff
        for j in range(int(4+13*tail*E)):
            t=.10*sl+r.gamma(2.,.15*sl); e=r.uniform(.3,.6); gap=r.uniform(.05,.24)*sl; a=r.uniform(.10,.45)*(.5+E); sz=r.uniform(.4,2.6); pan=r.uniform(-.85,.85); fc=r.uniform(500,2600)/sz**.7; hard=r.random()
            for b in range(7):
                if t>sec*sl-.02 or a<.012: break
                q=int(r.integers(3,7)); o+=grains(n,t+r.exponential(.0035*sl,q),fc*r.uniform(.5,2.2,q)/sl,r.uniform(.6,1.6,q),r.uniform(.002,.012,q)*sl*(1+sz*.3),a*r.uniform(.4,1,q),.0001,pan,seed*31+j*7+b)*.9
                if hard>.55: fr=fc*np.array([1,1.71,2.63,3.9])*r.uniform(.93,1.07,4); o+=ticks(n,np.full(4,t),np.minimum(fr,9000)/sl,r.uniform(.004,.016,4)*sl,a*r.uniform(.2,1,4),0,pan)*.22
                t+=gap*r.uniform(.8,1.2); gap*=e; a*=e
    o=match(np.pad(o,((0,0),(0,int(.15*SR*sl)))),{k_/sl:v for k_,v in CRL.items()})[:,:n]; pk=np.abs(o).max(); o=np.tanh(o/pk*2.4)/np.tanh(2.4); return fade(o,.0002,.05*sl)
def skid(sec,seed,wet=.5,f=960.,pts=None,bend=.045,grit=.5):          # locked tyres: narrow bands of rubber singing, each tyre on its own pitch, never steady; on a wet road part of it is hiss
    n=int(sec*SR); r=np.random.default_rng(seed); o=np.zeros((2,n),f32); lv=env(n,pts) if pts else np.ones(n,f32)
    for w in range(3):
        fw=f*(1+.075*(w-1)+r.normal(0,.02))*(1+bend*wander(n,.16,seed*9+w)+bend*.5*wander(n,.035,seed*9+w+40)); y=np.zeros(n,f32)
        for k,(q,g) in enumerate(((1,1.),(1.17,.55),(1.93,.75),(2.14,.5),(3.05,.25))):
            ph=np.cumsum(fw*q*(1+r.normal(0,.012))*(1+.004*wander(n,.05,seed*77+w*7+k))+q**.5*30*wander(n,.0045,seed*91+w*7+k))/SR*2*np.pi; y+=(np.sin(ph+r.uniform(0,6))*np.exp(.55*wander(n,.045,seed*53+w*7+k)-.15)*g).astype(f32)
        z=noise(n,seed*31+w); z=bp(z,f*.72,f*2.9,2); z/=z.std(); y=y/y.std()+z*grit*(1+.5*wander(n,.02,seed*3+w)); y=y*np.clip(1+.32*wander(n,.022,seed*5+w)+.3*wander(n,.09,seed*5+w+9),.08,2.2)
        p=(-.65,.05,.7)[w]; g_=(1.,.8,.7)[w]; o[0]+=y*np.sqrt(.5*(1-p))*g_; o[1]+=y*np.sqrt(.5*(1+p))*g_
    o/=np.sqrt((o**2).mean())+1e-9
    for c in(0,1):
        z=noise(n,seed*17+c,'pink'); h=bp(z,420,6500,1)*np.clip(1+.4*wander(n,.03,seed+c),.2,2); h/=h.std(); o[c]=o[c]*(1-wet)**.5+h*wet**.5*.8
    return o*lv*.2
def scrape(sec,seed,pts=None,v=51.,post=4.):        # a car body dragged along a guard rail: steel ringing under a rain of small contacts, posts clattering past
    n=int(sec*SR); r=np.random.default_rng(seed); lv=env(n,pts) if pts else np.ones(n,f32); m=int(sec*2600); t=np.sort(r.random(m))*n; x=np.zeros(n,f32); np.add.at(x,t.astype(int),(heavy(r,m,1.3,.03)*r.choice([-1,1],m)).astype(f32)); x=x*np.clip(1+.40*wander(n,.05,seed+1)+.3*wander(n,.009,seed+2),.1,3)+noise(n,seed+3)*.035; x*=lv
    hop=256; H=n//hop+2; nm=72; f0=np.sort(r.lognormal(np.log(1500),.95,nm)); f0=np.clip(f0,140,9800); F=np.zeros((nm,H),f32);A_=np.zeros((nm,H),f32); tt=np.arange(H)*hop/SR
    for k in range(nm): F[k]=f0[k]*(1+.035*np.interp(tt,np.arange(0,sec+.3,.11),r.normal(0,1,len(np.arange(0,sec+.3,.11))))); A_[k]=np.clip(.7+.35*np.interp(tt,np.arange(0,sec+.3,.07),r.normal(0,1,len(np.arange(0,sec+.3,.07)))),.02,2)*(f0[k]/1000)**-.15
    o=np.zeros((2,n),f32)
    for c in(0,1): y=np.zeros(n,f32); KL.bank(vp(np.ascontiguousarray(x)),vp(y),ct.c_long(n),nm,vp(np.ascontiguousarray(F)),vp(np.ascontiguousarray(np.roll(A_,c*7,1))),vp((r.uniform(.003,.020,nm)*(800/f0)**.3).astype(f32)),hop,ct.c_double(SR)); o[c]=y
    o/=np.sqrt((o**2).mean())+1e-9; 
    for c in(0,1): z=noise(n,seed*3+c,'pink'); z=bp(z,250,7500,1); o[c]+=z/z.std()*.9*lv*np.clip(1+.5*wander(n,.02,seed+9+c),.1,2.5)
    for k in range(4):                               # now and then the edge catches and shrieks
        f_=r.uniform(1500,2300)*(1,1.63,2.35,3.1)[k]*(1+.05*wander(n,.13,seed*7+k)+.012*wander(n,.02,seed*7+k+9)); g_=np.clip(wander(n,.10,seed*11+k)-.25,0,2.5)*lv; w_=np.sin(np.cumsum(f_+90*wander(n,.0022,seed*13+k))/SR*2*np.pi)*g_*(1.,.8,.6,.4)[k]*.9; p=r.uniform(-.1,.6); o[0]+=(w_*np.sqrt(.5*(1-p))).astype(f32); o[1]+=(w_*np.sqrt(.5*(1+p))).astype(f32)
    t=r.uniform(0,.05); T=[]
    while t<sec: T.append(t); t+=post/v*r.uniform(.6,2.4)
    for u in T: a=r.uniform(.3,1.)*float(lv[min(int(u*SR),n-1)]); q=9; f=r.uniform(140,420)*np.sort(r.uniform(1,9,q)); o+=ticks(n,np.full(q,u),f,r.uniform(.004,.016,q),a*r.uniform(.4,1,q)*.7,0,r.uniform(-.2,.5)); o+=grains(n,np.full(4,u)+r.exponential(.002,4),r.uniform(180,2600,4),1.4,r.uniform(.004,.018,4),a*r.uniform(.4,1,4)*2.,.0004,r.uniform(-.2,.5),seed*77+int(u*1e4))
    return match(np.pad(o,((0,0),(0,int(.1*SR)))),{63:-24,125:-17,200:-15,400:-12,630:-12,1000:-12,2000:-12.5,3000:-13,4000:-15,8000:-21,12000:-27,16000:-36})[:,:n]*1.
def drum(E,seed,sec=1.3,size=1.,sl=1.):             # an empty steel drum hitting the road: a dull boom with a clatter on top
    r=np.random.default_rng(seed); n=int(sec*SR); q=44; f=np.sort(r.lognormal(np.log(520),.95,q)).clip(85,7000)/size; o=ticks(n,r.exponential(.0012,q),f,np.clip(.10*(150/f)**.6*r.uniform(.4,1.2,q),.003,.13),r.uniform(.2,1,q)*(f/200)**-.45,0,r.uniform(-.3,.3,q)); o/=np.abs(o).max(); k=60; t=r.gamma(1.1,.012,k); o+=.9*grains(n,t,r.uniform(140,3800,k),r.uniform(.8,2,k),r.uniform(.003,.030,k),heavy(r,k,1.2,.08),.0002,r.uniform(-.4,.4,k),seed+3)
    t=.05; g=r.uniform(.09,.2); a=.4
    while t<sec-.1 and a>.04: o+=a*np.pad(o[:,:n-int(t*SR)],((0,0),(int(t*SR),0)))*.0+a*grains(n,t+r.exponential(.004,9),r.uniform(160,3000,9),1.2,r.uniform(.004,.022,9),r.uniform(.3,1,9),.0002,r.uniform(-.4,.4),seed+int(t*1e4)); t+=g; g*=r.uniform(.5,.85); a*=.55
    o+=crash(.12+.25*E,seed+5,sec,1.2,.6,0.,0.,0.)[:, :n]*.8; return o/np.abs(o).max()
def cone(E,seed):                                   # a hollow plastic cone knocked away: a dull slap, a scuff, no note
    r=np.random.default_rng(seed); n=int(.5*SR); k=34; t=r.exponential(.004,k); f=np.clip(r.lognormal(np.log(520),.8,k),110,5200); o=grains(n,t,f,r.uniform(1.,2.2,k),np.clip(r.lognormal(np.log(.0075),.5,k),.002,.024),heavy(r,k,1.1,.12),.0003,r.uniform(-.25,.25,k),seed); q=5; f=r.uniform(190,330)*np.array([1,1.7,2.9,4.3,6.1])*(1+r.normal(0,.05,5)); o+=ticks(n,np.zeros(q)+.0008,f,r.uniform(.004,.012,q),r.uniform(.2,.6,q))*.30
    m=int(r.integers(5,14)); o+=grains(n,.03+r.gamma(1.6,.07,m),r.uniform(500,4200,m),1.6,r.uniform(.003,.014,m),r.uniform(.05,.3,m),.0004,r.uniform(-.5,.5,m),seed+5); return fade(o/np.abs(o).max(),.0001,.05)
def fire_(sec,seed,size=1.):                        # roar of the draught and crackle of what burns, nothing loops
    n=int(sec*SR); r=np.random.default_rng(seed); o=np.zeros((2,n),f32)
    for c in(0,1):
        a=np.clip(1+.34*wander(n,.13,seed+c)+.26*wander(n,.045,seed+c+5)+.16*wander(n,.013,seed+c+9),.12,3); z=noise(n,seed+20+c,'brown'); p=noise(n,seed+30+c,'pink'); o[c]=bp(z,32/size,240/size)*a*1.2+bp(p,180/size,1100/size,1)*a**1.6*.40+bp(p,1500,7000,1)*a**2*.07
    o/=np.sqrt((o**2).mean()); k=int(sec*38); t=np.sort(r.random(k))*sec; cl=int(sec*5); t=np.concatenate([t]+[r.random()*sec+r.exponential(.045,int(r.integers(2,9))) for _ in range(cl)]); k=len(t); q=3
    o+=grains(n,t,np.clip(r.lognormal(np.log(2600),.75,k),300,14000),r.uniform(1.4,3.,k),np.clip(r.lognormal(np.log(.0016),.75,k),.0003,.012),heavy(r,k,1.2,.05),.00005,r.uniform(-.8,.8,k),seed+77)*7.; return o
def boom(seed,sec=6.,size=1.):                      # fuel going up: the tank bursts, the ball of fire pushes the air away, rolls, and the cliff answers
    n=int(sec*SR); r=np.random.default_rng(seed); t=np.arange(n)/SR; o=np.zeros((2,n),f32); x=np.zeros((2,n),f32)
    a=(1-t/.0045)*np.exp(-t/.0045)*2.2; x+=a.astype(f32); y=(t/.045)*np.exp(1-t/.045)-.55*(t/.16)*np.exp(1-t/.16); x+=(y*1.3).astype(f32)*[[1],[1]]; f=24+46*np.exp(-t*5.5); x+=(np.sin(np.cumsum(f)/SR*2*np.pi)*np.exp(-t*2.3)*np.clip(t/.008,0,1)*1.25).astype(f32)
    for c in(0,1):
        g=np.clip(1+.42*wander(n,.075,seed+c)+.34*wander(n,.024,seed+c+3)+.2*wander(n,.008,seed+c+6),.06,3); s=0
        for lo,hi,gn,dc,at in((28,110,1.5,1.05,.018),(80,320,1.35,.62,.010),(250,900,1.0,.34,.005),(700,2600,.72,.19,.002),(2200,9500,.5,.085,.0008)):
            z=bp(noise(n,seed*5+c*31+int(lo)),lo,hi); z/=z.std(); s=s+z*gn*(np.exp(-t/dc)+.12*np.exp(-t/(dc*3.2)))*np.clip(t/at,0,1)
        x[c]+=s*g*.55
    x=np.tanh(x*1.5)/1.2; o+=x
    for d,g,h in((.071,.42,2600),(.118,.30,1900),(.21,.26,1300),(.37,.20,900),(.62,.15,650),(.98,.10,480)):                                       # answers from the rock, each duller
        i=int(d*SR); e=np.stack([bp(c,None,h) for c in x]); k=int(.02*SR); e=np.stack([oaconvolve(c,r.standard_normal(k)*np.exp(-np.arange(k)/(k*.4))/k**.5*.9)[:n] for c in e]); o[:,i:]+=(e[::(1 if r.random()<.5 else -1)][:,:n-i]*g).astype(f32)
    return fade(o/np.abs(o).max(),.0001,.5)
def cone2(E,seed,size=1.,smack=1.,ring=1.):          # a traffic cone struck by a car: the crack of hard plastic, then the hollow shell answers. A shell has dozens of notes close together, strongest between 450 and 1200 Hz, gone in a tenth of a second; after a real recording of a struck plastic bucket
    r=np.random.default_rng(seed); n=int(.95*SR); k=int(30+26*E); t=np.sort(r.exponential(.0016,k)); t[0]=0; o=grains(n,t+.0004,np.clip(r.lognormal(np.log(2100),.6,k),700,9500),r.uniform(.8,2.,k),r.uniform(.0010,.0050,k),heavy(r,k,1.2,.12),.00006,r.uniform(-.35,.35,k),seed)*.60*smack*E**.5
    def shell(m,at,g,sp): 
        f=np.sort(np.exp(r.uniform(np.log(300),np.log(2300),m)))/size; c=720/size; A=np.exp(-.5*(np.log(f/c)/np.where(f<c,.42,.50))**2)*r.lognormal(0,.55,m); d=ring*.052*(600/np.maximum(f,330))**.75*r.uniform(.6,1.35,m); return ticks(n,at+r.uniform(0,sp,m),f,d,A*g,.0009,np.clip(r.normal(0,.35,m),-.8,.8))
    b=shell(74,.0006,.20,.0045); m=36; b+=grains(n,.0006+r.gamma(1.3,.009,m),np.clip(r.lognormal(np.log(760/size),.36,m),320,2200),r.uniform(.5,1.1,m),r.uniform(.006,.024,m),heavy(r,m,1.3,.15)*.42,.0006,r.uniform(-.4,.4,m),seed+9); b+=ticks(n,np.array([.0006,.001]),np.array([r.uniform(118,165),r.uniform(170,215)])/size,np.array([.030,.026]),np.array([.55,.35]),.002)
    q=np.arange(n)/SR; w=q+.0016*E*(1-np.exp(-q/.014)); x=w*SR; i=np.clip(x.astype(int),0,n-2); g=(x-i).astype(f32); o+=np.stack([c[i]*(1-g)+c[i+1]*g for c in b])        # it is squashed at first, so the tone starts high and settles
    ta=0
    for j in range(int(r.integers(1,4))):            # it slaps against the bonnet once or twice on its way over the car
        ta+=r.uniform(.035,.095); a=.50*.55**j*r.uniform(.6,1.2); kk=10; o+=grains(n,ta+r.exponential(.0014,kk),r.uniform(700,3400,kk),1.4,r.uniform(.0014,.006,kk),r.uniform(.3,1,kk)*a*.5,.0001,r.uniform(-.4,.4,kk),seed+50+j)+shell(30,ta,.20*a,.004)
    return fade(o/np.abs(o).max(),.00005,.12)
def walk(n,slow,seed): r=np.random.default_rng(seed); m=int(n/SR/slow)+4; return np.interp(np.arange(n)/SR/slow,np.arange(m),r.normal(0,1,m)).astype(f32)
def singing(n,f,bw,seed,fm=.02,rate_=.02):           # one narrow band of noise around f Hz, trembling: steel that is rubbed
    r=np.random.default_rng(seed); q=8; m=n//q+4; b=[np.convolve(r.normal(0,1,m),np.hanning(max(int(SR/q/bw),3)),'same') for _ in(0,1)]; b=[np.interp(np.arange(n)/q,np.arange(m),v) for v in b]; ph=np.cumsum(f*(1+fm*walk(n,rate_,seed+1)+.6*fm*walk(n,.17,seed+2)))/SR*2*np.pi; y=b[0]*np.cos(ph)-b[1]*np.sin(ph); return (y/y.std()).astype(f32)
def screech(sec,seed,pts,fs=(1480,2140,3050,4370,6100),grit=.55,low=.35,bw=70,posts=0.):    # steel dragged over steel under load: a few loud notes that shudder and jump, grit on top, the body rumbling below
    n=int(sec*SR); r=np.random.default_rng(seed); e=env(n,pts); o=np.zeros((2,n),f32); stick=np.clip(1+.75*walk(n,.028,seed+3)+.45*walk(n,.010,seed+4),.05,3.)
    for k,f in enumerate(fs): f=f*r.uniform(.95,1.06); a=(1.,.95,.75,.5,.28,.2)[k]*np.clip(.75+.7*walk(n,.11,seed+20+k),.03,2.4); y=singing(n,f*(1+.05*walk(n,.35,seed+30+k)),bw*(1+.4*k),seed+40+k)*a; p=np.clip(r.normal(0,.18),-.4,.4); o+=np.stack([y*(1-p*.5),y*(1+p*.5)])
    o=np.tanh(o*stick*.55)*1.3
    for c in(0,1): z=noise(n,seed+60+c); g=bp(z,2400,9500,1)*np.clip(1+.8*walk(n,.006,seed+70+c),0,4)*grit; l=bp(noise(n,seed+80+c,'pink'),110,420,1); o[c]+=g/ (z.std()+1e-9)*.55+l/l.std()*low*np.clip(1+.6*walk(n,.05,seed+90+c),.1,3)
    if posts:                                        # the posts go by: a clank each, never quite in step
        t=np.cumsum(r.uniform(.85,1.18,int(sec*posts)+4)/posts); t=t[t<sec-.03]; m=7; tt=np.repeat(t,m)+r.uniform(0,.002,len(t)*m); f=r.uniform(420,3600,len(tt)); o+=ticks(n,tt,f,np.clip(.030*(900/f)**.5,.004,.05),r.uniform(.2,1,len(tt))*np.repeat(r.uniform(.4,1.,len(t)),m)*1.1,.0004,r.uniform(-.4,.4,len(tt)))
    return (o*e).astype(f32)
def clack(seed,size=1.,hard=1.,clatter=1.):          # thin hard plastic struck at speed: nearly all of it above 1 kHz, over in a few hundredths; then it skitters away, end over end
    r=np.random.default_rng(seed); n=int(.62*SR); o=np.zeros((2,n),f32)
    def one(t0,a,k,lo=1.):
        m=int(26*k)+6; tt=t0+r.exponential(.0014,m); tt[0]=t0; x=grains(n,tt,np.clip(r.lognormal(np.log(3900*lo),.48,m),1300,11000),r.uniform(.7,1.7,m),r.uniform(.0007,.0036,m),heavy(r,m,1.2,.15),.00004,r.uniform(-.35,.35,m),int(r.integers(1e6)))*1.0*hard
        m=34; f=np.exp(r.uniform(np.log(900),np.log(4600),m))/size*lo; A=np.exp(-.5*(np.log(f/(1750/size))/.52)**2)*r.lognormal(0,.5,m); x+=ticks(n,t0+r.uniform(0,.0016,m),f,.020*(1700/np.maximum(f,900))**.6*r.uniform(.6,1.4,m),A*.20,.0003,np.clip(r.normal(0,.35,m),-.8,.8))
        m=8; f=r.uniform(430,820,m)/size; x+=ticks(n,t0+r.uniform(0,.002,m),f,r.uniform(.010,.020,m),r.uniform(.3,1,m)*.085,.0008,r.uniform(-.3,.3,m)); return x*a
    o+=one(.0005,1.,1.)
    if clatter: t=.0; 
    for j in range(int(r.integers(1,4)) if clatter else 0): t+=r.uniform(.055,.17); o+=one(t,clatter*.30*.7**j*r.uniform(.4,1.2),.4,r.uniform(.72,1.25))
    m=9; o+=grains(n,.012+r.uniform(0,.03)+r.exponential(.002,m),r.uniform(170,420,m),1.2,r.uniform(.004,.011,m),r.uniform(.3,1,m)*.16,.0008,r.uniform(-.2,.2,m),seed+99)    # the rubber foot slaps the road
    o=np.stack([bp(c,240,None,1) for c in o]); o=np.tanh(1.8*o/np.abs(o).max()); return fade(o/np.abs(o).max(),.00003,.06)
def crumble(sec,seed,pts,lo=170,hi=2600,dens=80,slow=1.,fc=780,fine=1.,tail=1.15,least=.05):    # concrete breaking and falling apart in slow motion: cracks of every size, the big ones rare
    n=int(sec*SR); r=np.random.default_rng(seed); e=env(n,pts); m=int(sec*dens); t=np.sort(r.uniform(0,sec,m*3)); t=t[r.random(len(t))<np.interp(t,np.arange(n)/SR,e/e.max())]; k=len(t); a=heavy(r,k,tail,least); f=np.clip(r.lognormal(np.log(fc),.72,k)*(1.25-.6*a),lo,hi*1.6); o=grains(n,t,f,r.uniform(.7,1.9,k),np.clip(r.lognormal(np.log(.011),.6,k),.002,.06)*slow*(700/f)**.35,a*np.interp(t,np.arange(n)/SR,e),.0006*slow,r.uniform(-.85,.85,k),seed+1); big=np.flatnonzero(a>.35)[:40]
    for i in big: q=int(r.integers(6,16)); o+=grains(n,t[i]+r.exponential(.018*slow,q),r.uniform(220,1900,q),r.uniform(.7,1.6,q),r.uniform(.006,.03,q)*slow,r.uniform(.2,1,q)*a[i]*.6*e[min(int(t[i]*SR),n-1)],.0008,np.clip(r.normal(0,.5,q),-.9,.9),seed+7+int(i))
    for c in(0,1): z=noise(n,seed+30+c,'pink'); d=bp(z,300,2300,1); o[c]+=d/d.std()*.035*fine*e*np.clip(1+.9*walk(n,.07,seed+40+c),0,3)       # dust and small stuff
    return o.astype(f32)
def groan(sec,seed,pts,fs=(210,330,470,690,980,1420,2050)):    # sheet metal and frame tearing slowly: low notes that bend, crack and let go
    n=int(sec*SR); r=np.random.default_rng(seed); e=env(n,pts); o=np.zeros((2,n),f32); x=np.arange(n)/n
    for k,f in enumerate(fs): g=f*r.uniform(.93,1.08)*2**(r.uniform(-.55,.12)*x+.10*walk(n,.33,seed+k)); a=np.clip(.35+1.0*walk(n,.13,seed+10+k),0,2.6)*(.9,1.,1.,.85,.6,.45,.3)[k]; y=singing(n,g,26+.05*f,seed+20+k,.012,.03)*a*np.clip(1+.8*walk(n,.022,seed+30+k),.05,3); p=r.uniform(-.6,.6); o+=np.stack([y*np.sqrt(.5*(1-p)),y*np.sqrt(.5*(1+p))])
    return (np.tanh(o*.5)*1.4*e).astype(f32)

def drum2(E,seed,size=1.,sec=1.5):                   # an empty steel drum dropped on the road: the lid claps, then the hollow body booms and rings on, and it bounces
    r=np.random.default_rng(seed); n=int(sec*SR); o=np.zeros((2,n),f32); q=30; f=np.sort(np.r_[r.uniform(88,130),r.uniform(165,235),np.exp(r.uniform(np.log(240),np.log(2600),q-2))])/size; d=np.clip(.26*(150/f)**.55*r.uniform(.6,1.3,q),.02,.34); a=r.uniform(.35,1,q)*(f/170)**-.42; a[:2]=1.25,1.0
    def one(t,g): 
        x=ticks(n,t+r.exponential(.0010,q),f*r.uniform(.995,1.005,q),d,a*g*r.uniform(.7,1.2,q),.0006,np.clip(r.normal(0,.3,q),-.7,.7)); m=26; return x+grains(n,t+r.exponential(.0022,m),np.clip(r.lognormal(np.log(1500),.7,m),250,7000),r.uniform(.8,1.8,m),r.uniform(.0015,.010,m),heavy(r,m,1.2,.12)*g*1.1,.0002,r.uniform(-.4,.4,m),seed+int(t*1e4))
    o+=one(.0004,1.); t=0.; g=r.uniform(.16,.30)*(.6+.6*E); a_=.42
    while t+g<sec-.2 and a_>.06: t+=g; o+=one(t,a_); g*=r.uniform(.55,.8); a_*=.5
    return fade(o/np.abs(o).max(),.0001,.12)
