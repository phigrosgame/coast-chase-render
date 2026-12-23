# every blow, scrape, splash, burst and flame, placed on the film's frames
from lib import *; import pickle
EV=pickle.load(open('ev.pkl','rb')); G=np.load('geo.npz'); F0=G['F0']; FPS=24.; LEN=1270/24+7; N=int(LEN*SR); R=np.random.default_rng(11)
dry=Track(LEN); wetb=Track(LEN); low=Track(LEN); amb=Track(LEN); fire=Track(LEN)
def tr(x,lim=.02): a=np.abs(x if x.ndim==1 else x.max(0)); i=int(np.argmax(a>a.max()*.25)); return x[...,max(i-int(.004*SR),0):]        # start at the blow itself
def hit(f,fr_,g=1.,r=1.,pan=0.,lo=None,hi=None,rev=.25,bus=None,ss_=None,t=None,trim=True,b=.03,p=.9):
    x=load(f,1,ss_,t) if isinstance(f,str) else f; x=tr(x) if trim else x; x=rate(x,r) if r!=1 else x; x=bp(x,lo,hi) if lo or hi else x; x=fade(norm(x,p),.0008,b)*g; (bus or dry).add(x,fr_/FPS,1.,pan)
    if rev: wetb.add(x,fr_/FPS,rev,pan)
def sub(fr_,g,f0=62,f1=26,sec=1.2,at_=.004,dr=2.2): n=int(sec*SR); t=np.arange(n)/SR; f=f1+(f0-f1)*np.exp(-t*6/sec*.8); y=np.sin(np.cumsum(f)/SR*2*np.pi)*np.exp(-t*4.2/sec)*np.clip(t/at_,0,1); low.add(soft(y*dr,1.)*g,fr_/FPS)
def burst(fr_,g,sec,hi0,hi1,lo=30,seed=1,at_=.003,pw=1.,bus=None,pan=0.,rev=.3,dr=1.6):      # a body of noise that darkens as it dies
    n=int(sec*SR); t=np.arange(n)/SR; o=[]
    for c in(0,1):
        z=noise(n,seed+c*77,'pink'); a=bp(z,lo,hi0); m=bp(z,lo,np.sqrt(hi0*hi1)); d=bp(z,lo,hi1); q=np.clip(t/sec*3.2,0,2); y=a*np.clip(1-q,0,1)+m*np.clip(1-np.abs(q-1),0,1)+d*np.clip(q-1,0,1); o.append(soft(y*dr*np.exp(-t*4.8/sec)**pw*np.clip(t/at_,0,1),1.))
    o=fade(np.stack(o),.0005,.05)*g; (bus or dry).add(o,fr_/FPS,1.,pan)
    if rev: wetb.add(o,fr_/FPS,rev,pan)
def rattle(fr0,fr1,n,files,g=(.05,.25),r=(.8,1.6),rev=.3,lo=None,hi=None,pw=1.8):              # loose bits falling, thinning out
    for k in range(n): u=R.random()**pw; f=files[int(R.integers(len(files)))]; hit(f,fr0+(fr1-fr0)*u,R.uniform(*g)*(1-.7*u),R.uniform(*r),R.uniform(-.8,.8),lo,hi,rev,b=.08)
def grit(fr0,fr1,n,g,seed,lo=1800,hi=9000,pw=1.7):     # small stones and glass ticking on the road
    q=np.random.default_rng(seed); m=int((fr1-fr0)/FPS*SR); y=np.zeros((2,m),f32)
    for k in range(n): L=int(q.uniform(.002,.014)*SR); i=int(m*q.random()**pw); z=q.standard_normal(L)*np.exp(-np.arange(L)/(L*.18)); a=q.uniform(.1,1)**2.2; p=q.uniform(0,1); w=y[:,i:i+L]; w[0]+=(z*a*(1-p))[:w.shape[1]]; w[1]+=(z*a*p)[:w.shape[1]]
    y=np.stack([bp(c,lo,hi) for c in y]); dry.add(y/(np.abs(y).max()+1e-9)*g,fr0/FPS); wetb.add(y/(np.abs(y).max()+1e-9)*g,fr0/FPS,.35)
