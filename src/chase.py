# the film: every shot as motion of cars, camera and things that fly around. chase.py turns a shot into frames for ct2 and data for finish.py
import numpy as np, math, os, sys
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from film import *
FPS=24.; RT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FRONT=dict(exp=.30,con=1.42,toe=.55,haze=.0005,beam=.0015,bloom=.6,sat=1.25,spray=1.,spray2=.9,lamp=60,lamp2=75,dropamt=[1.,.8])
SIDE=dict(exp=.72,con=1.40,toe=.55,sat=1.2,haze=.0005,beam=.0025,spray=1.,spray2=.9,lamp=60,lamp2=40,dropamt=[1.,.8])
REAR=dict(spray=.10,spray2=.14,exp=.72,dropamt=[.5,.4],dropl=.16,lamp=0,lamp2=0,con=1.75,toe=.62,sat=1.18,haze=.0004,fwd=.26,amb=.24,shc=[.97,1.,1.02],hic=[1.03,1.,.95],bloom=.8)
def shake(t,k,a,f): return np.array([n1d(t*f,k+i) for i in range(3)])*a
class Path:                                       # one car driving: where along the road, where across, and how the body moves
    def __init__(s,name,S,U,psi=None,pit=None,rol=None,steer=None,z=None,rough=1.,k=0):
        s.name,s.S,s.U,s.k,s.rough=name,S,U,k,rough; nil=lambda t:0.; s.psi,s.pit,s.rol,s.stx,s.zx=psi or nil,pit or nil,rol or nil,steer or nil,z or nil
    def v(s,t): return -(s.S(t+2e-3)-s.S(t-2e-3))/4e-3
    def pose(s,t):
        s0,u0=s.S(t),s.U(t); v=max(s.v(t),.5); e=.02; du=(s.U(t+e)-s.U(t-e))/(2*e); ddu=(s.U(t+.06)-2*u0+s.U(t-.06))/.0036; ka=1/R0 if s0>S0 else 1/R1 if s0<-S0 else 0.; a=center(s0)[2]; q=ddu+v*v*ka; ps=s.psi(t); r=s.rough*min(v/40,1.2); k=s.k
        yaw=-a+math.atan2(du,v)+ps; rol=-.0045*max(min(q,26),-26)-.018*np.sign(u0)*min(abs(u0),1)+.0045*r*n1d(t*2.9,k)+.0022*r*n1d(t*9.7,k+1)+s.rol(t); pit=.0036*r*n1d(t*3.6,k+2)+.0018*r*n1d(t*12.3,k+3)+s.pit(t); z=zroad(s0,u0)+.0055*r*n1d(t*3.3,k+4)+.0022*r*n1d(t*13.1,k+5)+s.zx(t)
        s.steer=max(min(2.75*ka*1.15+.011*ddu-ps*.95+s.stx(t),.5),-.5); return euler((pit,rol,yaw)),at(s0,u0,z)
    def spin(s,t): return (300-s.S(t))/CARS[s.name]['rad']
    def trail(s,t,amt,seed):                      # for the spray: heading of the road, distance run, bend of the trail
        s0,u0=s.S(t),s.U(t); p=at(s0,u0); y=-center(s0)[2]; q=at(s0+20,s.U(t-20/max(s.v(t),8)))-p; x=q[0]*math.cos(y)+q[1]*math.sin(y); return [p[0],p[1],zroad(s0,u0),y,amt*min(max((s.v(t)-9)/25,0),1.1),seed,300-s0,2*x/400.]
class Body:                                       # a loose thing thrown through the air, bouncing on the road; ends at rest
    def __init__(s,t0,p,v,w,R=None,r=.12,e=.38,mu=.55,T=4.,floor=None,keep=None,c=(0,0,0)):
        s.t0,s.dt,n=t0,1/240.,int(T*240); s.P=np.zeros((n,3)); s.R=np.zeros((n,3,3)); p=np.array(p,float); v=np.array(v,float); w=np.array(w,float); R=np.eye(3) if R is None else np.array(R,float); s.c=np.array(c,float)
        for i in range(n):
            s.P[i]=p; s.R[i]=R; v[2]-=9.81*s.dt; v*=1-.05*s.dt; p=p+v*s.dt; a=np.linalg.norm(w)
            if a>1e-3: k=w/a; h=a*s.dt; K=np.array([[0,-k[2],k[1]],[k[2],0,-k[0]],[-k[1],k[0],0]]); R=(np.eye(3)+math.sin(h)*K+(1-math.cos(h))*K@K)@R
            g=(floor or ground)(p[0],p[1]); lo=g+(r if np.isscalar(r) else np.abs(R[2]@np.diag(r)).sum())
            if p[2]<lo:
                p[2]=lo
                if v[2]<0:
                    vz=-v[2]; v[2]=vz*e if vz>.6 else 0; vt=v[:2]; l=np.linalg.norm(vt); k=max(1-mu*(1+e)*vz/max(l,1e-3),0) if vz>.25 else max(1-mu*9.81*s.dt/max(l,1e-3),0); v[:2]*=k; rr=r if np.isscalar(r) else min(r); w=w*(.62 if vz>.6 else .985)+np.array([v[1],-v[0],0])/max(rr,.05)*(-.30 if vz>.6 else -.015)
    def at(s,t):
        x=(t-s.t0)/s.dt; x=min(max(x,0),len(s.P)-1.001); i=int(x); f=x-i; R=s.R[i]*(1-f)+s.R[i+1]*f; return M(R,s.P[i]*(1-f)+s.P[i+1]*f)
def ground(x,y):                                  # height of the road, the ditch and the bank
    s0,u=su(x,y)
    if abs(u)<4.95: return -.018*abs(u)
    if u>0: a=u-4.95; return -.109-.02*a-max(0,a-1.7)*.62-max(0,a-3.2)*.35
    a=-u-4.95; return -.109-.26*math.exp(-((a-1.25)/.55)**2)+max(0,a-1.9)*.42
class Sparks:                                     # hot metal: thrown along with the car, slowed by air, bouncing once
    def __init__(s,n,t0,t1,pos,vel,cone=3.5,up=1.5,life=(.18,.75),I=150,w=(.0008,.0022),seed=1,rate=None,carry=(.55,.95)):
        r=np.random.default_rng(seed); tb=t0+(t1-t0)*r.random(n) if rate is None else np.interp(r.random(n),np.cumsum(rate)/np.sum(rate),np.linspace(t0,t1,len(rate))); tb.sort(); g=np.linspace(t0-.01,t1+.01,120); Pg=np.array([pos(t) for t in g]); Vg=np.array([vel(t) for t in g]); f=lambda G:np.stack([np.interp(tb,g,G[:,i]) for i in range(3)],1)
        s.tb=tb; s.p=f(Pg)+r.normal(0,.035,(n,3)); d=r.normal(0,1,(n,3)); d/=np.linalg.norm(d,axis=1,keepdims=True); s.v=f(Vg)*r.uniform(*carry,(n,1))+d*cone*r.random((n,1))**.6; s.v[:,2]=np.abs(s.v[:,2])*.6+up*r.random(n); s.life=life[0]+(life[1]-life[0])*r.random(n)**1.8; s.I=I*r.uniform(.4,1.4,n); s.w=w[0]+(w[1]-w[0])*r.random(n)**3; s.k=r.uniform(.8,2.6,n); s.j=r.uniform(.55,.95,n)
    def pt(s,a,m):
        k=s.k[m][:,None]; a=np.maximum(a,0)[:,None]; e=(1-np.exp(-k*a))/k; p=s.p[m]+s.v[m]*e; p[:,2]-=4.9*(a[:,0]**2)*.9; z=p[:,2]; b=z<-.02; p[b,2]=np.minimum(np.abs(z[b]+.02)*.30,.25); return p
    def draw(s,t0,t1):
        t=.5*(t0+t1); a=t-s.tb; m=(a>-.5*(t1-t0))&(a<s.life); 
        if not m.any(): return np.zeros((0,10))
        a=a[m]; h=.5*(t1-t0); p0=s.pt(a-h,m); p1=s.pt(a+h,m); q=np.clip(a/s.life[m],0,1); I=s.I[m]*(1-q)**.55; c=np.stack([I,I*(.62-.42*q),I*(.30*(1-q)**2+.02)],1); return np.concatenate([p0,p1,c,s.w[m][:,None]],1)
