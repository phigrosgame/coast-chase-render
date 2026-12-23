# the road, the cars and the frame file read by ct2
import numpy as np, struct, pickle, math
f32=np.float32; D=np.pi/180
def rx(a): c,s=np.cos(a),np.sin(a); return np.array([[1,0,0],[0,c,-s],[0,s,c]])
def ry(a): c,s=np.cos(a),np.sin(a); return np.array([[c,0,s],[0,1,0],[-s,0,c]])
def rz(a): c,s=np.cos(a),np.sin(a); return np.array([[c,-s,0],[s,c,0],[0,0,1]])
def M(R,p): m=np.eye(4); m[:3,:3]=R; m[:3,3]=p; return m
def flat(m): return np.concatenate([m[:3,0],m[:3,1],m[:3,2],m[:3,3]]).astype(f32)
def unflat(a): m=np.eye(4); m[:3,0],m[:3,1],m[:3,2],m[:3,3]=a[:3],a[3:6],a[6:9],a[9:12]; return m
def euler(r): return rz(r[2])@ry(r[1])@rx(r[0])
def look(cam,tgt,roll=0):
    f=np.asarray(tgt,float)-cam; f/=np.linalg.norm(f); r=np.cross(f,[0,0,1]); r/=np.linalg.norm(r); u=np.cross(r,f); c,s=np.cos(roll),np.sin(roll); r,u=r*c+u*s,u*c-r*s; return np.concatenate([cam,r,u,f])
# ---- the coast road: s runs along it (cars drive towards smaller s), u across it (+u is the sea side)
R0,S0,R1=330.,14.,270.
def center(s):
    if s>S0: a=(s-S0)/R0; return R0*(1-math.cos(a)),S0+R0*math.sin(a),a
    if s<-S0: a=(-S0-s)/R1; return R1*(1-math.cos(a)),-S0-R1*math.sin(a),-a
    return 0.,s,0.
def at(s,u,z=0.): x,y,a=center(s); return np.array([x+u*math.cos(a),y-u*math.sin(a),z])
def su(x,y):                                      # back from the map to road coordinates
    if y<-S0: dx,dy=R1-x,-S0-y; a=math.atan2(dy,dx); return -S0-R1*a,R1-math.hypot(dx,dy)
    if y>S0: dx,dy=R0-x,y-S0; a=math.atan2(dy,dx); return S0+R0*a,R0-math.hypot(dx,dy)
    return y,x
nrng=np.random.default_rng(3); NG=nrng.random((64,512))
def n1(x,y):
    xi,yi=np.floor(x).astype(int),np.floor(y).astype(int); fx,fy=x-xi,y-yi; fx=fx*fx*(3-2*fx); fy=fy*fy*(3-2*fy); g=lambda a,b:NG[a%64,b%512]
    return (g(xi,yi)*(1-fx)+g(xi+1,yi)*fx)*(1-fy)+(g(xi,yi+1)*(1-fx)+g(xi+1,yi+1)*fx)*fy
def n1d(t,k): return 2*float(n1(np.float64(t),np.float64(k*7.31+.5)))-1
def zroad(s,u): return -.018*abs(u)+.012*(float(n1(np.float64(u*.45+9),np.float64(s*.30+40)))-.5)
def kf(t,pts):                                    # smooth curve through (time, value) pairs, flat beyond the ends, no overshoot
    x=np.array([p[0] for p in pts],float); y=np.array([p[1] for p in pts],float)
    if t<=x[0]: return y[0]
    if t>=x[-1]: return y[-1]
    h=np.diff(x); d=np.diff(y)/h; m=np.zeros(len(x))
    for i in range(1,len(x)-1):
        if d[i-1]*d[i]>0: w1,w2=2*h[i]+h[i-1],h[i]+2*h[i-1]; m[i]=(w1+w2)/(w1/d[i-1]+w2/d[i])
    i=int(np.searchsorted(x,t))-1; i=min(max(i,0),len(h)-1); q=(t-x[i])/h[i]; a,b=y[i],y[i+1]; return a*(1+2*q)*(1-q)**2+m[i]*h[i]*q*(1-q)**2+b*q*q*(3-2*q)+m[i+1]*h[i]*q*q*(q-1)