CR=['dp_car-crash.mp3','dp_car-crash-in.mp3','g_crash_heavy_1.ogg','g_crash_heavy_2.ogg']; CL=['g_crash_light_1.ogg','g_crash_light_2.ogg','g_crash_light_3.ogg','dl_impact_med.ogg','g_crash_clank_1.ogg']; GL=['g_crash_glass_1.ogg','g_crash_glass_2.ogg','g_glass_shop_1.ogg','g_glass_shop_2.ogg']; TK=['g_crash_light_3.ogg','rs_wall2.ogg','dl_impact_med.ogg','g_crash_light_2.ogg']
# ---- the pass-by of the first shot, spray slapping past
for f,g,p in((104,.30,.55),(108.5,.0,.5)):
    if g: n=int(.62*SR); t=np.arange(n)/SR; z=noise(n,5,'pink'); y=bp(z,350,9000)*np.exp(-((t-.20)/.085)**2)+bp(z,1500,11000)*np.exp(-np.maximum(t-.2,0)*7)*(t>.2)*.6; dry.add(fade(norm(y),.01,.1)*g,f/FPS-.2,1.,p); wetb.add(norm(y)*g,f/FPS-.2,.3,p)
# ---- rammed from behind (420)
f=420.3; hit(CR[0],f,.62,1.,.05); hit('dl_impact_heavy.ogg',f,.70,.92,.0); hit(CR[2],f,.40,1.05,.1); hit('sp_crash-plastic.m4a',f+1,.32,.9,.2); hit('sp_crash-metal.m4a',f+2,.20,.62,.1,None,2600); hit('dl_impact_clank.ogg',f,.62,.9,.05); hit(CR[2],f,.62,1.12,.1,t=1.1,b=.4); sub(f,.62,70,34,.7); burst(f,.28,.5,5000,500,60,31); rattle(f+4,f+26,9,['sp_crash-plastic.m4a']+CL[:3],(.03,.11),(.8,1.5)); grit(f+3,f+26,60,.09,3)
# ---- door against door (480, 510)
for f,a in((480.,1.),(510.2,1.12)): hit('dl_impact_heavy.ogg',f,.58*a,1.12,.0); hit(CL[1],f,.40*a,.86,-.1); hit('dp_car-thud.mp3',f,.55*a,.9,.0); hit('g_crash_rail.ogg',f+.6,.20*a,1.25,.05,300,None,t=.42); hit('dl_impact_clank.ogg',f,.46*a,1.1,0.); sub(f,.42*a,74,40,.5); burst(f,.20*a,.35,6000,700,80,int(f)); grit(f+1,f+12,30,.06,int(f))
# ---- ground along the guard rail (537 to 585)
f0,f1=530+.30*24,530+2.32*24; hit('dl_impact_med.ogg',f0,.55,.95,.35); hit('dl_impact_clank.ogg',f0,.36,.8,.4); hit('dl_impact_heavy.ogg',f0,.34,1.2,.3); sub(f0,.34,70,40,.45)
n=int((f1-f0)/FPS*SR); t=np.arange(n)/SR; x=norm(load('g_crash_rail.ogg')); X=[]
for r_,g_,s in((1.,1.,.15),(.72,.8,.4),(1.38,.55,.7)): y=np.tile(rate(x[int(.1*SR):int(2.2*SR)],r_),4); y=y[int(s*SR):][:n]; X.append(y*g_)
y=sum(X); en=.55+.45*np.clip(np.abs(wander(n,.055,5))*.8,0,1.4); y=y*en*np.minimum(np.clip(t/.03,0,1),np.clip((t[-1]-t)/.10,0,1)); y=soft(y*1.2,1.); dry.add(y*.36,f0/FPS,1.,.38); wetb.add(y*.36,f0/FPS,.22,.38)
z=noise(n,9); y=bp(z,3500,14000)*np.clip(wander(n,.012,6),0,3)**1.5*en; dry.add(norm(y)*.10*np.minimum(np.clip(t/.05,0,1),np.clip((t[-1]-t)/.12,0,1)),f0/FPS,1.,.42)                     # sparks spitting
for u in np.arange(0,(f1-f0)/24,4./52): hit('dl_impact_light.ogg' if R.random()<.5 else 'g_crash_light_3.ogg',f0+u*24,R.uniform(.06,.16),R.uniform(.8,1.2),.4,None,4500,.12)                       # rail posts going by
low.add(bp(noise(n,14,'brown'),35,130)*.06*en,f0/FPS)
# ---- cones
for k,c in enumerate(EV['cones11']): c+=660; hit('sp_crash-plastic.m4a',c,.50,R.uniform(.72,.9),-.2,None,None,.2); hit('dl_impact_light.ogg',c,.34,R.uniform(.7,.9),-.2); hit('dp_car-thud.mp3',c,.34,1.2,-.15,None,None,.1)
for k,c in enumerate(EV['cones12']): c+=720; a=.45+.10*k; hit('sp_crash-plastic.m4a',c,.55*a+.1,R.uniform(.7,.9),R.uniform(-.4,.4)); hit('dl_impact_light.ogg',c,.5*a,R.uniform(.65,.85),0.); hit('dp_car-thud.mp3',c,.5*a,1.1,0.)
# ---- locked brakes
hit('g_tire_screech_2.ogg',706,.20,1.0,-.1,250,None,.25,b=.2); x=np.tile(norm(load('g_tire_skid_loop.ogg')),2)[:int(1.6*SR)]; z=norm(load('g_tire_screech_2.ogg')); y=rate(x,1.1)[:int(1.24*SR)]*.75; y[:len(z)]+=z[:len(y)]*.8; y=norm(y); q=np.linspace(0,1,len(y)); dry.add(fade(y*(.16+.50*q**1.3),.05,.004),720/FPS,1.,0.); wetb.add(fade(y*(.05+.35*q**1.6),.05,.02),720/FPS,.3)
# ---- the crash (759.7): everything at once, then slowed down
f=759.7
x=norm(load(CR[3])); y=rate(x,.55)[::-1].copy(); m=min(len(y),int(.42*SR)); y=y[-m:]*np.linspace(0,1,m)**2.6; dry.add(bp(y,None,3500)*.30,f/FPS-m/SR); n=int(.42*SR); t=np.arange(n)/n; low.add(bp(noise(n,17,'brown'),30,200)*t**3*.12,f/FPS-.42)      # air sucked in before the blow
for c,g,r,p in((CR[2],1.5,.96,0.),(CR[2],1.0,.72,-.3),('dl_impact_clank.ogg',.9,.80,.15),('rs_car2.ogg',.8,.85,-.15),('rs_wall0.ogg',.8,.9,.3),(CR[0],.7,1.,-.1),(CR[1],.5,.96,.1),(CR[3],.5,.94,-.25),('dl_impact_heavy.ogg',.6,.86,0.),('sp_crash-heavy.m4a',.6,.85,.1)): hit(c,f,g*.72,r,p,rev=.40)
burst(f,.75,1.1,9000,350,32,41,rev=.5); sub(f,1.05,66,21,2.6,dr=3.); sub(f+1.2,.5,44,24,1.6)
for c,g,r,p,h in((CR[0],.75,.42,.2,2600),(CR[2],.65,.36,-.2,2300),(CR[3],.55,.30,.0,1900),('sp_crash-metal.m4a',.55,.30,.15,1500),('dp_car-crash-in.mp3',.6,.27,-.1,1200)): hit(c,f+3,g*.75,r,p,None,h,.55,b=.8)
hit('rs_wall0.ogg',f+.5,.7,.5,.1,None,2500,.5); hit('rs_wall2.ogg',f+1.5,.7,.42,-.1,None,2200,.5); hit('dp_explosionCrunch_002.ogg',f+1,.42,.45,.1,None,1800,.4)      # concrete giving way
for c,d,g,r,p in((GL[0],5,.52,.62,-.35),(GL[2],7,.50,.55,.35),(GL[1],10,.40,.45,.0),(GL[3],13,.42,.42,-.5),('rs_glass1.ogg',9,.42,.5,.5)): hit(c,f+d,g,r,p,700,None,.65,b=.5)
rattle(f+14,f+88,20,CL+['sp_crash-plastic.m4a'],(.05,.17),(.35,.7),.55,None,4200,1.4); grit(f+6,f+96,260,.17,8,1500,8000,1.5)
x=norm(load('g_crash_rail.ogg')); hit(rate(x,.24),f+22,.20,1.,.1,60,900,.5,trim=False,b=1.2)                                                                              # sheet metal groaning
n=int(3.9*SR); t=np.arange(n)/SR; y=bp(noise(n,19,'brown'),40,340)*(np.exp(-((t-2.2)/.75)**2)*.9+np.exp(-((t-3.4)/.35)**2)*.6); low.add(y*.07,f/FPS+.35); dry.add(bp(noise(n,20,'pink'),200,1400)*np.exp(-((t-2.5)/.8)**2)*.045,f/FPS+.35)                        # a ton of metal passing through the air
# ---- three landings (886, 906, 938)
for k,(f,a) in enumerate(((886.4,1.),(906.3,.86),(938.2,1.05))):
    for c,g,r,p in((CR[2],1.25,(1.06,.92,.80)[k],(-.1,.1,0.)[k]),('dl_impact_clank.ogg',.75,(.95,.8,.7)[k],.1),('rs_wall2.ogg',.5,.8,-.2),(CR[(0,3,0)[k]],.55,.84,-.1),('dl_impact_heavy.ogg',.5,.74,0.)): hit(c,f,g*a*.80,r,p,rev=.35)
    sub(f,.85*a,64,28,1.1,dr=2.6); burst(f,.42*a,.7,7000,400,40,60+k); hit('g_crash_rail.ogg',f+1,.13*a,.78,.0,None,None,.3,t=.9,b=.3); hit(GL[k],f+1,.24*a,.8,.3-.3*k,900,None,.4,b=.3); rattle(f+3,f+20,9,CL+['sp_crash-plastic.m4a'],(.05,.16),(.6,1.2),.35); grit(f+2,f+20,90,.14,90+k,1500,9000)