def glow(p,I,r=.08): return ball(p,[I*x for x in(1,.55,.20)],r)
BAR=[(-129.7,2.0,.0),(-129.3,3.4,.55)]+[(-131.2-i*1.66,1.15,.25*k) for k,i in enumerate((1,4,7,10))]                       # flashing lamps on the barriers
def beacons(t,L,I,gone=False):
    for i,(s0,u,ph) in enumerate(BAR):
        if gone and i<3: continue
        on=((t*1.6+ph)%1)<.42; p=at(s0,u,zroad(s0,u)+1.16); I.append(('@amber' if on else '@amberoff',1,[flat(M(np.eye(3),p))],()))
        if on: L.append(ball(p+np.array([0,0,.02]),[x*1.0 for x in(34,12,.7)],.08))
def thrown(X,c,t0,v,w,**k):                       # a standing thing knocked away: X its resting place, c its middle
    m=unflat(X); c=np.array(c,float); return Body(t0,m[:3,:3]@c+m[:3,3],v,w,R=m[:3,:3],c=c,**k)
def cones(o,car,t0,t1,seed=1,up=(2.2,5.5),T=2.6):  # every cone the car runs over
    r=np.random.default_rng(seed); H={}; g=np.linspace(t0,t1,400)
    for nm,mesh,X in o.i['dyn']:
        if not nm.startswith('cone'): continue
        s0,u=su(X[9],X[10])
        for t in g:
            if car.S(t)-2.40<=s0:
                if abs(u-car.U(t))<1.22 and car.S(t0)-2.4>s0: v=car.v(t); e=(u-car.U(t))/1.1; f=at(s0-1,u)-at(s0,u); q=at(s0,u+1)-at(s0,u); H[nm]=thrown(X,(0,0,.30),t,f*v*r.uniform(.98,1.30)+q*(e*5+r.normal(0,1.6))+np.array([0,0,r.uniform(*up)]),r.normal(0,1,3)*[9,9,5]+f*0+q*-r.uniform(4,16),r=.17,e=.34,T=T)
                break
    return H
def parts(H,t0,t1): return {k:([b.at(t0)@M(np.eye(3),-b.c),b.at(t1)@M(np.eye(3),-b.c)],0,()) for k,b in H.items() if t1>b.t0}
class Shot:
    n=48; lens=31.; sh=.32; foc=None; grade=SIDE; spp=10; f=2.8; slow=None; seed=0; trailamt=(1,1)
    hero=rival=None; lights=(1,1)
    def T(s,f): return f/FPS                      # film frame -> world time
    def cam(s,t): raise NotImplementedError
    def extra(s,t0,t1,J,L,I): pass
    def opts(s,f): return {}
    def fade(s,f): return 1.
    dynskip=()
    def build(s,o,f):
        t0,t1=s.T(f-s.sh/2),s.T(f+s.sh/2); t=.5*(t0+t1); g=dict(s.grade); g.update(s.opts(f)); L=[];I=[];BL=[];cars=[];am=[]; s.bent=[]
        for i,(c,nm) in enumerate(((s.hero,'spray'),(s.rival,'spray2'))):
            if c is None: continue
            Ra,pa=c.pose(t0); Rb,pb=c.pose(t1); Rm,pm=c.pose(t); I+=carinst(o,c.name,Ra,pa,Rb,pb,c.spin(t0),c.spin(t1),c.steer); L+=carlamps(c.name,Rm,pm,s.lights[i]); BL+=beams(c.name,Rm,pm,g['lamp' if i==0 else 'lamp2']*s.lights[i]); cars.append(c.trail(t,g[nm]*s.trailamt[i],(.13,.61)[i])); am.append(g['dropamt'][i])
        g['dropamt']=am; J=dict(fr=f,time=t,step=(t1-t0)*max([c.v(t) for c in(s.hero,s.rival) if c] or [0]),cars=cars,lamps=BL,streaks=[],puffs=[],fade=s.fade(f))
        s.o=o; moved=s.dyn(t0,t1); mv=s.props(t0,t1); beacons(t,L,I,s.beaconskip(t))
        for nm,mesh,X in o.i['dyn']:
            if nm in s.dynskip: continue
            if '#' in nm:                         # several parts that move as one thing
                g_,r_=nm.split('#')
                if r_[0]=='g' and s.dark(t,g_): continue
                W_=mv.get(g_); I.append((mesh,0,[X] if W_ is None else [flat(w@unflat(X)) for w in W_],())); continue
            q=moved.get(nm); I.append((mesh,0,[X] if q is None else [flat(m) for m in q[0]],()) if q is None or len(q)<2 else (mesh,q[1],[flat(m) for m in q[0]],q[2]))
        s.extra(t0,t1,J,L,I); c0=s.view(t0); c1=s.view(t1); cm=s.view(t); J.update(cam=cm[0],cam0=c0[0],cam1=c1[0],tan=7.538/cm[1]); J['streaks']=np.concatenate(J['streaks']) if len(J['streaks']) else []; J['puffs']=np.concatenate(J['puffs']) if len(J['puffs']) else []
        o.frame(c0[0],c1[0],J['tan'],cm[2],cm[1]*1e-3/s.f/2,t,L,I,bent=s.bent); return J,g
    def dyn(s,t0,t1): return {}
    def beaconskip(s,t): return False
    def props(s,t0,t1): return {}
    def dark(s,t,g): return False
    def view(s,t):
        q=s.cam(t); p,tg=np.array(q[0],float),np.array(q[1],float); lens=q[2] if len(q)>2 else s.lens; roll=q[3] if len(q)>3 else 0.; k=q[4] if len(q)>4 else 1.; foc=q[5] if len(q)>5 else None
        d=np.linalg.norm(tg-p); dp=shake(t,40+s.seed,.010*k,1.7)+shake(t,50+s.seed,.0035*k,8.3)+shake(t,60+s.seed,.0012*k,19.); da=shake(t,70+s.seed,.0075*k,1.1)+shake(t,80+s.seed,.0021*k,7.1)+shake(t,90+s.seed,.0008*k,17.); C=look(p+dp,tg+dp,roll+da[2]*.6); r,u,fw=C[3:6],C[6:9],C[9:12]; fw=fw+r*da[0]+u*da[1]; fw/=np.linalg.norm(fw); r=np.cross(fw,u); r/=np.linalg.norm(r); u=np.cross(r,fw); return np.concatenate([C[:3],r,u,fw]),lens,(foc if foc else d)
def rel(c,t,q): R,p=c.pose(t); y=-center(c.S(t))[2]; return rz(y)@np.array(q,float)+np.array([p[0],p[1],0])       # a point that travels with a car without rolling with it
def mix(a,b,t): return np.asarray(a,float)*(1-t)+np.asarray(b,float)*t
V=52.
# ================================================================ the shots
class S01(Shot):                                  # dawn, empty road; two pairs of lights come round the bend and rush past
    n=110; grade=FRONT; sh=.34; f=3.5; spp=24; seed=1
    def __init__(s): S=lambda t:-20+V*(104/FPS-t); s.hero=Path('hero',S,lambda t:kf(t,[(0,1.2),(2.2,.9),(3.2,-.4),(4.4,-1.0)]),k=1); s.rival=Path('rival',lambda t:S(t)+kf(t,[(0,17),(2.5,11),(4.6,8.0)]),lambda t:kf(t,[(0,-1.4),(1.4,1.5),(2.8,1.9),(4.4,1.0)]),k=7)
    def cam(s,t): p=at(-20,-4.75,kf(t,[(0,3.6),(4.7,.78)])); b=kf(t,[(0,14),(3.2,13),(4.1,9.5),(4.7,12)])*D; return p,p+np.array([math.sin(b),math.cos(b),kf(t,[(0,-.035),(4.5,.015)])])*40,kf(t,[(0,38),(4.7,34)]),0,.35,60 if t<3.4 else None
    def view(s,t): q=super().view(t); return q[0],q[1],min(60,max(5.,s.hero.S(t)+20+3))
    def fade(s,f): return ss(4,40,f)
