# engines, road, wind and every blow of the film, as separate stereo stems
import sys; from lib import *; import pickle
G=np.load('geo.npz'); EV=pickle.load(open('ev.pkl','rb')); F0=G['F0']; K=int(G['K']); FPS=24.; LEN=1270/24+7; N=int(LEN*SR); C0=340.
fr=lambda f:f/FPS
R=np.random.default_rng(7)
# ------------------------------------------------ engines from recorded loops
def loops(k,ty):
    o=[]
    for f in glob.glob(SRC+k+'_%s_*.ogg'%ty)+glob.glob(SRC+k+'_idle_*.ogg'): x=load(f); o.append((int(re.search(r'_(\d+)\.ogg',f)[1]),x/np.sqrt((x**2).mean())*.1))
    return sorted(o,key=lambda q:q[0])
import eng as EN
ROUGH=dict(jit=.02,mis=.2,growl=.09,drive=7)
def engine(k,rpm,ld,seed):                        # red: a V12; black: a turbocharged V8 with an old racing V8 underneath
    if k=='v10': return EN.engine('svj',rpm,ld,seed,**ROUGH)
    w=box(ld,960).astype(f32); return EN.engine('765lt',rpm,ld,seed,**ROUGH)*(.18+.62*w)+EN.engine('v8',rpm,ld,seed+40,jit=.02,mis=.2,growl=.07,drive=6,whine=.006)*(1.0-.4*w)
def shifts(a,b,n,up=8100,down=6500,sec=1.15,start=0.):                     # climb, change up, climb again
    t=np.arange(n)/SR; p=[(a,start)]; o=np.zeros(n); return o