for f,sg,g in((872,.16,.5),(896,.13,.6),(918,.15,.9),(927,.13,.8),(948,.16,.9)): n=int(6*sg*SR); t=np.arange(n)/SR-3*sg; y=bp(noise(n,int(f),'pink'),110,900)*np.exp(-(t/sg)**2); dry.add(y*.055*g,f/FPS-3*sg)                    # whoosh of each turn
# ---- into the drums (954 lamp stand, 964 generator, 970 fire)
hit(CL[0],954.5,.42,.8,-.2); hit('dl_impact_clank.ogg',954.5,.4,.7,-.2); hit(GL[1],955,.36,1.,-.3); hit(CR[1],965,.42,.9,-.1); hit(TK[0],966,.55,.55,-.1); hit(TK[1],968,.55,.5,.1)
f=970.
hit('g_gun_far_4.ogg',f,.85,.52,0.,None,7000,.5,b=.6); hit('g_gun_far_2.ogg',f,.6,.40,.1,None,3000,.5,b=.6); hit('dp_lowFrequency_explosion_000.ogg',f,1.,.62,0.,None,4000,.4,b=.5); hit('dp_explosionCrunch_003.ogg',f,.55,.5,-.1,None,3800,.4,b=.4); hit(CR[2],f,.5,.6,.1,None,None,.4)
burst(f,1.05,2.9,8500,170,26,51,.002,.9,rev=.55,dr=2.4); sub(f,1.15,58,19,3.0,dr=3.2)
for d,g in((6,.55),(12,.60),(26,.62)): burst(f+d,g,1.7,5200,190,30,52+d,.006,rev=.5,dr=2.2); sub(f+d,.6*g/.55,52,24,1.5,dr=2.6); hit('g_gun_far_1.ogg',f+d,.38,.45,R.uniform(-.4,.4),None,3500,.5,b=.5)
for d,g in((.17*24,.30),(.34*24,.20),(.58*24,.13)): burst(f+d,g,1.4,2300,160,40,70+int(d),.03,rev=.6)                                                       # the cliff throws it back
for d in(9,17,23,31,40,47,58,66): hit(TK[int(R.integers(4))],f+d,R.uniform(.12,.30),R.uniform(.42,.75),R.uniform(-.7,.7),None,5000,.5)
grit(f+10,f+110,200,.15,33,1200,7000,1.3); rattle(f+12,f+78,12,CL,(.05,.14),(.5,1.),.4)
# drums coming down behind the red car (seen from 60 m)
for t0,v,k in sorted((float(a),float(v),i) for i,q in enumerate(EV['drums'].values()) for a,v in q if v>1.4):
    g_=1050+(t0-EV['boom']-.52)*24
    if 1050<g_<1139: hit(TK[k%4],g_,min(.05+.022*v,.38),.42+.05*(k%5),(-1)**k*.45,None,4200,.55); hit('dp_car-thud.mp3',g_,min(.03+.014*v,.25),.7,(-1)**k*.4,None,2500,.4)