class S02(Shot):                                  # panning with both cars from the sea side
    n=60; grade=dict(SIDE,exp=.66); sh=.38; f=2.8; seed=2
    def __init__(s): S=lambda t:122-V*t; s.hero=Path('hero',S,lambda t:-.6+.35*math.sin(t*2.1),k=2); s.rival=Path('rival',lambda t:S(t)+kf(t,[(0,8.6),(1.2,7.3),(2.4,6.5)]),lambda t:-.2+.7*math.sin(t*2.4+1),k=8)
    def cam(s,t): sc=s.hero.S(t); p=at(kf(t,[(0,104),(2.55,10)]),13.5,2.5); m=at(sc+kf(t,[(0,3.6),(1.1,2.4),(2.4,2.9)]),-.4,.72); return p,m,kf(t,[(0,56),(1.2,47),(2.4,50)]),0,.6
class S03(Shot):                                  # from the car in front: hero, and the lights that fill its mirrors
    n=80; grade=FRONT; lens=31; seed=3
    def __init__(s): S=lambda t:214-V*t; s.hero=Path('hero',S,lambda t:kf(t,[(0,.9),(.7,1.0),(1.5,-.35),(2.3,.9),(3.3,.5)]),k=3); s.rival=Path('rival',lambda t:S(t)+kf(t,[(0,10.5),(1.2,8.3),(2.2,8.0),(3.3,6.6)]),lambda t:kf(t,[(0,-1.8),(.8,-1.9),(1.7,1.7),(2.5,-1.6),(3.3,-1.9)]),k=9)
    def cam(s,t): p=rel(s.hero,t,(-3.3+.9*t*.4,kf(t,[(0,-9.0),(3.2,-6.3)]),.50)); p[:2]+=(at(s.hero.S(t),0)-at(s.hero.S(t),s.hero.U(t)-.8))[:2]*.7; return p,rel(s.hero,t,(-.35,.3,.88)),kf(t,[(0,33),(3.2,30)]),-1.2*D,1.15
class S04(Shot):                                  # an arm's length from the front wheel
    n=40; grade=SIDE; lens=33; seed=4
    def __init__(s): S=lambda t:36-V*t; s.hero=Path('hero',S,lambda t:.4+.12*math.sin(t*3),k=4); s.rival=Path('rival',lambda t:S(t)+kf(t,[(0,9.2),(1.8,7.4)]),lambda t:-1.3+.5*math.sin(t*2.2),k=10)
    def cam(s,t): return rel(s.hero,t,(kf(t,[(0,3.35),(1.8,3.7)]),kf(t,[(0,-3.1),(1.8,-2.0)]),kf(t,[(0,.34),(1.8,.55)]))),rel(s.hero,t,(.45,.55,.60)),35,.6*D,1.3
class S05(Shot):                                  # the pursuer, seen from the hero's tail through its spray
    n=50; grade=dict(FRONT,exp=.34); lens=27; seed=5
    def __init__(s): S=lambda t:176-V*t; s.hero=Path('hero',S,lambda t:.3-.5*math.sin(t*2.6),k=5); s.rival=Path('rival',lambda t:S(t)+kf(t,[(0,11.),(1.0,8.2),(2.1,6.3)]),lambda t:kf(t,[(0,1.6),(.8,-.9),(1.92,.35)]),k=11); s.trailamt=(.45,1.)
    def cam(s,t): return rel(s.hero,t,(-.55,2.9,.56)),rel(s.rival,t,(.0,-1.6,.60)),29,1.0*D,1.5
class S06(Shot):                                  # from the pursuer's bonnet: the red tail coming closer
    n=50; grade=dict(REAR,dropl=.22); lens=25; seed=6
    def __init__(s): S=lambda t:236-V*t; s.hero=Path('hero',S,lambda t:kf(t,[(0,-1.0),(.8,1.3),(1.5,-.7),(2,.2)]),k=6); s.rival=Path('rival',lambda t:S(t)+kf(t,[(0,9.),(1.2,7.0),(2.12,5.75)]),lambda t:kf(t,[(0,-.3),(.5,-.6),(1.1,1.0),(1.8,-.4),(2,.1)]),k=12)
    def cam(s,t): R,p=s.rival.pose(t); return R@np.array([.42,-.95,1.12])+p,rel(s.hero,t,(0,1.5,.72))*.85+(R@np.array([.4,-9.,.7])+p)*.15,25,0,1.2
class S07(Shot):                                  # rammed from behind
    n=60; trailamt=(.42,.5); grade=dict(SIDE,exp=.80,con=1.5); lens=33; seed=7; tc=1.2
    def __init__(s):
        tc=s.tc; S0_=lambda t:150-V*t; push=lambda t:-2.6*(1-math.exp(-1.6*max(t-tc,0)))/1.6*1.0; S=lambda t:S0_(t)+push(t); os_=lambda t,A,w,k:A*math.exp(-k*(t-tc))*math.sin(w*(t-tc)) if t>tc else 0.
        s.hero=Path('hero',S,lambda t:-.5+os_(t,.55,5.2,1.3),psi=lambda t:os_(t,.17,8.2,2.2),pit=lambda t:os_(t,-.030,13,5),k=7); s.rival=Path('rival',lambda t:S0_(t)+push(t)*.45+kf(t,[(0,9.4),(.55,8.3),(tc,5.02),(tc+.10,5.03),(tc+.5,5.9),(tc+1.4,7.6)]),lambda t:kf(t,[(0,-.3),(tc,-.28),(tc+1,.4)]),psi=lambda t:os_(t,-.05,9,3),pit=lambda t:os_(t,.045,12,5),k=13)
        c=lambda t:rel(s.hero,t,(.1,2.62,.55)); v=lambda t:(c(t+.01)-c(t-.01))/.02; s.sp=[Sparks(520,tc,tc+.10,lambda t:c(t)+0,v,cone=6,up=2.6,I=190,seed=3,carry=(.72,1.0)),Sparks(420,tc+.02,tc+.16,lambda t:c(t)+np.array([0,0,-.35]),v,cone=4,up=1.,I=150,seed=4,carry=(.6,.95))]
        r=np.random.default_rng(5); s.bits=[(('@bit%d','@pan%d','@bit%d')[i%3]%(i%4),Body(tc+.004*i%.06,c(tc)+r.normal(0,.25,3)*[1.6,.5,.7],v(tc)*r.uniform(.75,1.0)+r.normal(0,2.6,3)+[0,0,2.2],r.normal(0,16,3),r=.03,T=1.6)) for i in range(26)]
    def T(s,f): a=s.tc*FPS; return (a+kf(f-a,[(-60,-60),(-3,-3),(0,-.8),(16,6.5),(24,12.5),(62,50.5)]) if f>a-3 else f)/FPS
    def cam(s,t): return rel(s.hero,t,(kf(t,[(0,5.6),(s.tc,5.0),(2.6,5.2)]),kf(t,[(0,4.4),(s.tc,3.6),(2.6,3.0)]),kf(t,[(0,.80),(2.6,1.0)]))),rel(s.hero,t,(-.3,kf(t,[(0,3.6),(s.tc,2.6),(2.6,1.0)]),.62)),33,-1*D,1.2+2.2*math.exp(-5*(t-s.tc)) if t>s.tc else 1.2
    def extra(s,t0,t1,J,L,I):
        J['streaks']+=[q.draw(t0,t1) for q in s.sp]; t=.5*(t0+t1)
        if s.tc<t<s.tc+.14: L.append(glow(rel(s.hero,t,(.1,2.66,.5)),26*(1-(t-s.tc)/.14)))
        for m,b in s.bits:
            if t>b.t0: I.append((m,0,[flat(b.at(t0)),flat(b.at(t1))],()))
