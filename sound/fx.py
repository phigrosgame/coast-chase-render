# everything that is not an engine, on the frames of the film. Real recordings are used once each, never twice; the rest is made for its one moment
from kit import *; from scene import Shot,road_z,put,G,F0,FPS,LEN,N,rms,db; import pickle
EV=pickle.load(open('/home/claude/chase/snd/mix/ev.pkl','rb')); R=np.random.default_rng(2)
B={k:np.zeros((2,N),f32) for k in('tyre','skid','hit','far','fire','amb','low')}; USED=[]
def lev(x,L,w=.05):                                 # set the loudest 50 ms to L dB full scale
    m=max(int(w*SR),1); p=np.convolve((np.atleast_2d(x)**2).mean(0),np.ones(m)/m,'same').max(); return x*(10**(L/20)/np.sqrt(p+1e-12))
def at(bus,x,frame,g=1.,pan=0.):
    x=np.atleast_2d(x); x=np.stack([x[0],x[-1]]) if len(x)<3 else x; a=int(round(frame/FPS*SR)); L,Rr=np.cos((pan+1)*np.pi/4)*1.414,np.sin((pan+1)*np.pi/4)*1.414; j=max(-a,0); a=max(a,0); m=min(x.shape[1]-j,N-a)
    if m>0: B[bus][0,a:a+m]+=x[0,j:j+m]*g*L; B[bus][1,a:a+m]+=x[1,j:j+m]*g*Rr
def rec(f,ss=0.,t=None,r=1.,lo=None,hi=None,out=.05):    # a recording, once in the whole film
    key=(f,round(ss,2)); assert key not in USED,key; USED.append(key); x=load(f); x=x[int(ss*SR):]; x=x[:int(t*SR)] if t else x; a=np.abs(x); i=int(np.argmax(a>a.max()*.22)); x=x[max(i-int(.003*SR),0):]; x=rate(x,r) if r!=1 else x; x=bp(x,lo,hi) if lo or hi else x; return fade(x/np.abs(x).max(),.0004,out)
def tiltb(y): return np.stack([shelf(shelf(c,170,-5),420,3.5,True) for c in y])                                   # weight where the ear hears it, not only where the floor shakes
def rate2(x,r): return np.stack([rate(c,r) for c in x])
def stack(n,*xs):                                   # sum of layers (sound, level) in one piece of n seconds
    o=np.zeros((2,int(n*SR)),f32)
    for x,g in xs: x=np.atleast_2d(x); x=np.stack([x[0],x[-1]]); m=min(x.shape[1],o.shape[1]); o[:,:m]+=lev(x[:,:m],0.)*10**(g/20)
    return o
def sub(sec,f0,f1,dec=4.,dr=1.6): n=int(sec*SR); t=np.arange(n)/SR; f=f1+(f0-f1)*np.exp(-t*6/sec); return np.tanh(np.sin(np.cumsum(f)/SR*2*np.pi)*np.exp(-t*dec/sec)*np.clip(t/.004,0,1)*dr)/np.tanh(dr)
def swish(sec,peak,lo,hi,w,seed,skew=1.): n=int(sec*SR); t=np.arange(n)/SR; e=np.where(t<peak,np.exp(-((t-peak)/w)**2),np.exp(-((t-peak)/(w*skew))**2)); return np.stack([bp(noise(n,seed+c,'pink'),lo,hi,1)*e for c in(0,1)]).astype(f32)
GV='/home/claude/chase/snd/git3/gv/frontend/public/audio/'; KP='/home/claude/chase/snd/git3/kimp/**/impactGeneric_light_*.ogg'
u_=lambda x,g:x/np.abs(x).max()*10**(g/20)
def drag(sec,seed,pts,ra=1.,rb=1.,oa=0.,ob=0.,a=0.,b=-2.,ring=-6.,body=-15.):    # steel dragged over steel or stone: two real recordings of scraped metal, the ring of a rail under a rain of contacts, and a car's body rumbling behind it
    n=int(sec*SR); o=np.zeros((2,n),f32); w=lambda x:np.stack([x,np.r_[np.zeros(400,f32),x[:-400]]])
    for f,r,g,of in(('fork-scrape.flac',ra,a,oa),('brake-grind.flac',rb,b,ob)):
        y=rate(load(GV+f),r); y=y[int(of*SR)%len(y):]; k=min(len(y),n); y=fade(np.stack([y[:k]]*2),.004,.05)[0]; o[:,:k]+=w(u_(y,g))
        if k<n-2400: y=rate(load(GV+f),r*.89); j=k-int(.05*SR); m=min(len(y),n-j); y=fade(np.stack([y[:m]]*2),.05,.05)[0]; o[:,j:j+m]+=w(u_(y,g))
    y=scrape(sec,seed,((0,1),(sec,1)),45.)[:,:n]; o[:,:y.shape[1]]+=u_(y,ring); z=np.stack([bp(noise(n,seed+c,'pink'),130,520,1) for c in(0,1)])*np.clip(1+.6*walk(n,.09,seed+5),.1,3); o+=u_(z,body); return (np.tanh(1.8*o/np.abs(o).max())*env(n,pts)).astype(f32)