# ---- the red car slides to a stop (1050 to 1125)
x=np.tile(norm(load('g_tire_skid_loop.ogg')),2); n=int(3.1*SR); t=np.arange(n)/SR; y=rate(x,1.08)[:n]*.75; z=norm(load('g_tire_screech_2.ogg')); y[:len(z)]+=z*.8; z=rate(z,.92); i=int(1.25*SR); y[i:i+len(z)]+=z[:len(y)-i]*.7; y=norm(y)*np.interp(t,[0,.15,1.2,2.6,3.05,3.1],[0,.75,1.,.7,.25,0]); dry.add(bp(y,200,9000)*.50,1050/FPS,1.,.1); wetb.add(y*.3,1050/FPS,.2); pass; y=bp(noise(n,23,'pink'),1200,9000)*np.interp(t,[0,.2,2.2,3.1],[.6,1,.5,0]); dry.add(y*.045,1050/FPS); hit('dp_car-thud.mp3',1050+3.05*24,.30,.7,0.,None,900,.1)
# ---- fire: roar and crackle from 970 to the end
n=int((LEN-970/24-.05)*SR); t=np.arange(n)/SR; F=t*24+970; lv=np.interp(F,[970,976,1000,1050,1051,1100,1139,1141,1180,1270,1330,1400],[0,1.,1.,.75,.62,.55,.42,.62,.55,.42,.0,0]); o=[]
for c in(0,1): z=noise(n,200+c,'brown'); a=1+.38*wander(n,.07,3+c)+.25*wander(n,.021,5+c); q=bp(z,45,520)*1.1+bp(noise(n,210+c,'pink'),300,2400)*.30; o.append(q*np.clip(a,.15,2.6))
fire.add(np.stack(o)*lv*.045,970/FPS)
FD='/home/claude/chase/snd/dl/esc/'; fr3=[(lambda v:v/np.sqrt((v**2).mean()))(load(FD+k)) for k in('4-181563-A-12.wav','4-182368-A-12.wav','4-182369-A-12.wav')]        # real fires, one of them slowed to sound larger
def bed(x,off,n,xf=.5):                         # endless loop with soft joins
    m=int(xf*SR); L=len(x)-m; w=x[:L].copy(); q=np.linspace(0,np.pi/2,m); w[:m]=w[:m]*np.sin(q)+x[L:]*np.cos(q); return np.tile(w,int(np.ceil((n+off)/L))+1)[off:off+n]