class S08(Shot):                                  # side by side, door against door
    n=80; grade=FRONT; lens=36; seed=8; hits=(1.25,2.50)
    def __init__(s):
        a,b=s.hits; S=lambda t:186-V*t; s.hero=Path('hero',S,lambda t:kf(t,[(0,-.9),(1.0,-.75),(a,-.86),(a+.35,-1.55),(1.95,-1.2),(b,-1.0),(b+.35,-1.85),(3.5,-1.5)]),psi=lambda t:sum(.045*math.exp(-4*(t-h))*math.sin(11*(t-h)) for h in s.hits if t>h),k=8); s.rival=Path('rival',lambda t:S(t)+kf(t,[(0,6.2),(.9,.9),(1.6,.35),(3.5,-.25)]),lambda t:kf(t,[(0,2.0),(.6,2.35),(1.0,2.2),(a,1.385),(a+.3,1.75),(1.95,2.3),(b,1.245),(b+.3,1.7),(3.5,1.9)]),psi=lambda t:sum(-.05*math.exp(-4*(t-h))*math.sin(12*(t-h)) for h in s.hits if t>h),k=14)
        s.sp=[]
        for i,h in enumerate(s.hits):
            for j,(y,z) in enumerate(((-1.0,.62),(.9,.55),(.1,.35))): c=lambda t,y=y,z=z:rel(s.hero,t,(1.13,y,z)); v=lambda t,c=c:(c(t+.01)-c(t-.01))/.02; s.sp.append(Sparks(330,h-.01,h+.20,c,v,cone=4.2,up=2.,I=130,seed=10*i+j,carry=(.62,1.)))
    def cam(s,t): m=.5*(s.hero.U(t)+s.rival.U(t)); S_=s.hero.S(t); p=at(S_-kf(t,[(0,7.6),(1.2,8.2),(3.4,6.6)]),kf(t,[(0,1.4),(1.5,-.2),(3.4,.9)]),.62); h=sum(math.exp(-7*(t-q)) for q in s.hits if t>q); return p,at(S_+.6,m*.9+.05,.72),kf(t,[(0,30),(1.2,35),(3.4,31)]),.9*D,1.1+1.8*h
    def extra(s,t0,t1,J,L,I):
        J['streaks']+=[q.draw(t0,t1) for q in s.sp]; t=.5*(t0+t1)
        for h in s.hits:
            if h<t<h+.2: L.append(glow(rel(s.hero,t,(1.13,-.6,.6)),16*(1-(t-h)/.2)*(.6+.4*n1d(t*40,3))))
class S09(Shot):                                  # the black car ground along the guard rail
    n=60; grade=dict(REAR,spray=.05,spray2=.12); lens=30; seed=9; t0_,t1_=.30,2.3
    def __init__(s):
        S=lambda t:112-V*t; s.rival=Path('rival',lambda t:S(t)+.3*t,lambda t:kf(t,[(0,3.4),(.30,4.74),(2.2,4.74),(2.7,4.1)]),psi=lambda t:.018*n1d(t*7,3) if t>.3 else 0,rol=lambda t:.02*ss(.3,.4,t)+.008*n1d(t*15,6),rough=1.8,k=15); s.hero=Path('hero',lambda t:S(t)-.7,lambda t:s.rival.U(t)-kf(t,[(0,2.9),(.25,2.27),(1.5,2.26),(1.9,2.6),(2.7,3.4)]),rough=1.4,k=9); s.sp=[]
        for j,(y,z,n,c0) in enumerate(((-1.9,.62,2300,3.),(-.4,.66,2600,3.),(1.35,.70,3600,3.6),(-1.2,.52,1500,2.4))):
            c=lambda t,y=y,z=z:rel(s.rival,t,(1.13,y,z)); v=lambda t,c=c:(c(t+.01)-c(t-.01))/.02; g=np.linspace(s.t0_,s.t1_,80); s.sp.append(Sparks(n,s.t0_,s.t1_,c,v,cone=c0,up=2.4,I=130,seed=30+j,rate=[.35+max(0,n1d(q*9,j+4)+.45) for q in g],carry=(.42,.96),life=(.2,.9)))
    def cam(s,t): p=rel(s.rival,t,(kf(t,[(0,-1.2),(2.6,-.6)]),kf(t,[(0,5.6),(1.2,4.4),(2.6,4.0)]),kf(t,[(0,.95),(2.6,.80)]))); return p,rel(s.rival,t,(.75,-1.6,.62)),30,-1.5*D,1.6
    def extra(s,t0,t1,J,L,I):
        J['streaks']+=[q.draw(t0,t1) for q in s.sp]; t=.5*(t0+t1)
        if s.t0_<t<s.t1_: L+=[glow(rel(s.rival,t,(1.25,y,.62)),(9+7*n1d(t*21,i))*1.0,.06) for i,y in enumerate((-1.2,1.3))]

class S10(Shot):                                  # from above: the road ahead is half closed
    n=70; grade=dict(REAR,spray=.55,spray2=.5,exp=.74,con=1.55,haze=.0006); lens=30; seed=10; f=2.8
    def __init__(s): S=lambda t:44-50*t; s.hero=Path('hero',S,lambda t:kf(t,[(0,-.4),(.9,-1.6),(2,-2.1),(2.8,-2.1)]),k=16); s.rival=Path('rival',lambda t:S(t)+kf(t,[(0,2.6),(1.2,.6),(2.8,1.2)]),lambda t:kf(t,[(0,3.1),(.8,1.35),(1.05,1.0),(1.4,1.5),(2.8,1.7)]),k=17)
    def cam(s,t): S_=s.hero.S(t); return at(S_+kf(t,[(0,4.2),(1.1,9.5),(2.0,15.5),(2.8,17.5)]),kf(t,[(0,1.3),(2.8,.5)]),kf(t,[(0,18.5),(1.1,14.5),(2.0,10.2),(2.8,8.4)])),at(S_-kf(t,[(0,-.4),(1.1,1.2),(2.0,8.5),(2.8,15)]),kf(t,[(0,.5),(2.8,.1)]),.3),kf(t,[(0,28),(2.8,29)]),kf(t,[(0,.10),(1.4,0)]),1.0
class S11(Shot):                                  # behind both: the open lane is taken, the other one ends
    n=60; grade=dict(REAR,spray=.12,spray2=.12); lens=31; seed=11
    def __init__(s): S=lambda t:6-50*t; s.hero=Path('hero',lambda t:S(t)-kf(t,[(0,.4),(1.2,2.2),(2.8,8.2)]),lambda t:kf(t,[(0,-1.7),(.9,-1.35),(1.4,-2.1),(2.8,-2.25)]),k=18); s.rival=Path('rival',lambda t:S(t)+kf(t,[(0,0),(2.3,0),(2.8,.5)]),lambda t:kf(t,[(0,1.9),(.8,1.1),(1.15,.97),(1.6,1.75),(2.8,1.62)]),pit=lambda t:.030*ss(2.2,2.45,t),k=19); s.H=None
    def cam(s,t): S_=s.rival.S(t); return at(S_+kf(t,[(0,8.6),(1.4,7.4),(2.8,7.0)]),kf(t,[(0,-.3),(1.4,-.1),(2.8,.3)]),kf(t,[(0,.95),(1.1,1.5),(2.8,2.15)])),at(S_-kf(t,[(0,3),(2.8,9)]),kf(t,[(0,.1),(2.8,.0)]),.80),kf(t,[(0,33),(2.8,28)]),-.8*D,1.35
    def dyn(s,t0,t1):
        if s.H is None: s.H=cones(s.o,s.rival,0,2.8,seed=4,up=(4.5,9.0))
        return parts(s.H,t0,t1)
    def extra(s,t0,t1,J,L,I):
        t=.5*(t0+t1)
        if t>2.25: R,p=s.rival.pose(t); L+=[ball(R@np.array([x,2.05,.93])+p,[q*ss(2.25,2.32,t) for q in(15,.35,.2)],.10) for x in(-.5,.5)]
class S12(Shot):                                  # what the barrier sees
    n=30; grade=dict(FRONT,exp=.33,beam=.002); lens=30; seed=12; f=2.4; IMP=-126.45
    def __init__(s): e=30/FPS; S=lambda t:s.IMP+41*(e-t)+3.6*(e-t)**2; s.rival=Path('rival',S,lambda t:kf(t,[(0,1.9),(1.25,1.62)]),pit=lambda t:.034,psi=lambda t:.03*math.sin(t*9),rough=1.6,k=20); s.hero=Path('hero',lambda t:S(t)-kf(t,[(0,7),(1.25,10)]),lambda t:-2.25,k=21); s.H=None
    def cam(s,t): return at(-128.55,2.62,kf(t,[(0,.62),(1.25,.70)])),at(-120,1.55,kf(t,[(0,.95),(1.25,.80)])),29,1.5*D,.8+2.2*ss(.5,1.25,t),max(1.6,s.rival.S(t)-2.4+128.5)
    def dyn(s,t0,t1):
        if s.H is None: s.H=cones(s.o,s.rival,-.8,1.3,seed=7,up=(1.5,4.5))
        return parts(s.H,t0,t1)