if __name__=='__main__':
    # ------------------------------------------------ tyres on a wet road and the wind of speed, computed for every camera
    for i in list(range(1,13))+[16,17]:
        s=Shot(i); s.zr=road_z(i); y=np.zeros((2,s.n),f32); n=s.n+SR
        for w in s.car:
            if i>13 and w=='R': continue
            P=G['%s%d'%(w,i-1)]; T=G['T%d'%(i-1)]; v=np.linalg.norm(np.gradient(P,axis=0),axis=1)/np.maximum(np.gradient(T),1e-5); u=np.clip((s.t*FPS-F0[i-1])*4,0,len(v)-1); v=np.interp(u,np.arange(len(v)),v); v=np.pad(v,(0,SR),'edge')
            for k,x in enumerate((1.35,-1.35)):
                z=noise(n,i*100+k*7+ord(w),'pink'); q=bp(z,650,1500,1)*1.5+bp(z,90,330,1)*(1+.6*wander(n,.045,i*9+k))*1.1+bp(noise(n,i*100+k*7+ord(w)+1,'pink'),1800,6500,1)*.7*(1+.35*wander(n,.03,i*11+k)); q=(q/q.std()*1.6*(np.clip(v,0,60)/52)**2.2).astype(f32); y+=s.hear(w,q,s.t[0]-.6,(x,.6*(-1)**k,.12),beam=.2,ground=0.,cliff=.12)
        put(B['tyre'],y,s.a)
        if i in(2,3,4,5,6,7,8,9,11):                 # the camera itself flies through the air
            z=np.stack([bp(noise(s.n,i*300+c,'pink'),45,480,1)*np.clip(1+.45*wander(s.n,.11,i*31+c)+.3*wander(s.n,.03,i*37+c),.05,3)*1.+bp(noise(s.n,i*300+c+5,'pink'),700,3600,1)*np.clip(1+.4*wander(s.n,.05,i*41+c),.1,3)*.30 for c in(0,1)]); put(B['tyre'],z*(.30,.42,.50,.50,.75,.5,.38,.5,.38)[(2,3,4,5,6,7,8,9,11).index(i)],s.a)
    # the pass in the first shot: water thrown at the camera
    at('far',lev(swish(.7,.24,300,6500,.06,71,2.6),-18.5),103-.24*24,1.,.30); at('far',lev(swish(.8,.26,240,6000,.07,77,2.8),-17.5),105.8-.26*24,1.,.40)
    for x_,t in((.5,1.),):pass
    # second 16: a hand's breadth from the red tail the black car's driver lifts and stabs the brake: the turbos sigh, the front tyres chirp, nothing touches
    n=int(.42*SR); t=np.arange(n)/SR; r_=np.random.default_rng(61); y=np.stack([bp(noise(n,611+c),1500,8200,1) for c in(0,1)])*(np.exp(-t/.085)*(1-np.exp(-t/.045)))*(1+.55*np.sin(2*np.pi*np.cumsum(31-28*t)/SR)*np.exp(-t/.16)); at('skid',lev(y.astype(f32),-18.5),383.6,1.,-.05); at('skid',lev(skid(.62,52,.40,1290,((0,0),(.09,.8),(.16,1.),(.34,.55),(.62,0))),-19.),384.2,1.,.12)
    # ------------------------------------------------ rammed from behind
    at('hit',lev(stack(1.7,(crash(.52,101,1.6,1.,1.,.10,.9,.6),0),(rec('g_crash_light_2.ogg'),-5),(rec('dp_car-thud.mp3'),-5),(crash(.42,103,.7,.55,1.6,.2,1.3,.2),-1)),-8.6),420.2,1.,.05); at('hit',lev(drag(.44,171,((0,.2),(.05,1),(.3,.7),(.44,0)),.92,1.05),-15.5),421.2,1.,.05); at('low',lev(sub(.6,74,36),-15),420.2); at('skid',lev(skid(.62,21,.30,1040,((0,0),(.05,1.),(.35,.7),(.62,0))),-19),424,1.,-.1)
    # door against door, twice, not the same twice
    at('hit',lev(stack(1.2,(crash(.30,111,1.1,.9,1.2,0.,.7,.3),0),(rec('rs_car2.ogg',r=1.1),-6)),-11.),479.8,1.,-.05); at('hit',lev(drag(.26,172,((0,.3),(.04,1),(.26,0)),1.12,.95,.35,.2),-20),480.6,1.,.0); at('low',lev(sub(.45,80,42),-19),479.8); at('skid',lev(skid(.5,23,.35,1180,((0,0),(.06,1.),(.3,.6),(.5,0))),-21),481.5,1.,.15)
    at('hit',lev(stack(1.5,(crash(.42,112,1.4,1.1,.8,.25,.9,.6),0),(rec('g_crash_light_3.ogg',r=.92),-6)),-10.),509.9,1.,.05); at('hit',lev(drag(.50,173,((0,.3),(.05,1),(.3,.6),(.50,0)),1.05,1.1,.6,.5),-16.5),510.8,1.,.0); at('low',lev(sub(.5,70,36),-17),509.9); at('skid',lev(skid(.7,24,.30,930,((0,0),(.05,1.),(.4,.8),(.7,0))),-19.5),511.5,1.,-.2)
    # along the guard rail, which lies on the left of the picture
    at('hit',lev(stack(1.,(crash(.36,121,.9,.7,1.7,0.,.5,.3),0),(rec('g_crash_clank_1.ogg',r=.72),-5)),-12.),537.,1.,-.62)
    at('hit',lev(drag(1.95,122,((0,.5),(.10,1.),(.45,.75),(.7,1.05),(1.1,.75),(1.45,.95),(1.75,.5),(1.95,0.)),.94,1.02,0.,0.,-2.,-3.,0.,-15.),-17.5),537.6,1.,-.66); at('hit',lev(screech(1.8,123,((0,.3),(.1,1.),(.5,.6),(.75,1.),(1.2,.5),(1.5,.8),(1.8,0)),(1510,2230,3020,4120,5900),.5,.1,115),-21.5),538.2,1.,-.66)
    r_=np.random.default_rng(23)
    for u in(3.1,7.4,13.9,18.6,27.2,33.5): at('hit',lev(crash(.10,330+int(u*10),.4,.45,2.2,0.,.2,0.),-20+r_.uniform(-3,2)),537.5+u,1.,-.7)
    # ------------------------------------------------ cones, two shots
    # thin hard plastic, hit by a bumper at 180 km/h: a clack, a short hollow answer (five real knocks on light plastic, slowed), then the thing skitters away end over end
    import glob
    KG=[load(p) for p in sorted(glob.glob(KP,recursive=True))]
    def pc(k,rt,size,pok=-3.):
        c=u_(clack(900+k,size),0.); n=c.shape[1]; y=KG[(k*2+1)%5]; q=np.abs(y); y=y[max(int(np.argmax(q>q.max()*.15))-24,0):]; y=rate(y,rt)[:n]; c[:,:len(y)]+=u_(y,pok); a=cone2(1.,700+k,size,.6,.40)[:,:n]; c[:,:a.shape[1]]+=u_(a,pok-3.); c=np.tanh(1.7*c/np.abs(c).max()); c=fade(np.stack([bp(np.asarray(v,f32),190,None,1) for v in c]),.00003,.06); m=int(.03*SR); y=np.stack([bp(np.asarray(v,f32),280,9000,1) for v in c]); return c/np.sqrt(np.convolve((y**2).mean(0),np.ones(m)/m,'same').max())
    CT=[660+c+d for c,d in zip(EV['cones11'],(0,.4,-.3,.5,0))]+[720+c+d for c,d in zip(EV['cones12'],(.4,0,-.4,.2,.3,0))]+[750.7]                  # the last one stands right at the wall
    for k,(c,L_,rt,sz) in enumerate(zip(CT,(-15.,-16.8,-15.4,-16.4,-15.,-16.8,-16.4,-15.4,-14.2,-12.4,-10.4,-11.2),(.62,.70,.56,.76,.66,.60,.72,.58,.67,.55,.63,.69),(1.05,.92,1.12,.97,1.2,.95,1.1,1.,.88,1.08,.98,1.14))): at('hit',pc(k,rt,sz)*10**(L_/20),c,1.,R.uniform(-.4,.35))
    np.save('cone_t.npy',np.array(CT))
    # locked brakes: from the first bite to the wall, and time itself slowing down
    y=skid(1.75,31,.10,900,((0,0),(.10,.55),(.35,.8),(1.0,1.),(1.75,1.15)),.035,.6); n=y.shape[1]; a=int(1.25*SR); q=np.arange(int(.40*SR))/SR; rr=np.maximum(1-(q/.40)**.8*.88,.1); pos=a+np.cumsum(rr); pos=np.clip(pos,0,n-2); j=pos.astype(int); f=(pos-j).astype(f32); tail=np.stack([(c[j]*(1-f)+c[j+1]*f) for c in y])*np.clip(1-q/.36,0,1)**.8; tail=tail*.55+np.stack([bp(c,None,1300) for c in tail])*.8; at('skid',lev(np.concatenate([y[:,:a],tail.astype(f32)],1),-16.5),720.6)
    # ------------------------------------------------ the crash: one blow in real time, then the world runs slowly
    f=759.7; big=stack(2.6,(crash(1.,131,2.4,1.15,1.,.8,.8,.7),0),(rec('dp_car-crash.mp3'),-3),(rec('g_crash_heavy_2.ogg'),-7),(rec('rs_wall0.ogg',r=.85),-6),(rec('sp_crash-heavy.m4a',r=.94),-4),(rec('g_glass_shop_1.ogg',r=.9),-9),(crumble(1.6,133,((0,1.),(.4,.8),(1.6,.1)),300,5200,320,1.2),-4)); big=np.stack([shelf(c,240,-3.) for c in big]); m=big.shape[1]; q=np.arange(m)/SR; big=big*np.where(q<.34,1,np.exp(-(q-.34)/.30)); at('hit',lev(big,-4.8),f); at('low',lev(sub(1.5,68,24,4.2,2.2),-11.),f)
    # and then the world runs slowly: the wall goes on bursting, the front of the car folds and tears, sparks hiss, pieces turn past the camera
    slow=crash(1.,132,1.15,1.5,.9,.5,.5,1.,4.2); q=np.arange(slow.shape[1])/SR; slow=np.stack([bp(c,60,3400,1) for c in slow])*np.clip(q/.08,0,1)*np.exp(-q/2.6); at('far',lev(slow,-18.),f+2.4)                                     # the same car folding, four times slower
    at('far',lev(crumble(4.7,134,((0,.8),(.35,1.),(1.3,.72),(2.1,.42),(3.2,.24),(4.2,.14),(4.7,0)),150,2600,17,3.6,470,.25,.75,.16),-17.),f+3.)
    for f_,r_a,g_,u_a,p_ in(('brake-grind.flac',.27,-17.,3.,.12),('fork-scrape.flac',.235,-20.,17.,-.25)):               # real scraped metal, four times slower: the frame of the car giving way
        y=rate(load(GV+f_),r_a); t=np.arange(len(y))/SR; y=bp(y,130,2600,1)*np.interp(t,[0,.12,1.2,2.6,4.2,6.4],[0,1,.85,.5,.2,0]); at('far',lev(np.stack([y,np.r_[np.zeros(700,f32),y[:-700]]]),g_),f+u_a,1.,p_)
    at('far',lev(groan(2.5,135,((0,.2),(.18,1),(.9,.85),(1.7,.45),(2.5,0))),-21.),f+3.5,1.,.15)
    n=int(3.4*SR); t=np.arange(n)/SR; e=np.interp(t,[0,.25,1.3,2.4,3.4],[0,1,.8,.35,0]); sp=np.stack([bp(noise(n,137+c),3000,7800,1)*np.clip(1+.6*walk(n,.05,138+c),.1,3)*e for c in(0,1)])*.25; m=1500; tt=np.sort(np.random.default_rng(139).uniform(0,3.3,m)); g=grains(n,tt,np.random.default_rng(140).uniform(2800,8200,m),.8,.003,np.interp(tt,t,e)*heavy(np.random.default_rng(141),m,1.3,.08),.0004,np.random.default_rng(142).uniform(-.8,.8,m),143); at('far',lev(sp/sp.std()*.25+g/g.std()*.75,-34.),f+20)
    at('far',lev(np.stack([bp(rate(rec('g_crash_glass_2.ogg'),.34),500,6500),bp(rate(rec('g_glass_shop_2.ogg'),.31),500,6000)][:1]*2),-23),f+7,1.,-.25)
    for k,(u,sg,lo,hi,g,p) in enumerate(((31,.17,190,1500,-27,-.6),(43,.13,260,2300,-28,.5),(55,.20,150,1300,-26,-.35),(66,.12,300,2600,-28,.7),(76,.17,190,1900,-26.5,-.7),(88,.15,240,2200,-26,.2))): at('far',lev(swish(6*sg,3*sg,lo,hi,sg,350+k,1.2),g),f+u-3*sg*24,1.,p)                   # lumps of concrete and a wheel turning past
    n=int(1.9*SR); t=np.arange(n)/SR; wh=np.stack([bp(noise(n,145+c,'pink'),150,760,1) for c in(0,1)])*(np.clip(np.sin(2*np.pi*np.cumsum(5.2+.5*t)/SR),0,1)**2)*np.interp(t,[0,.5,1.4,1.9],[0,1,.7,0]); at('far',lev(wh.astype(f32),-25),f+52,1.,-.2)
    n=int(4.75*SR); t=np.arange(n)/SR; w_=np.stack([bp(noise(n,150+c,'brown'),40,260)*(np.exp(-((t-1.9)/.8)**2)*.6+np.exp(-((t-3.80)/.42)**2)*.6)+bp(noise(n,152+c,'pink'),180,1700,1)*(np.exp(-((t-2.1)/.7)**2)*.35+np.exp(-((t-3.90)/.30)**2)*.45) for c in(0,1)]).astype(f32)*np.clip((4.72-t)/.55,0,1); at('far',lev(w_,-23.),f+3)                     # a ton and a half turning over in the air; it does not stop at the cut
    r_=np.random.default_rng(29)
    for u,E,L,p in((9,.5,-17,-.3),(16,.35,-19,.35),(24,.55,-18,-.1),(35,.3,-21,.5),(47,.42,-20,-.55),(58,.25,-26,.25),(82,.22,-29,.6)): y=crash(E,380+int(u),.8,1.1,.5,.15,.35,.5,3.2); y=y*np.clip(np.arange(y.shape[1])/(.045*SR),0,1); at('far',lev(np.stack([bp(c,90,2800,1) for c in y]),L),f+u,1.,p)      # slabs knocking together in the air, slowed with everything else
    r_=np.random.default_rng(9)
    for k in range(26): u=16+r_.random()**.8*82; at('far',lev(crash(.10,300+k,.5,r_.uniform(.5,2.2),.3,0.,.2,0.,r_.uniform(1.6,3.4)),-33+r_.uniform(-5,4)),f+u,1.,r_.uniform(-.8,.8))                                           # pieces of concrete landing, each its own size
    # ------------------------------------------------ three landings
    for k,(fr_,E,L,rc) in enumerate(((886.2,.78,-9.6,(('g_crash_heavy_1.ogg',0.,1.0,.9,-3),('g_crash_glass_1.ogg',0,None,.8,-11))),(906.1,.66,-10.8,(('sp_crash-car-3.m4a',0.,None,.9,-3),('g_crash_clank_2.ogg',0,None,.55,-10))),(938.,.92,-8.6,(('sp_crash-metal.m4a',0.,None,.78,-6),('g_crash_light_1.ogg',0,None,.72,-5),('rs_wall2.ogg',0,None,.75,-8))))):
        at('hit',lev(stack(2.,(crash(E,141+k,1.5,1.35,1.,(.35,.15,.3)[k],.6,.9,1.35),0),*[(rec(a,b,c,d),g) for a,b,c,d,g in rc]),L),fr_,1.,(-.1,.1,.0)[k]); at('low',lev(sub(1.,64-4*k,27,4.4,2.),L-4),fr_)
    at('hit',lev(drag(.86,174,((0,.2),(.10,1.),(.5,.8),(.72,.45),(.86,0)),.86,.94,.1,.0,0.,-1.,-5.,-9.),-14.5),887.4,1.,.12)                       # it slides on its nose in a shower of sparks
    at('hit',lev(stack(1.6,(crash(.80,147,1.4,1.2,1.3,.2,.8,.8,1.2),0),(rec('g_metal_knock_1.ogg',r=.42),-9)),-9.4),913.9,1.,.05); at('low',lev(sub(.9,60,27,4.4,2.),-14),913.9); at('hit',lev(drag(.42,175,((0,.4),(.06,1.),(.25,.7),(.42,0)),.78,1.1,.5,.4,0.,-1.,-5.,-8.),-13.5),914.6,1.,.25)          # the nose digs in, the big fan of sparks
    for u,E,L,p in((921.6,.16,-21,-.2),(925.8,.10,-24,.35),(929.,.20,-20,.1),(933.7,.12,-23,-.3)): at('hit',lev(crash(E,360+int(u),.6,.7,1.2,.1,.6,.2),L),u,1.,p)        # what falls off it in the air
    at('hit',lev(drag(.34,176,((0,.4),(.05,1.),(.34,0)),.9,1.2,.2,.7),-16),939.2,1.,.3)
    for fr_,p_,g_ in((862.5,-.25,-24),(868.3,-.2,-22.5),(874.4,-.1,-21),(880.2,0.,-19.5)): at('far',lev(swish(.42,.17,140,1700,.050,int(fr_*10),1.25),g_),fr_-.17*24,1.,p_)          # it turns over in the air, a beat for every half turn
    for fr_,sg,g in((897,.09,-2),(924,.13,4),(948,.12,0)): at('far',lev(swish(6*sg,3*sg,90,1000,sg,int(fr_),1.),-24+g),fr_-3*sg*24)
    y=scrape(.62,146,((0,.3),(.08,1.),(.4,.7),(.62,0)),24.); at('hit',lev(y,-18),940.5)                                                                   # sliding on its roof
    # into the lamps, the generator, the drums
    at('hit',lev(stack(1.2,(crash(.35,151,1.1,.7,1.3,.9,.3,.6),0),(rec('dl_impact_med.ogg',t=.8,r=.8),-9)),-13),954.3,1.,-.2); at('hit',lev(stack(1.,(crash(.55,152,.9,1.3,1.,0.,.2,.5),0),(rec('dl_impact_clank.ogg',r=.72),-8)),-15.5),964.2,1.,-.1)
    # ------------------------------------------------ the fire goes up
    f=970.; y=boom(161,6.4); y=tiltb(y); at('hit',lev(stack(6.4,(y,0),(rec('g_gun_far_4.ogg',r=.62,hi=7500),-1.5),(rec('dp_explosionCrunch_003.ogg',r=.6,hi=6200),-4),(crash(1.,162,1.2,1.6,.4,.1,.3,.4,1.5),-1.5)),-3.6),f); at('low',lev(sub(2.8,58,19,3.6,2.4),-11.),f)
    n=int(.5*SR); r_=np.random.default_rng(165); m=160; ck=grains(n,.0004+r_.exponential(.0035,m),np.clip(r_.lognormal(np.log(2300),.65,m),500,9500),r_.uniform(.7,2.,m),r_.uniform(.0015,.010,m),heavy(r_,m,1.1,.12),.00006,r_.uniform(-.5,.5,m),166); at('hit',lev(ck,-4.5),f-.06)                         # the crack before the boom
    y=tiltb(boom(167,5.2,1.35)); q=np.arange(y.shape[1])/SR; y=y*np.interp(q,[0,.05,.35,1.1,5.2],[.35,.9,1.,.95,.6]); at('hit',lev(y,-7.2),1006.); at('low',lev(sub(2.2,52,20,3.6,2.),-19.),1006)                                                    # the drums go up one after another: the second ball of fire is the bigger one
    for d,g,k in((13.,-14.5,163),(27.5,-15.5,164)): at('far',lev(boom(k,2.6,1.)*[[1],[.8]],g),f+d,1.,(-1)**k*.3)                                                    # drums of fuel following
    r_=np.random.default_rng(19)
    for k in range(34): u=9+r_.gamma(2.2,13.); 
        # what went up comes down
    for k in range(34):
        u=9+r_.gamma(2.2,13.)
        if u<78: at('far',lev(crash(.08+.16*r_.random(),400+k,.5,r_.uniform(.4,1.8),r_.uniform(.3,1.2),0.,.3,0.),-27+r_.uniform(-7,5)-u*.08),f+u,1.,r_.uniform(-.85,.85))
    # drums dropping behind the red car, by the speed they really had
    for t0,v,k in sorted((float(a),float(v),i) for i,q in enumerate(EV['drums'].values()) for a,v in q if v>1.2):
        g_=1050+(t0-EV['boom']-.52)*24
        if 1050<g_<1139: at('hit',lev(drum2(min(v/24,1),500+k*13+int(t0*50),1.1),-26+20*np.log10(v/6+.05)*.75),g_,1.,(-.5,-.55,-.2,-.45,.1,.3,-.4,.5)[k%8])
    # ------------------------------------------------ the red car comes round
    n=int(3.55*SR); t=np.arange(n)/SR; e=np.interp(t,[0,.32,.55,1.3,2.1,2.8,3.3,3.55],[0,.30,1.,.85,.52,.24,.08,0]).astype(f32); y=np.stack([(bp(noise(n,410+c,'pink'),900,6200,1)*1.6*np.clip(1+.35*walk(n,.035,412+c)+.3*walk(n,.15,414+c),.2,2.4)+bp(noise(n,416+c,'pink'),110,430,1)*1.3*np.clip(1+.5*walk(n,.06,418+c),.2,2.4)) for c in(0,1)])*e; at('skid',lev(y,-18.5),1040.,1.,.1)
    at('skid',lev(np.stack([bp(np.asarray(c,f32),None,5200,1) for c in skid(3.45,41,.28,985,((0,.0),(.30,.16),(.55,.75),(1.1,1.),(1.9,.72),(2.6,.42),(3.1,.16),(3.45,0)),.045,.7)]),-19.5),1039.5,1.,.1)
    at('hit',lev(stack(.5,(cone(.6,240),-14),(rec('dp_car-gravel.mp3',3.1,.5),-4)),-32),1050+3.02*24,1.,0.)
    # ------------------------------------------------ fire, from the burst to the end
    sec=LEN-970/24-.05; n=int(sec*SR); F=np.arange(n)/SR*24+970; lv=np.interp(F,[970,973,985,1000,1010,1022,1036,1050,1060,1075,1100,1134,1146,1190,1240,1262,1300],[0,-20,-18,-19,-14,-11.,-11.5,-16,-19.5,-24,-28,-28.5,-25,-25.5,-28,-34,-70]); y=fire_(sec,171,1.7)[:,:n]; y=y/np.sqrt((y**2).mean()); lo=np.stack([bp(np.asarray(c,f32),None,1300,1) for c in np.atleast_2d(y)]); w_=np.interp(F,[970,980,1040,1085],[.85,.85,.8,0.]); y=y*(1-w_)+lo*1.25*w_                          # a ball of fire this size roars, it does not crackle
    p_=np.interp(F,[970,1138,1144],[0,0,.55]); y=y*10**(lv/20)*np.stack([np.sqrt(1+p_),np.sqrt(1-p_)]); at('fire',y,970)
    # ------------------------------------------------ sea and morning
    w1=load('g_amb_waves_near.ogg',2); w2=load('g_amb_waves_far.ogg',2); t=np.arange(N)/SR; F=t*24; cut=lambda x,a,b:x[:,int(a*SR):int(b*SR)]
    def bed(x,pts,t0,ss):
        m=min(x.shape[1]-int(ss*SR),N-int(t0*SR)); y=x[:,int(ss*SR):int(ss*SR)+m]; y=y/np.sqrt((y**2).mean()); g=np.interp(F[int(t0*SR):int(t0*SR)+m],[p[0] for p in pts],[p[1] for p in pts]); B['amb'][:,int(t0*SR):int(t0*SR)+m]+=y*10**(g/20)
    bed(w2,[(0,-60),(10,-40),(80,-42),(130,-50),(165,-64)],0.,9.); bed(w2,[(1080,-70),(1130,-44),(1170,-41),(1300,-42),(1360,-46),(1408,-70)],45.,13.)
    for f_,t0,r,g,p in(('2-133863-A',46.4,.62,-29.5,.30),('5-208810-A',51.3,.60,-24.,-.15)):                       # two real waves (CC0) roll in while the car leaves, and into the dark
        y=rate(load('/home/claude/chase/snd/dl/esc/%s-11.wav'%f_),r); m=len(y); y=bp(y,100,None,1); y=y+.45*bp(y,1700,7500,1); w=np.clip(np.minimum(np.arange(m)/(1.1*SR),(m-np.arange(m))/(1.4*SR)),0,1); y=y*np.sin(w*np.pi/2); b=bp(y,None,500,1); y=np.stack([y,b+np.r_[np.zeros(900,f32),(y-b)[:-900]]]); k=int(.25*SR); y=y/np.sqrt(np.percentile(np.convolve((y**2).mean(0),np.ones(k)/k,'same'),93))*10**(g/20); at('amb',y,t0*24,1.,p)
    a,b=int(37.2*SR),int(38.2*SR); B['hit'][:,a:b]-=np.stack([bp(np.asarray(c,f32),8200,9000,2) for c in B['hit'][:,a:b]])*np.hanning(b-a)**.2                                   # one recording has a whistle in it
    np.savez('fx.npz',**B); print({k:round(20*np.log10(np.abs(v).max()+1e-9),1) for k,v in B.items()}); print(len(USED),'recordings, each once')