y=np.stack([bed(rate(fr3[0],.68),int(c*1.9*SR),n)*.75+bed(rate(fr3[1],.86),int((c*1.3+.6)*SR),n)*.45+bed(rate(fr3[2],.95),int((c*2.3+.3)*SR),n)*.40 for c in(0,1)]); y=np.stack([shelf(c,900,-3,True) for c in y])*np.maximum(lv,0)*(.8+.2*np.clip(1+wander(n,.35,9),0,2)); fire.add(y*.060,970/FPS); wetb.add(y*.012,970/FPS)
# ---- sea and morning air
w1=load('g_amb_waves_near.ogg',2); w2=load('g_amb_waves_far.ogg',2); t=np.arange(N)/SR; F=t*24; a=np.interp(F,[0,60,100,109,111,1139,1141,1190,1270,1340,1400],[.0,.85,.6,.35,.0,.0,.22,.38,.55,.35,0]); b=np.interp(F,[0,24,90,110,111,1139,1150,1270,1330,1410],[0,1,.7,.4,0,0,.6,.9,.6,0]); L_=lambda x:np.tile(x,(1,3))[:,:N]; x1=L_(w1); x2=L_(np.roll(w2,int(7*SR),1)); x1=x1/np.sqrt((x1**2).mean()); x2=x2/np.sqrt((x2**2).mean()); amb.add(x1*a*.040+x2*b*.050,0); z=np.stack([bp(noise(N,300+c,'pink'),120,700)*(1+.4*wander(N,1.3,c)) for c in(0,1)]); amb.add(z*np.maximum(a,b)*.012,0)
# the red car waits, then drives home
np.save('st_dry.npy',dry.b); np.save('st_low.npy',low.b); np.save('st_fire.npy',fire.b); np.save('st_amb.npy',amb.b)
H=ir(1.5,31,140,4200,((.060,1.5),(.112,1.1),(.19,.9),(.31,.6),(.47,.4)),.045,7.5); rv=conv(wetb.b,H*.9); np.save('st_rev.npy',rv.astype(f32))
pk=lambda x,a,b:float(np.abs(x[:,int(a/24*SR):int(b/24*SR)]).max()); print({k:round(pk(dry.b,*v),2) for k,v in dict(ram=(418,430),door=(478,486),rail=(537,585),cones=(711,749),crash=(759,775),land=(885,892),boom=(969,985),slide=(1050,1100)).items()}); print('reverb',round(pk(rv,759,800),2),'low',round(pk(low.b,759,800),2))