# ================================================================ the crash
def quatR(q): w,x,y,z=q/np.linalg.norm(q); return np.array([[1-2*(y*y+z*z),2*(x*y-w*z),2*(x*z+w*y)],[2*(x*y+w*z),1-2*(x*x+z*z),2*(y*z-w*x)],[2*(x*z-w*y),2*(y*z+w*x),1-2*(x*x+y*y)]])
class Wreck:                                      # the black car from the moment it meets the concrete (t = 0)
    def __init__(s):
        q=np.load(RT+'/data/crash.npz'); s.o=q['o'].astype(float); s.dt=float(q['dt']); s.boom=float(q['boom']); s.cg=q['cg']; s.hull=q['hull'].astype(float); s.S0_=-126.45; s.u0=1.62; s.vp=41.; n=len(s.o)
        # where the ground hit it: dents grow at the points that touched, in the car's own axes
        N=s.o[:,13]; s.D=[]; i=0; k0=int(.30/s.dt)
        while i<n:
            if i>k0 and N[i]>2.2e4:
                j=i
                while j<n and N[j]>1.2e4: j+=1
                m=i+int(np.argmax(N[i:j])); R=quatR(s.o[m,3:7]); W=(s.hull-s.cg)@R.T+s.o[m,:3]; g=np.array([ground(x,y) for x,y in W[:,:2]]); d=W[:,2]-g; b=np.argsort(d)[:3]; p=s.hull[b].mean(0); J=N[i:j].sum()*s.dt/1450.
                if J>.7 and len(s.D)<11: s.D.append((i*s.dt,max((j-i)*s.dt*.6,.03),p,R.T@np.array([0,0,1.]),min(.085+.040*J,.34)))
                i=j
            i+=1
        r=np.random.default_rng(8); s.seeds=r.uniform(0,40,20)
    def row(s,t):
        x=min(max(t/s.dt,0),len(s.o)-1.001); i=int(x); f=x-i; a,b=s.o[i],s.o[i+1].copy()
        if np.dot(a[3:7],b[3:7])<0: b[3:7]*=-1
        return a*(1-f)+b*f
    def pose(s,t):                                # rotation and place of the car's own origin
        if t<=0: a=center(s.S0_)[2]; R=rz(-a); S_=s.S0_-s.vp*t; return euler((.034*(1-ss(-.07,0,t)),0,-center(S_)[2])),at(S_,s.u0+(-t)*.25,zroad(S_,s.u0)+.004+.031*ss(-.1,0,t))
        q=s.row(t); R=quatR(q[3:7]); return R,q[:3]-R@s.cg
    def vel(s,t,p): q=s.row(max(t,0)); return q[7:10]+np.cross(q[10:13],np.asarray(p)-q[:3]) if t>0 else (at(-127,0)-at(-126,0))*s.vp
    def dents(s,t):
        c=1-(1-min(max(t/.075,0),1))**2.2; D_=[]
        if c<=0: return D_
        D_.append(crush((0,-2.42,.5),(0,1,0),.92*c,2.05,.35,1.05,.150,3.5,1.7)); D_.append(dent((.85,-2.0,.6),(-.45,1,.15),.26*c,(.8,1.0,.8),.06*c,5,3.))
        for i,(t0,T,p,d,dep) in enumerate(s.D):
            q=min(max((t-t0)/T,0),1)
            if q>0: q=1-(1-q)**2; e=np.abs(d); D_.append(dent(p,d,dep*q,(.95-.25*e[0],1.05-.3*e[1],.75-.2*e[2]),.055*q,3.6+.35*i,float(s.seeds[i])))
        return D_
    def spin(s,t): return 107.*.5*0+ (300-s.S0_)/.384 + s.vp/.384*(min(t,0)+(1-math.exp(-1.1*max(t,0)))/1.1)
class Pieces:                                     # hundreds of small bits, all moved together
    def __init__(s,sets,T,seed=2,dt=1/200.):
        r=np.random.default_rng(seed); s.dt=dt; t0=[];p=[];v=[];sc=[];me=[];rr=[]; 
        for names,n,tb,pos,vel,size,rad in sets: t=tb[0]+(tb[1]-tb[0])*r.random(n); t0.append(t); a=[pos(q,r) for q in t]; p.append(np.array([x[0] for x in a])); v.append(np.array([vel(q,x[1],r) for q,x in zip(t,a)])); k=r.uniform(*size,n); sc.append(k); me+=[names[int(i)] for i in r.integers(0,len(names),n)]; rr.append(k*rad)
        s.t0=np.concatenate(t0); p=np.concatenate(p); v=np.concatenate(v); s.sc=np.concatenate(sc); s.me=me; rad=np.concatenate(rr); n=len(s.t0); s.T0=s.t0.min(); m=int((T-s.T0)/dt)+2; s.P=np.zeros((m,n,3),np.float32); s.A=np.zeros((m,n),np.float32); s.ax=r.normal(0,1,(n,3)); s.ax/=np.linalg.norm(s.ax,axis=1,keepdims=True); w=r.uniform(6,42,n)/np.clip(s.sc,.6,2); a=r.uniform(0,6,n); dr=np.clip(.9/np.maximum(rad*22,.3),.05,1.1); pu=p.copy(); gz=np.array([ground(x,y) for x,y in p[:,:2]])
        for i in range(m):
            t=s.T0+i*dt; on=(t>=s.t0); s.P[i]=p; s.A[i]=a; h=dt*on; v[:,2]-=9.81*h; v*=(1-dr*h*np.clip(np.linalg.norm(v,axis=1)/14,.15,2.))[:,None]; p=p+v*h[:,None]; a=a+w*h
            if i%6==0: gz=np.array([ground(x,y) if o_ else 0. for (x,y),o_ in zip(p[:,:2],on)])
            b=on&(p[:,2]<gz+rad*.5); hard=b&(v[:,2]<-.8); soft=b&~hard; p[b,2]=(gz+rad*.5)[b]; v[hard,2]*=-r.uniform(.18,.42,hard.sum()); v[hard,:2]*=.66; w[hard]*=.6; v[soft,2]=0; v[soft,:2]*=.965; w[soft]*=.93
    def inst(s,I,t0,t1):
        if t1<=s.T0: return
        def g(t): x=min(max((t-s.T0)/s.dt,0),len(s.P)-1.001); i=int(x); f=x-i; return s.P[i]*(1-f)+s.P[i+1]*f,s.A[i]*(1-f)+s.A[i+1]*f
        p0,a0=g(t0); p1,a1=g(t1); k=s.ax; on=np.flatnonzero(s.t0<t1)
        def rm(a): c,q=np.cos(a),np.sin(a); x,y,z=k[:,0],k[:,1],k[:,2]; C=1-c; return np.stack([c+x*x*C,y*x*C+z*q,z*x*C-y*q,x*y*C-z*q,c+y*y*C,z*y*C+x*q,x*z*C+y*q,y*z*C-x*q,c+z*z*C],1)*s.sc[:,None]
        X=np.concatenate([rm(a0),p0,rm(a1),p1],1).reshape(-1,2,12)
        for i in on: I.append((s.me[i],0,X[i],()))

class Dust:                                       # soft clouds: concrete dust, spray and smoke knocked up by a blow
    def __init__(s,n,t0,t1,pos,vel,r=(.12,.45),grow=1.1,tau=1.1,life=1.6,col=(.42,.38,.40),drag=3.2,rise=.25,seed=1):
        g=np.random.default_rng(seed); tb=t0+(t1-t0)*g.random(n); s.tb=tb; a=[pos(t,g) for t in tb]; s.p=np.array(a); s.v=np.array([vel(t,p,g) for t,p in zip(tb,a)]); s.r=g.uniform(*r,n); s.g=grow*g.uniform(.6,1.3,n); s.tau=tau*g.uniform(.5,1.3,n); s.life=life*g.uniform(.6,1.4,n); s.k=drag*g.uniform(.6,1.5,n); s.sd=g.random(n); s.col=np.array(col)*g.uniform(.72,1.15,(n,1)); s.rise=rise
    def draw(s,t0,t1,wind=(0,0,0)):
        t=.5*(t0+t1); m=t>s.tb
        if not m.any(): return np.zeros((0,12))
        a=(t-s.tb)[m]; f=lambda a:s.p[m]+s.v[m]*((1-np.exp(-s.k[m]*a))/s.k[m])[:,None]+np.array([0,0,s.rise])*a[:,None]+np.array(wind)*a[:,None]; h=.5*(t1-t0); p0,p1=f(np.maximum(a-h,0)),f(a+h); r=s.r[m]+s.g[m]*np.sqrt(np.maximum(a,0)); tau=s.tau[m]*(s.r[m]/r)**1.25*np.exp(-a/s.life[m])*np.clip(a/.012,0,1); q=np.concatenate([p0,p1,r[:,None],tau[:,None],s.col[m],s.sd[m][:,None]],1); q[:,2]=np.maximum(q[:,2],.06+.35*r); q[:,5]=np.maximum(q[:,5],.06+.35*r); return q[tau>.004]