HR={1:[(0,5300),(1.5,7900),(1.57,5500),(3.3,7950),(3.37,5600),(4.8,7600)],2:[(0,5700),(1.05,8000),(1.12,5500),(2.5,8000),(2.56,6000),(2.7,6200)],3:[(0,6300),(.7,8000),(.77,5500),(2.1,8000),(2.17,5600),(3.5,7900)],4:[(0,5300),(1.35,8000),(1.42,5700),(1.8,6500)],5:[(0,6500),(.5,8000),(.57,5500),(2.0,8000),(2.06,5700),(2.2,6000)],6:[(0,5700),(.95,8000),(1.02,5500),(2.2,7800)],7:[(0,5700),(1.2,7700),(1.26,8300),(1.6,6200),(2.8,7900)],8:[(0,5300),(1.22,7900),(1.28,5600),(2.47,8000),(2.53,5700),(3.5,7800)],9:[(0,5900),(.95,8000),(1.02,5500),(2.5,8000),(2.6,8050)],10:[(0,5400),(1.4,8000),(1.47,5500),(2.55,7400),(2.7,6700),(3.0,7200)],11:[(0,6100),(.8,8000),(.87,5500),(2.3,8000),(2.37,5700),(2.6,6300)],12:[(0,6300),(1.0,8000),(1.07,5700),(1.3,6300)]}
RR={1:[(0,3900),(1.9,6450),(1.98,4300),(4.0,6450),(4.08,4400),(4.8,5300)],2:[(0,4300),(1.3,6450),(1.38,4300),(2.7,6200)],3:[(0,4000),(1.1,6450),(1.18,4350),(2.6,6450),(2.68,4500),(3.5,5900)],4:[(0,4400),(1.3,6450),(1.38,4400),(1.8,5200)],5:[(0,3900),(.9,6450),(.98,4300),(1.5,5500),(1.68,4900),(2.2,6100)],6:[(0,4500),(.52,5500),(.70,4900),(1.45,6450),(1.53,4350),(2.2,5900)],7:[(0,4500),(1.18,6500),(1.24,5600),(2.0,5900),(2.8,6400)],8:[(0,4600),(1.2,6450),(1.27,5500),(1.6,6050),(1.68,4400),(2.45,6200),(2.53,5400),(3.5,6400)],9:[(0,5700),(.35,4700),(1.2,6300),(1.28,4500),(2.6,6200)],10:[(0,4000),(1.3,6450),(1.37,4300),(3.0,6450)],11:[(0,4500),(1.2,6450),(1.27,4500),(2.15,6200),(2.3,5200),(2.6,4300)],12:[(0,4700),(1.3,3600)]}
HL={7:[(0,1),(1.15,1),(1.2,.3),(1.35,1)],8:[(0,1),(1.24,1),(1.28,.3),(1.6,1),(2.49,1),(2.53,.3),(2.9,1)],10:[(0,1),(2.54,1),(2.57,0),(2.70,0),(2.74,1),(3,1)]}; RL={5:[(0,1),(1.49,1),(1.52,0),(1.67,0),(1.72,1),(2.2,1)],6:[(0,1),(.51,1),(.54,0),(.69,0),(.74,1),(2.2,1)],7:[(0,1),(1.19,1),(1.24,.1),(1.6,.8)],8:[(0,1),(1.24,1),(1.28,.4),(1.6,1),(2.49,1),(2.53,.4),(2.9,1)],9:[(0,1),(.3,.3),(.5,.9),(1.7,1),(2.6,1)],11:[(0,1),(2.1,1),(2.2,.05)],12:[(0,.02),(1.3,.0)]}
EG={1:(1.0,1.1),2:(1.15,.60),3:(1.1,.55),4:(1.2,.45),5:(.35,1.5),6:(.40,1.2),7:(.75,1.15),8:(.95,.85),9:(.35,1.15),10:(1.05,.8),11:(.50,1.15),12:(.3,1.35)}      # how close the microphone feels
HR[16]=[(0,3700),(.5,3400),(.62,4100),(1.5,2700),(2.4,1500),(3.0,1000),(3.9,970)]; HL[16]=[(0,.0),(.5,.0),(.56,.5),(.66,.0),(3.9,.05)]; HR[17]=[(0,1900),(.45,3600),(1.9,5700),(2.02,4000),(3.6,5700),(3.72,4250),(5.6,5500)]; HL[17]=[(0,.35),(.4,.6),(1.88,.65),(1.92,0),(2.04,.55),(3.58,.6),(3.62,0),(3.74,.5),(5.6,.5)]; RR[13]=[(0,3600),(.2,3100)]; RL[13]=[(0,.12),(.2,.12)]; EG[13]=(0,2.3); EG[16]=(.8,0); EG[17]=(1.05,0)
PP=sorted(glob.glob(SRC+'dl_pop_*'))+[SRC+'dl_backfire_big.ogg']; assert os.path.exists(PP[-1]),PP
eng=np.zeros((2,N),f32); road=np.zeros((2,N),f32); wet=noise(int(8*SR),21,'pink'); hiss=bp(wet,2200,9500)*1.6; roar=bp(wet,70,420)*2.2+bp(wet,650,1150)*.9
def seg(i): a=int(fr(F0[i-1])*SR); b=int(fr(F0[i])*SR); return a,b
def put(bus,y,a,L=.010): n=y.shape[1]; e=int(L*SR); y=y.copy(); y[:,:e]*=np.sin(np.linspace(0,np.pi/2,e)); y[:,-e:]*=np.cos(np.linspace(0,np.pi/2,e)); bus[:,a:a+n]+=y[:,:max(0,min(n,N-a))]
for i in list(range(1,14))+[16,17]:
    a,b=seg(i); e=int(.012*SR); n=b-a+e; x=np.arange(n)/SR*FPS*K; T=np.interp(x,np.arange(len(G['T%d'%(i-1)])),G['T%d'%(i-1)]); C=G['C%d'%(i-1)]
    for who,k,rp,ld,ge in(('H','v10',HR,HL,0),('R','v8',RR,RL,1)):
        P=G['%s%d'%(who,i-1)]
        if np.isnan(P[0,0]) or (i==13 and who=='H') or (i>13 and who=='R'): continue
        if i>12: rp={**rp,i:[(u+T.min(),w) for u,w in rp[i]]}; ld={**ld,i:[(u+T.min(),w) for u,w in ld[i]]}
        d=P-C[:,:3]; r=np.linalg.norm(d,axis=1); pan=(d*C[:,3:6]).sum(1)/np.maximum(r,.8); v=np.gradient(P,axis=0); v/=np.linalg.norm(v,axis=1,keepdims=True)+1e-9; rear=(d*v).sum(1)/np.maximum(r,.3)           # +1: we look at the tail
        ix=np.arange(len(r)); r_=np.interp(x,ix,r); pan=np.interp(x,ix,pan); rear=np.interp(x,ix,rear); t0=T.min()-1.0; m=int((T.max()-t0+.1)*SR); tw=np.arange(m)/SR+t0; q=np.interp(tw,[p[0] for p in rp[i]],[p[1] for p in rp[i]]); l=np.interp(tw,*zip(*ld[i])) if i in ld else np.ones(m)
        for (t1,r1),(t2,r2) in zip(rp[i][:-1],rp[i][1:]):
            if r2<r1-900 and t2-t1<.1: l=np.where((tw>t1-.012)&(tw<t2+.02),.0,l)
        l=box(l,480); y=engine(k,box(q,1200),l,i*3+ge); far=bp(y,None,1700,1); mid=bp(y,None,5500,1); s=(T-r_/C0-t0)*SR; s=np.clip(s,0,m-2); j=s.astype(int); f=(s-j).astype(f32); rd=lambda z:z[j]*(1-f)+z[j+1]*f
        near=np.clip(1-(r_-20)/80,0,1)*(.45+.55*np.clip(rear*.5+.5,0,1)); md=np.clip(1-(r_-90)/200,.0,1)*(1-near*.7); o=rd(y)*near+rd(mid)*md*.8+rd(far)*np.clip((r_-80)/140,0,1)*1.2; g=EG[i][ge]*5.2/(r_+3.2)*(.72+.28*rear); p=pan*.75
        if i==13: o=o*np.clip((9.7/24*SR-np.arange(n))/(.012*SR),0,1)
        put(eng,np.stack([o*g*np.cos((p+1)*np.pi/4),o*g*np.sin((p+1)*np.pi/4)])*1.414,a)
        ps=[t1 for (t1,r1),(t2,r2) in zip(rp[i][:-1],rp[i][1:]) if r2<r1-900 and t2-t1<.1]; L_=ld.get(i,[]); lf=[t1 for (t1,l1),(t2,l2) in zip(L_[:-1],L_[1:]) if l1>.8 and l2<.35 and t2-t1<.06]
        for u,m_,g_ in [(u,1,.5) for u in ps]+[(u+.03+R.exponential(.10),1,R.uniform(.25,.7)) for u in lf for _ in range(5 if k=='v8' else 4)]:
            if not T[0]<=u<=T[-1]: continue
            z=int(np.searchsorted(T,u)); f_=PP[int(R.integers(len(PP)))]; w_=norm(rate(load(f_),R.uniform(.62,.95) if k=='v8' else R.uniform(.9,1.3)))[:int(.35*SR)]; g3=EG[i][ge]*5.2/(r_[min(z,n-1)]+3.2)*g_*.16; q3=a+min(z,n-1); m3=min(len(w_),N-q3); w_=fade(w_,.0005,.1)[:m3]; eng[0,q3:q3+m3]+=w_*g3*np.cos((p[min(z,n-1)]+1)*np.pi/4)*1.414; eng[1,q3:q3+m3]+=w_*g3*np.sin((p[min(z,n-1)]+1)*np.pi/4)*1.414
        h=np.tile(hiss,2)[R.integers(0,len(hiss)):][:n]; ro=np.tile(roar,2)[R.integers(0,len(roar)):][:n]; g2=1.9/(r_+1.3)*(0 if i==13 else .35 if i>13 else 1); o=(h*.9+ro*.7*np.clip(1.3-r_/40,0.2,1))*g2*.075*(2.0 if i==4 else 1.); put(road,np.stack([o*np.cos((p+1)*np.pi/4),o*np.sin((p+1)*np.pi/4)])*1.414,a)
    # the wind at the camera, and posts flicking past
    wa={1:.0,2:.35,3:.75,4:.85,5:.9,6:1.,7:.7,8:.75,9:.9,10:.45,11:.7,12:0}.get(i,0)
    if wa:
        t=np.arange(n)/SR; y=[]
        for c in(0,1): z=noise(n,100*i+c,'pink'); gu=1+.35*wander(n,.09,i*7+c); y.append((bp(z,50,520)*1.0+bp(z,900,3800)*.28)*np.clip(gu,.2,2)*.050*wa)
        y=np.stack(y); q=np.arange(R.uniform(0,.2),n/SR,17/52.)
        if i in(3,4,5,6,8,9,11):
            for u in q: m=int(.11*SR); k_=int(u*SR); s=bp(noise(m,int(u*1e4)),700,3600)*np.hanning(m)**1.5*.055; z=y[0 if R.random()<.5 else 1][k_:k_+m]; z+=s[:len(z)]
        put(road,y,a)
np.save('st_eng.npy',eng); np.save('st_road.npy',road); print('engines',[round(float(np.sqrt((eng[:,slice(*seg(i))]**2).mean())),3) for i in list(range(1,14))+[16,17]]); print('road',[round(float(np.sqrt((road[:,slice(*seg(i))]**2).mean())),3) for i in range(1,13)])