def lerp(a,b,t): return a+(b-a)*t
def ss(a,b,x): x=min(max((x-a)/(b-a),0.),1.); return x*x*(3-2*x)
class Out:
    def __init__(s,idx): s.i=pickle.load(open(idx,'rb')); s.F=[]
    def frame(s,c0,c1,tan,foc,lens,time,lamps,inst,cap=260.,bent=()):
        b=np.asarray(c0,f32).tobytes()+np.asarray(c1,f32).tobytes()+np.array([tan,foc,lens,time,cap,0,0,0],f32).tobytes()+np.array([len(lamps),len(inst),len(bent),0],np.int32).tobytes()+(np.array(lamps,f32).tobytes() if len(lamps) else b''); ex=b''
        for q in inst:
            me,flags,X=q[:3]; X=np.asarray(X,f32).reshape(-1,12); b+=np.array([s.i['mid'][me] if isinstance(me,str) else me,len(X),flags,0],np.int32).tobytes()+X.tobytes()
            if flags&12: ex+=np.array([*q[3],0,0,0][:4],f32).tobytes()          # 4: glow only seen in reflections (rgb)   8: burnt (amount)
        b+=ex
        for me,D_ in bent: D_=np.asarray(D_,f32).reshape(-1,16); b+=np.array([s.i['mid'][me],len(D_),0,1],np.int32).tobytes()+D_.tobytes()
        s.F.append(b)
    def save(s,fn):
        n=len(s.F); o=np.zeros(n+1,np.int64); o[0]=8+8*(n+1); o[1:]=o[0]+np.cumsum([len(b) for b in s.F]); open(fn,'wb').write(struct.pack('ii',n,0)+o.tobytes()+b''.join(s.F))
def dent(p,d,depth,r,fold=0.,freq=6.,seed=0.): d=np.asarray(d,float); d=d/np.linalg.norm(d); return [*p,0,*d,depth,*r,fold,freq,seed,0,0]
def crush(p,d,depth,L,cx=0.,w=1.5,fold=.12,freq=3.6,seed=0.): d=np.asarray(d,float); d=d/np.linalg.norm(d); return [*p,1,*d,depth,L,cx,w,fold,freq,seed,0,0]
def lampdisc(p,d,c,r): return [*p,*d,*c,0,r,2]
def lampbeam(p,d,c,w,r=.05): return [*p,*d,*c,w,r,0]
def ball(p,c,r,seen=0): return [*p,0,0,1,*c,seen,r,1]
CARS=dict(hero=dict(body=['@hero'],wheels=['wheel_FL','wheel_FR','wheel_RL','wheel_RR'],rad=.345),rival=dict(body=['@rival','@rv_hood','@rv_doorL','@rv_doorR','@rv_glass','@rv_lamps','@rv_tail'],wheels=['rv_WheelFrontL','rv_WheelFrontR','rv_WheelRearL','rv_WheelRearR'],rad=.384))
def carinst(o,name,R0_,p0,R1_,p1,spin0,spin1,steer=0,steps=6,skip=(),flags=0,ex=()):
    C=CARS[name]; L=[(b,flags,[flat(M(R0_,p0)),flat(M(R1_,p1))],ex) for b in C['body'] if b not in skip]
    for i,w in enumerate(C['wheels']):
        if w in skip: continue
        of=np.array(o.i['groups'][w]['offset']); X=[]
        for k in range(steps): t=k/(steps-1); R=R0_*(1-t)+R1_*t; p=p0*(1-t)+p1*t; a=spin0+(spin1-spin0)*t; X.append(flat(M(R,p)@M(rz(steer if i<2 else 0)@rx(a),of)))
        L.append(('@'+w,flags,X,ex))
    return L
def carlamps(name,R,p,on=1.):
    f=lambda q:R@np.array(q)+p; d=R@np.array([0,-1,-.05]); d/=np.linalg.norm(d); fw=R@np.array([0,-1.,0]); L=[]
    if on<=0: return L
    for sx in(-1,1):
        if name=='hero': L+=[lampdisc(f([sx*.735,-2.06,.555]),fw,[520*on*x for x in(1,.95,.88)],.045),lampbeam(f([sx*.735,-2.14,.555]),d,[72*on*x for x in(1,.96,.90)],.045)]
        else: L+=[lampdisc(f([sx*.62,-2.30,.655]),fw,[190*on*x for x in(.86,.93,1)],.075),lampbeam(f([sx*.62,-2.36,.655]),d,[88*on*x for x in(.86,.93,1)],.045)]
    return L
def beams(name,R,p,pw):                           # the same lamps for the mist
    if pw<=0: return []
    d=R@np.array([0,-1,-.05]); d/=np.linalg.norm(d); x,y,z,c=(.735,-2.2,.555,(1,.93,.82)) if name=='hero' else(.62,-2.35,.66,(.84,.92,1)); return [[*(R@np.array([sx*x,y,z])+p),*d,*[pw*q for q in c],.030] for sx in(-1,1)]