class Crash(Shot):                                # everything that belongs to the wreck; the shots only bring a camera
    grade=SIDE; T0=-.075; rate=((0,.3),(10,.1)); hood,glass,wfl,door,doorR=.055,.028,.045,1.16,2.33; burnt=None; spp=10
    _c={}
    def __init__(s):
        s.W=W=Wreck(); g=[s.T0]
        for f in range(s.n+2): g.append(g[-1]+kf(f+.5,s.rate)/FPS)
        s.TT=np.array(g); s.make()
    def T(s,f):
        if f<0: return s.TT[0]+f*(s.TT[1]-s.TT[0])
        i=min(int(f),len(s.TT)-2); return s.TT[i]+(f-i)*(s.TT[i+1]-s.TT[i])
    def part(s,c,t0,v,w,r,**k): R,p=s.W.pose(t0); q=R@np.array(c,float)+p; return Body(t0,q,s.W.vel(t0,q)+np.array(v),R@np.array(w,float),R=R,r=np.array(r,float) if hasattr(r,'__len__') else r,c=c,**k)
    def make(s):
        if 'B' not in Crash._c:
            W=s.W; fw=at(-131,1.6)-at(-130,1.6); lf=at(-130,1)-at(-130,0); z=np.array([0,0,1.]); C=Crash._c
            C['B']={'@rv_hood':s.part((0,-1.45,.74),s.hood,-fw*5.5+z*7.0+lf*1.2,(-8.5,1.6,2.2),(.95,.55,.05),T=5.,e=.3),'@rv_WheelFrontL':s.part((.9755,-1.10,.42),s.wfl,lf*4.6+z*5.2-fw*7,(66,4,9),(.13,.37,.37),T=6.,e=.52,mu=.25),'@rv_doorL':s.part((.97,-.15,.62),s.door,lf*2.6+z*2.4,(1,-5,2),(.07,.8,.45),T=5.,e=.3),'@rv_doorR':s.part((-.97,-.15,.62),s.doorR,-lf*2.0+z*3.4,(2,4,-3),(.07,.8,.45),T=5.,e=.3)}
            front=lambda t,g:(at(-129.05+g.normal(0,.22),g.uniform(.75,3.0),g.uniform(.05,1.12)),None); fr2=lambda t,g:((lambda q:(q,None))(W.pose(t)[0]@np.array([g.uniform(-1,1),g.uniform(-1.9,-1.2),g.uniform(.25,.85)])+W.pose(t)[1])); scr=lambda t,g:(W.pose(t)[0]@np.array([g.uniform(-.75,.75),g.uniform(-1.35,-.45),g.uniform(.88,1.10)])+W.pose(t)[1],None); side=lambda t,g:(W.pose(t)[0]@np.array([g.choice([-1,1])*g.uniform(.8,.95),g.uniform(-.6,.6),g.uniform(.85,1.05)])+W.pose(t)[1],None)
            G=['@glass%d'%i for i in range(4)]; K=['@bit%d'%i for i in range(4)]; N_=['@pan%d'%i for i in range(4)]; Q=['@rock%d'%i for i in range(4)]
            sets=[(Q,190,(0,.05),front,lambda t,q,g:fw*g.uniform(-4,24)+lf*g.normal(0,5.5)+z*g.uniform(0,9),(.25,1.9),.08),(Q,26,(0,.03),front,lambda t,q,g:fw*g.uniform(2,14)+lf*g.normal(0,3.5)+z*g.uniform(1,6),(2.2,4.2),.08),(K,150,(.004,.09),fr2,lambda t,q,g:fw*g.uniform(12,42)+lf*g.normal(0,6)+z*g.uniform(-1,10),(.35,1.5),.05),(N_,46,(.01,.09),fr2,lambda t,q,g:fw*g.uniform(10,38)+lf*g.normal(0,5)+z*g.uniform(0,9),(.5,1.5),.05),(G,340,(s.glass,.10),scr,lambda t,q,g:fw*g.uniform(30,46)+lf*g.normal(0,2.8)+z*g.uniform(-1,6),(.6,2.3),.012),(G,150,(.05,.14),side,lambda t,q,g:fw*g.uniform(26,40)+lf*g.normal(0,3.2)+z*g.uniform(-1,5),(.5,1.6),.012)]
            for i,(t0,T,p,d,dep) in enumerate(W.D[:3]):
                hp=lambda t,g,p=p:(W.pose(t)[0]@(p+g.normal(0,.22,3))+W.pose(t)[1],None); hv=lambda t,q,g:fw*g.uniform(8,30)+lf*g.normal(0,4.5)+z*g.uniform(.5,8); sets+=[(K,46,(t0,t0+T),hp,hv,(.3,1.4),.05),(N_,16,(t0,t0+T),hp,hv,(.5,1.6),.05),(G,90,(t0,t0+T),hp,hv,(.6,2.),.012)]
            C['P']=Pieces(sets,5.2); X={n:x for n,m,x in s.idx()['dyn']}; H={}
            for n,v,w in(('dyn_barA',fw*7.6+lf*2.6+z*2.0,(1.6,2.2,2.6)),('dyn_barB',fw*4.2+lf*3.6+z*.7,(-.6,1.4,-2.2)),('dyn_bar0',fw*6.4-lf*1.5+z*1.7,(-1.,2.4,-1.7)),('dyn_bar1',fw*3.6-lf*.5+z*.5,(.3,.9,.8)),('dyn_bar2',fw*1.8+z*.2,(0,.35,-.3))): H[n]=thrown(X[n],(0,.03,.55),{'dyn_barA':0.,'dyn_barB':.012,'dyn_bar0':.024,'dyn_bar1':.05,'dyn_bar2':.08}[n],v,w,r=np.array([.78,.22,.55]),T=4.,e=.15,mu=.8)
            C['H']=H; b=W.boom; prop=lambda t0,c,v,w,r:Body(t0,c,v,w,r=np.array(r,float),c=c,T=5.,e=.25,mu=.7); C['G']={'flo1':prop(2.40,at(-200.8,-6.25,.55),fw*13+z*5+lf*1.5,lf*-7+z*3,(.6,.6,.62)),'gen':prop(2.585,at(-203,-5.7,.35),fw*9+z*6.5+lf*3,lf*-6+fw*4,(.6,.8,.4)),'flo2':prop(b+.05,at(-211.8,-6.1,.55),fw*9+z*6.5+lf*2.5,lf*-8+z*4,(.6,.6,.62)),'tyre':prop(b+.04,at(-210.5,-5.9,.2),fw*10+z*9+lf*3,lf*-9,(.33,.33,.12))}
            C['M']=[Body(.004,at(-129.7,2.0,1.18),fw*21+lf*3+z*8.5,(20,9,3),r=.07,T=4.,e=.5),Body(.016,at(-129.3,3.4,1.18),fw*13+lf*5+z*6.5,(9,20,3),r=.07,T=4.,e=.5)]
            c0=lambda t:at(-128.95-6*max(t,0),1.9,.45); C['S']=[Sparks(1050,0,.085,lambda t:c0(t)+0,lambda t:fw*26,cone=15,up=8,I=170,seed=61,carry=(.2,1.2),life=(.25,1.2),w=(.0009,.0026)),Sparks(700,.0,.05,lambda t:at(-128.95,2.4,.25),lambda t:fw*8,cone=14,up=7,I=150,seed=62,life=(.2,.9))]
            for i,(t0,T,p,d,dep) in enumerate(W.D[:3]):
                hp=lambda t,p=p:W.pose(t)[0]@p+W.pose(t)[1]; C['S'].append(Sparks(1300,t0-.01,t0+T+.12,hp,lambda t,hp=hp:(W.vel(t,hp(t))*[1,1,0]),cone=7,up=4.5,I=160,seed=70+i,carry=(.35,1.),life=(.25,1.1),w=(.0009,.0026)))
            dp=lambda t,g:at(-129.0+g.normal(0,.35),g.uniform(.7,3.1),g.uniform(.05,1.05)); dv=lambda t,p,g:fw*g.uniform(-9,30)+lf*g.normal(0,7.5)+z*g.uniform(-.5,9.5); C['D']=[Dust(420,0,.06,dp,dv,r=(.08,.34),grow=1.15,tau=1.25,life=1.9,drag=4.2,seed=81)]
            for i,(t0,T,p,d,dep) in enumerate(W.D[:3]):
                hp=lambda t,g,p=p:W.pose(t)[0]@(p+g.normal(0,.3,3))+W.pose(t)[1]; C['D'].append(Dust(130,t0,t0+T+.1,hp,lambda t,p,g:fw*g.uniform(2,17)+lf*g.normal(0,4)+z*g.uniform(0,4.5),r=(.08,.3),grow=.95,tau=.75,life=.9,col=(.30,.29,.33),drag=3.5,seed=90+i))
        s.C=Crash._c
    _i=None
    def idx(s):
        if Crash._i is None: Crash._i=pickle.load(open(RT+'/data/scene.idx','rb'))
        return Crash._i
    dustcol=(1,1,1)
    def dyn(s,t0,t1): return parts(s.C['H'],t0,t1)
    def extra(s,t0,t1,J,L,I):
        W=s.W; t=.5*(t0+t1); C=s.C; R0_,p0=W.pose(t0); R1_,p1=W.pose(t1); X2=[flat(M(R0_,p0)),flat(M(R1_,p1))]; fl,ex=(8,(s.burnt(t),)) if s.burnt and s.burnt(t)>0 else (0,()); loose={'@rv_hood':s.hood,'@rv_WheelFrontL':s.wfl,'@rv_doorL':s.door,'@rv_doorR':s.doorR}
        for b in ('@rival','@rv_hood','@rv_doorL','@rv_doorR','@rv_glass','@rv_lamps','@rv_tail'):
            if b=='@rv_glass' and t>s.glass or b=='@rv_lamps' and t>.012 or b=='@rv_tail' and t>W.boom+.05: continue
            if b in loose and t>loose[b]: q=C['B'][b]; c=M(np.eye(3),-q.c); I.append((b,fl,[flat(q.at(t0)@c),flat(q.at(t1)@c)],ex)); d=W.dents(loose[b])
            else: I.append((b,fl,X2,ex)); d=W.dents(t)
            if d: s.bent.append((b,d))
        c=1-(1-min(max(t/.075,0),1))**2; o=s.idx()
        for i,w in enumerate(CARS['rival']['wheels']):
            b='@'+w
            if b in loose and t>loose[b]: q=C['B'][b]; I.append((b,fl,[flat(q.at(t0+(t1-t0)*k/5)) for k in range(6)],ex)); continue
            of=np.array(o['groups'][w]['offset']); toe=cam_=0.
            if i<2: of=of+np.array([0,.36,.05])*c; toe=(.30 if i==0 else -.24)*c; cam_=.16*c*(1 if i else -1)
            elif t>1.6: q=ss(1.6,1.68,t); cam_=.17*q*(1 if i==2 else -.6); toe=.10*q
            I.append((b,fl,[flat(M(R0_*(1-k/5)+R1_*k/5,p0*(1-k/5)+p1*k/5)@M(rz(toe)@ry(cam_)@rx(W.spin(t0+(t1-t0)*k/5)),of)) for k in range(6)],ex))
        if t<0: L+=carlamps('rival',R0_,p0); J['lamps']+=beams('rival',R0_,p0,s.grade['lamp2'])
        for q in C['M']:
            if t>q.t0: I.append(('@amber',1,[flat(q.at(t0)),flat(q.at(t1))],())); L.append(ball(q.at(t)[:3,3],(30,11,.6),.08))
        C['P'].inst(I,t0,t1); J['streaks']+=[q.draw(t0,t1) for q in C['S']]
        for q in C['D']: d=q.draw(t0,t1); d[:,8:11]*=np.array(s.dustcol); J['puffs'].append(d)
        if 0<t<.11: L.append(glow(at(-129.2-20*t,1.9,.55),170*(1-t/.11)**1.5,.22))
        for t_,T,p,d,dep in W.D[:3]:
            if t_<t<t_+T+.08: L.append(glow(R0_@p+p0+np.array([0,0,.12]),60*(1-(t-t_)/(T+.08)),.12))
    def beaconskip(s,t): return t>0
    def props(s,t0,t1): return {g:(b.at(t0)@M(np.eye(3),-b.c),b.at(t1)@M(np.eye(3),-b.c)) for g,b in s.C['G'].items() if t1>b.t0}
    def dark(s,t,g): return t>(2.41 if g=='flo1' else s.W.boom+.02)
    def focus(s): return None
