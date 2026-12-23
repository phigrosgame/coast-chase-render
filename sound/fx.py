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
    at('far',lev(swish(.7,.24,300,6500,.06,71,2.6),-23.5),104-.24*24,1.,.45); at('far',lev(swish(.8,.26,240,6000,.07,77,2.8),-22.5),108.3-.26*24,1.,.40)
    for x_,t in((.5,1.),):pass
    # ------------------------------------------------ rammed from behind
    at('hit',lev(stack(1.7,(crash(.52,101,1.6,1.,1.,.10,.9,.6),0),(rec('g_crash_light_2.ogg'),-5),(rec('dp_car-thud.mp3'),-3)),-6.5),420.2,1.,.05); at('low',lev(sub(.6,74,36),-15),420.2); at('skid',lev(skid(.62,21,.30,1040,((0,0),(.05,1.),(.35,.7),(.62,0))),-19),424,1.,-.1)
    # door against door, twice, not the same twice
    at('hit',lev(stack(1.2,(crash(.30,111,1.1,.9,1.2,0.,.7,.3),0),(rec('rs_car2.ogg',r=1.1),-6)),-8.8),479.8,1.,-.05); at('low',lev(sub(.45,80,42),-19),479.8); at('skid',lev(skid(.5,23,.35,1180,((0,0),(.06,1.),(.3,.6),(.5,0))),-21),481.5,1.,.15)
    at('hit',lev(stack(1.5,(crash(.42,112,1.4,1.1,.8,.25,.9,.6),0),(rec('g_crash_light_3.ogg',r=.92),-6)),-7.4),509.9,1.,.05); at('low',lev(sub(.5,70,36),-17),509.9); at('skid',lev(skid(.7,24,.30,930,((0,0),(.05,1.),(.4,.8),(.7,0))),-19.5),511.5,1.,-.2)
    # along the guard rail
    at('hit',lev(stack(1.,(crash(.36,121,.9,.8,1.4,0.,.4,.3),0),(rec('g_crash_clank_1.ogg',r=.6),-9)),-10),537.,1.,.42); at('hit',lev(scrape(2.05,122,((0,.4),(.12,1.),(.55,.65),(.8,1.1),(1.25,.7),(1.6,1.15),(1.9,.8),(2.05,0.))),-17.),537.4,1.,.38)
    # ------------------------------------------------ cones, two shots
    # hollow plastic, hit by a bumper at 180 km/h: a hard, hollow knock. Five real knocks on light plastic, slowed until they are as big as a cone, a real strike on a plastic bucket underneath, and a crack and a shell made anew for every cone
    import glob
    KG=[load(p) for p in sorted(glob.glob('/home/claude/chase/snd/git3/kimp/**/impactGeneric_light_*.ogg',recursive=True))]; RB=load('/home/claude/chase/snd/git3/gv/frontend/public/audio/cone-knock.mp3'); q=np.abs(RB); RB=RB[max(int(np.argmax(q>q.max()*.30))-60,0):]
    def pc(k,rt,rb,size):
        r=np.random.default_rng(900+k); n=int(.6*SR); o=np.zeros((2,n),f32); u=lambda x,g:x/np.abs(x).max()*10**(g/20); y=KG[(k*2+1)%5]; q=np.abs(y); y=y[max(int(np.argmax(q>q.max()*.15))-24,0):]; y=rate(y,rt)[:n]; o[:,:len(y)]+=u(y,0.); o+=u(cone2(1.,700+k,size,1.4,.42)[:,:n],-4.)
        y=rate(RB,rb)[:int(.30*SR)]; t=np.arange(len(y))/SR; o[:,:len(y)]+=u(bp(y*np.exp(-t/.05),150,None),-10.); m=46; o+=u(grains(n,r.exponential(.0018,m),np.clip(r.lognormal(np.log(3000),.5,m),1300,9000),r.uniform(.8,1.8,m),r.uniform(.0008,.0036,m),heavy(r,m,1.2,.15),.00005,r.uniform(-.4,.4,m),977+k),-6.); o+=u(ticks(n,np.array([.0003,.0008]),np.array([r.uniform(92,118),r.uniform(150,185)]),np.array([.034,.024]),np.array([1.,.6]),.0016),-15.)
        q=np.arange(n)/SR; o*=np.exp(-np.maximum(q-.03,0)/.12); o=np.tanh(3*o/np.abs(o).max()); o=np.stack([bp(np.asarray(c,f32),135,None,2) for c in o]); o=fade(o,.00004,.1); m=int(.03*SR); y=np.stack([bp(np.asarray(c,f32),280,7000,1) for c in o]); return o/np.sqrt(np.convolve((y**2).mean(0),np.ones(m)/m,'same').max())
    CT=[660+c+d for c,d in zip(EV['cones11'],(0,.4,-.3,.5,0))]+[720+c+d for c,d in zip(EV['cones12'],(.4,0,-.4,.2,.3,0))]+[750.7]                  # the last one stands right at the wall
    for k,(c,L_,rt,rb,sz) in enumerate(zip(CT,(-15.5,-18,-16.2,-17.5,-15.8,-17.5,-17.5,-16.2,-14.8,-12.8,-10.8,-11.6),(.62,.70,.56,.76,.66,.60,.72,.58,.67,.55,.63,.69),(1.45,1.30,1.60,1.38,1.52,1.55,1.34,1.47,1.64,1.28,1.41,1.36),(1.05,.92,1.12,.97,1.2,.95,1.1,1.,.88,1.08,.98,1.14))): at('hit',pc(k,rt,rb,sz)*10**(L_/20),c,1.,R.uniform(-.4,.35))
    np.save('cone_t.npy',np.array(CT))
    # locked brakes: from the first bite to the wall, and time itself slowing down
    y=skid(1.75,31,.10,900,((0,0),(.10,.55),(.35,.8),(1.0,1.),(1.75,1.15)),.035,.6); n=y.shape[1]; a=int(1.25*SR); q=np.arange(int(.40*SR))/SR; rr=np.maximum(1-(q/.40)**.8*.88,.1); pos=a+np.cumsum(rr); pos=np.clip(pos,0,n-2); j=pos.astype(int); f=(pos-j).astype(f32); tail=np.stack([(c[j]*(1-f)+c[j+1]*f) for c in y])*np.clip(1-q/.36,0,1)**.8; tail=tail*.55+np.stack([bp(c,None,1300) for c in tail])*.8; at('skid',lev(np.concatenate([y[:,:a],tail.astype(f32)],1),-16.5),720.6)
    # ------------------------------------------------ the crash: one blow in real time, then the world runs slowly
    f=759.7; big=stack(2.6,(crash(1.,131,2.4,1.15,1.,.8,.8,.7),0),(rec('dp_car-crash.mp3'),-4),(rec('g_crash_heavy_2.ogg'),-6),(rec('rs_wall0.ogg',r=.85),-6),(rec('sp_crash-heavy.m4a',r=.94),-5),(rec('g_glass_shop_1.ogg',r=.9),-10)); m=big.shape[1]; q=np.arange(m)/SR; big=big*np.where(q<.26,1,np.exp(-(q-.26)/.22)); at('hit',lev(big,-6.2),f); at('low',lev(sub(1.5,68,24,4.2,2.2),-9.5),f)
    slow=crash(1.,132,1.15,1.5,.9,.5,.5,1.,4.2); q=np.arange(slow.shape[1])/SR; slow=np.stack([bp(c,28,2600,1) for c in slow])*np.clip(q/.10,0,1)*np.exp(-q/2.6); at('far',lev(slow,-15.5),f+2.4)                                     # the same car folding, four times slower
    at('far',lev(np.stack([bp(rate(rec('g_crash_glass_2.ogg'),.34),500,6500),bp(rate(rec('g_glass_shop_2.ogg'),.31),500,6000)][:1]*2),-27),f+7,1.,-.25)
    n=int(4.1*SR); t=np.arange(n)/SR; w_=np.stack([bp(noise(n,150+c,'brown'),30,260)*(np.exp(-((t-1.9)/.8)**2)*.8+np.exp(-((t-3.75)/.42)**2)*1.5)+bp(noise(n,152+c,'pink'),180,1500,1)*(np.exp(-((t-2.1)/.7)**2)*.35+np.exp(-((t-3.85)/.30)**2)*.9) for c in(0,1)]).astype(f32)*np.clip((4.07-t)/.06,0,1); at('far',lev(w_,-21),f+3)                     # a ton and a half turning over in the air
    r_=np.random.default_rng(9)
    for k in range(26): u=16+r_.random()**.8*82; at('far',lev(crash(.10,300+k,.5,r_.uniform(.5,2.2),.3,0.,.2,0.,r_.uniform(1.6,3.4)),-33+r_.uniform(-5,4)),f+u,1.,r_.uniform(-.8,.8))                                           # pieces of concrete landing, each its own size
    # ------------------------------------------------ three landings
    for k,(fr_,E,L,rc) in enumerate(((886.2,.78,-7.4,(('g_crash_heavy_1.ogg',0.,1.0,.9,-3),('g_crash_glass_1.ogg',0,None,.8,-11))),(906.1,.66,-8.8,(('sp_crash-car-3.m4a',0.,None,.9,-3),('g_crash_clank_2.ogg',0,None,.55,-10))),(938.,.92,-6.4,(('sp_crash-metal.m4a',0.,None,.78,-6),('g_crash_light_1.ogg',0,None,.72,-5),('rs_wall2.ogg',0,None,.75,-8))))):
        at('hit',lev(stack(2.,(crash(E,141+k,1.5,1.35,1.,(.35,.15,.3)[k],.6,.9,1.35),0),*[(rec(a,b,c,d),g) for a,b,c,d,g in rc]),L),fr_,1.,(-.1,.1,.0)[k]); at('low',lev(sub(1.,64-4*k,27,4.4,2.),L-4),fr_)
    for fr_,sg,g in((872,.15,0),(897,.11,-3),(921,.17,1),(948,.14,-1)): at('far',lev(swish(6*sg,3*sg,90,1000,sg,int(fr_),1.),-24+g),fr_-3*sg*24)
    y=scrape(.62,146,((0,.3),(.08,1.),(.4,.7),(.62,0)),24.); at('hit',lev(y,-18),940.5)                                                                   # sliding on its roof
    # into the lamps, the generator, the drums
    at('hit',lev(stack(1.2,(crash(.35,151,1.1,.7,1.3,.9,.3,.6),0),(rec('dl_impact_med.ogg',t=.8,r=.8),-9)),-13),954.3,1.,-.2); at('hit',lev(stack(1.,(crash(.55,152,.9,1.3,1.,0.,.2,.5),0),(rec('dl_impact_clank.ogg',r=.72),-8)),-15.5),964.2,1.,-.1)
    # ------------------------------------------------ the fire goes up
    f=970.; y=boom(161,6.4); y=tiltb(y); at('hit',lev(stack(6.4,(y,0),(rec('g_gun_far_4.ogg',r=.62,hi=7500),-1.5),(rec('dp_explosionCrunch_003.ogg',r=.6,hi=6200),-4),(crash(1.,162,1.2,1.6,.4,.1,.3,.4,1.5),-1.5)),-3.6),f); at('low',lev(sub(2.8,58,19,3.6,2.4),-11.),f)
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
        if 1050<g_<1139: at('far',lev(drum(min(v/24,1),500+k*13+int(t0*50)),-35+20*np.log10(v/6+.05)*.75),g_,1.,(-1)**k*.45)
    # ------------------------------------------------ the red car comes round
    at('skid',lev(skid(3.15,41,.08,985,((0,.05),(.12,.8),(.7,1.),(1.5,.75),(2.2,.9),(2.75,.45),(3.05,.12),(3.15,0))),-16.),1049.5,1.,.1); at('hit',lev(stack(.5,(cone(.6,240),-14),(rec('dp_car-gravel.mp3',3.1,.5),-4)),-32),1050+3.02*24,1.,0.)
    # ------------------------------------------------ fire, from the burst to the end
    sec=LEN-970/24-.05; n=int(sec*SR); F=np.arange(n)/SR*24+970; lv=np.interp(F,[970,973,985,1010,1046,1062,1100,1134,1150,1190,1270,1340,1405],[0,-20,-17,-20.5,-24.5,-28.5,-30,-30.5,-29,-30,-32.5,-44,-80]); y=fire_(sec,171,1.7)[:,:n]; y=y/np.sqrt((y**2).mean()); at('fire',y*10**(lv/20),970)
    # ------------------------------------------------ sea and morning
    w1=load('g_amb_waves_near.ogg',2); w2=load('g_amb_waves_far.ogg',2); t=np.arange(N)/SR; F=t*24; cut=lambda x,a,b:x[:,int(a*SR):int(b*SR)]
    def bed(x,pts,t0,ss):
        m=min(x.shape[1]-int(ss*SR),N-int(t0*SR)); y=x[:,int(ss*SR):int(ss*SR)+m]; y=y/np.sqrt((y**2).mean()); g=np.interp(F[int(t0*SR):int(t0*SR)+m],[p[0] for p in pts],[p[1] for p in pts]); B['amb'][:,int(t0*SR):int(t0*SR)+m]+=y*10**(g/20)
    bed(w1,[(0,-60),(14,-30.5),(45,-32),(80,-35),(105,-38),(130,-46),(165,-64)],0.,2.); bed(w2,[(0,-60),(10,-36),(80,-38),(130,-48),(165,-64)],0.,9.); bed(w1,[(1085,-70),(1125,-40),(1165,-33),(1200,-30.5),(1270,-28.5),(1345,-33),(1408,-70)],45.2,4.); bed(w2,[(1080,-70),(1130,-38),(1170,-33),(1230,-31.5),(1300,-31),(1360,-38),(1408,-70)],45.,13.)
    np.savez('fx.npz',**B); print({k:round(20*np.log10(np.abs(v).max()+1e-9),1) for k,v in B.items()}); print(len(USED),'recordings, each once')