class S13(Crash):                                 # the blow, five times slower
    n=110; T0=-.0790; rate=((0,.30),(9,.105),(46,.115),(80,.25),(112,.52)); sh=.5; seed=13; f=2.8; dustcol=(1.12,.96,.95); grade=dict(SIDE,exp=.50,con=1.50,lamp2=30,bloom=.65)
    hero=None
    def cam(s,t):
        R,p=s.W.pose(max(t,-.02)); a=kf(t,[(-.07,0),(.10,.06),(.35,.35),(.9,.80)]); c=at(kf(t,[(-.07,-130.4),(.2,-131.3),(.9,-135.5)]),kf(t,[(-.07,-4.0),(.3,-4.4),(.9,-5.2)]),kf(t,[(-.07,.72),(.3,.85),(.9,.75)])); q=mix(at(-127.9,1.7,.72),p+np.array([0,0,.6]),kf(t,[(-.07,0),(.12,.35),(.3,.85),(.9,.95)])); return c,q,kf(t,[(-.07,31),(.4,29),(.9,31)]),0,.6+2.5*math.exp(-max(t,0)/.05)*(t>0)

class S14(Crash):                                 # it comes rolling down the road and past the lens
    n=90; T0=.66; rate=((0,.50),(20,.40),(36,.56),(64,.54),(90,.50)); sh=.42; seed=14; f=2.8; dustcol=(1.0,1.0,1.1); grade=dict(SIDE,exp=.98,con=1.48,lamp2=0,sat=1.15)
    def cam(s,t):
        R,p=s.W.pose(t); q0=np.array([p[0],p[1],p[2]*.8+.25]); lead=s.W.pose(min(t+.10,3.))[1]; a=mix(q0,lead,.4); a[2]=max(a[2],.5); return at(-187.5,2.3,kf(t,[(.6,.55),(1.9,.75),(2.6,1.0)])),a,kf(t,[(.6,44),(1.3,34),(1.8,22),(2.2,24),(2.7,30)]),kf(t,[(.6,0),(1.8,.05),(2.6,-.02)]),1.0+1.6*sum(math.exp(-max(t-d[0],0)/.09)*(t>d[0]) for d in s.W.D[:3])

def fireglow(J,L,I,lamps,gain=1.):                # the flames light the road and the rocks, and shine in the wet
    for q in lamps[0][:9]: L.append(ball(q[:3],[v*gain for v in q[3:6]],q[6],1))
    for q in lamps[1][:34]: k=q[6]*1.45/.07; I.append(('@amber',5,[[k,0,0,0,k,0,0,0,k,*q[:3]]],tuple(v*gain*.26 for v in q[3:6])))
class S15(Crash):                                 # into the drums
    n=100; T0=2.315; rate=((0,.46),(16,.40),(24,.36),(50,.42),(104,.46)); sh=.5; seed=15; f=2.8; grade=dict(SIDE,exp=.66,con=1.42,lamp2=0,sat=1.12,bloom=.95,haze=.0008)
    def __init__(s):
        super().__init__(); import fire; b=s.W.boom; s.cloud=fire.Cloud('S15','boom',[.5*(s.T(f-s.sh/2)+s.T(f+s.sh/2))-b for f in range(s.n)]); s.burnt=lambda t:.95*ss(b+.05,b+1.0,t); fw=at(-208,-6)-at(-207,-6); lf=at(-207,-5)-at(-207,-6); z=np.array([0,0,1.]); s.K=S15.drums(s)
        c=lambda t:at(-206.8,-6.0,1.0); s.sp=[Sparks(900,b,b+.34,c,lambda t:fw*6+z*6,cone=27,up=13,I=130,seed=151,carry=(.2,1.6),life=(.3,2.4),w=(.0020,.0085)),Sparks(420,b+.2,b+1.3,c,lambda t:z*8,cone=12,up=9,I=80,seed=152,life=(.6,2.6),w=(.002,.006))]; s.sp[0].k=s.sp[0].k*.5
    def drums(s):
        b=s.W.boom; X={n:x for n,m,x in s.idx()['dyn']}; r=np.random.default_rng(5); K={}; fw=at(-208,-6)-at(-207,-6); lf=at(-207,-5)-at(-207,-6); z=np.array([0,0,1.])
        for i in range(8): n='dyn_drum%d'%i; p=X[n][9:12]; d=(p-at(-206.6,-6.3)); d[2]=0; d/=np.linalg.norm(d)+1e-6; v=d*r.uniform(5,13)+fw*r.uniform(2,10)+lf*r.uniform(-1,5)+z*r.uniform(8,17); K[n]=thrown(X[n],(0,0,.45),b+[0,.05,.02,.11,.06,.2,.24,.3][i],v,r.normal(0,8,3),r=np.array([.3,.3,.45]),T=5.,e=.3)
        return K
    def dyn(s,t0,t1): H=dict(parts(s.C['H'],t0,t1)); H.update(parts(s.K,t0,t1)); return H
    def cam(s,t): b=s.W.boom; p=s.W.pose(min(t,b+.1))[1]; k=9*math.exp(-max(t-b-.02,0)/.16)*(t>b+.02); return at(kf(t,[(2.29,-223.5),(4.2,-225.5)]),kf(t,[(2.29,1.2),(4.2,1.7)]),kf(t,[(2.29,.85),(4.2,1.05)])),mix(p*[1,1,.6]+[0,0,.8],at(-207,-5.2,kf(t,[(b,1.6),(b+.6,4.2),(b+1.6,6.0)])),ss(b-.10,b+.35,t)),kf(t,[(2.29,36),(b,31),(b+.7,24),(4.2,22)]),0,1.0+k
    def extra(s,t0,t1,J,L,I):
        super().extra(t0,t1,J,L,I); J['streaks']+=[q.draw(t0,t1) for q in s.sp]; J['cloud']=J['fr']; fireglow(J,L,I,s.cloud.lamps[J['fr']])
    def fire(s,R): return lambda img,z,J,o,C:s.cloud.draw(J['cloud'],img,z,J,C)

class S16(Crash):                                 # the red car slides to a stop with the fire behind it
    n=90; T0=0; rate=((0,1.),(1,1.)); sh=.36; seed=16; f=2.4; grade=dict(SIDE,exp=.62,con=1.42,lamp2=0,sat=1.14,bloom=.95,haze=.0008,spray=.75)
    def __init__(s):
        super().__init__(); import fire; b=s.W.boom; s.TT=b+.52+np.arange(s.n+3)/FPS; s.cloud=fire.Cloud('S16','wide',[.5*(s.T(f-s.sh/2)+s.T(f+s.sh/2))-b for f in range(s.n)]); s.burnt=lambda t:.95*ss(b+.05,b+1.0,t); s.K=S15.drums(s); t0=b+.52; v0,ac=19.5,6.4; te=v0/ac; X=lambda t:min(t-t0,te); S=lambda t:-221.6-v0*X(t)+.5*ac*X(t)**2
        s.hero=Path('hero',S,lambda t:kf(t-t0,[(-.1,-1.9),(1.2,-1.0),(3.2,.15)]),psi=lambda t:kf(t-t0,[(-.2,.10),(.9,.62),(2.2,1.52),(3.05,1.74),(3.3,1.73)]),rol=lambda t:-.030*ss(0,.8,t-t0)*(1-ss(te-.05,te+.12,t-t0))+.013*math.exp(-5*max(t-t0-te,0))*math.sin(15*max(t-t0-te,0)),k=22); s.hero.spin=lambda t:0.7; s.t0=t0
    def dyn(s,t0,t1): H=dict(parts(s.C['H'],t0,t1)); H.update(parts(s.K,t0,t1)); return H
    def cam(s,t): u=t-s.t0; c=s.hero.pose(t)[1]; return at(kf(u,[(0,-262.5),(3.9,-260.8)]),kf(u,[(0,1.0),(3.9,1.7)]),kf(u,[(0,.46),(3.9,.62)])),mix(c+np.array([0,0,.85]),at(-207,-5.6,5.0),kf(u,[(0,.16),(2.5,.24),(3.9,.30)])),kf(u,[(0,46),(2.2,35),(3.9,34)]),-.6*D,.9,np.linalg.norm(c-at(-262,1.2,.5))
    def extra(s,t0,t1,J,L,I): super().extra(t0,t1,J,L,I); J['cloud']=J['fr']; fireglow(J,L,I,s.cloud.lamps[J['fr']],1.15)
    def fire(s,R): return lambda img,z,J,o,C:s.cloud.draw(J['cloud'],img,z,J,C)
class Back(Path):                                 # a car driving the other way, back up the road
    def pose(s,t):
        s0,u0=s.S(t),s.U(t); v=max(-s.v(t),.5); du=(s.U(t+.02)-s.U(t-.02))/.04; a=center(s0)[2]; s.steer=s.stx(t); k=s.k; return euler((.0025*n1d(t*3,k)+s.pit(t),.003*n1d(t*2.3,k+1),-a+math.pi-math.atan2(du,v)+s.psi(t))),at(s0,u0,zroad(s0,u0)+.003*n1d(t*3.1,k+2))
    def spin(s,t): return s.S(t)/CARS[s.name]['rad']
    def trail(s,t,amt,seed): q=super().trail(t,amt,seed); q[4]=0.; return q
class S17(Crash):                                 # afterwards: the red car drives home past the fire, into the morning
    n=130; T0=0; rate=((0,1.),(1,1.)); sh=.36; seed=17; f=3.2; spp=14; grade=dict(FRONT,exp=.36,lamp=30,lamp2=0,bloom=.8,haze=.0009)
    def __init__(s):
        super().__init__(); import fire; b=s.W.boom; s.TT=b+15.+np.arange(s.n+3)/FPS; s.t0=s.TT[0]; s.cloud=fire.Cloud('S17','burn',[.5*(s.T(f-s.sh/2)+s.T(f+s.sh/2))-s.t0+.1 for f in range(s.n)]); s.burnt=lambda t:1.; s.K=S15.drums(s); s.hero=Back('hero',lambda t:-238.5+kf(t-s.t0,[(0,0),(1,6.6),(2,15.2),(3,25.6),(4,37.8),(5.6,60)]),lambda t:kf(t-s.t0,[(0,-1.6),(1.6,1.7),(3.,2.2),(5.6,1.8)]),k=22)
    def dyn(s,t0,t1): H=dict(parts(s.C['H'],t0,t1)); H.update(parts(s.K,t0,t1)); return H
    def cam(s,t):
        u=t-s.t0; p=at(-233.5,-11.5,0)+np.array([0,0,kf(u,[(0,8.6),(5.5,11.2)])]); b=kf(u,[(0,-1),(5.5,3)])*D; e=kf(u,[(0,-9.5),(3,-7.5),(5.5,-3.5)])*D; return p,p+30*np.array([math.sin(b)*math.cos(e),math.cos(b)*math.cos(e),math.sin(e)]),kf(u,[(0,22),(5.5,23)]),0,.4,26.
    def fade(s,f): return 1-ss(s.n-38,s.n-4,f)
    def extra(s,t0,t1,J,L,I): super().extra(t0,t1,J,L,I); J['cloud']=J['fr']; fireglow(J,L,I,s.cloud.lamps[J['fr']],1.2)
    def fire(s,R): return lambda img,z,J,o,C:s.cloud.draw(J['cloud'],img,z,J,C)
