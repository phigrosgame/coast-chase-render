import sys,numpy as np,ctypes as ct,math; sys.path.insert(0,'/home/claude/coast-chase-render/src')
import film as f
L=ct.CDLL('./crash.so'); H=np.load('hull.npy'); CG=np.array([0,-.05,.44]); B=np.ascontiguousarray(H-CG,np.float64); I=np.array([2160.,660.,2500.]); P=lambda a:a.ctypes.data_as(ct.c_void_p)
def quat(R): 
    w=math.sqrt(max(1+R[0,0]+R[1,1]+R[2,2],1e-9))/2; return np.array([w,(R[2,1]-R[1,2])/4/w,(R[0,2]-R[2,0])/4/w,(R[1,0]-R[0,1])/4/w])
s0,u0=-126.45,1.62; a=f.center(s0)[2]; R=f.rz(-a+.0); fw=(f.at(s0-1,u0)-f.at(s0,u0)); fw/=np.linalg.norm(fw); lf=(f.at(s0,u0+1)-f.at(s0,u0)); V0=41.; p0=f.at(s0,u0,f.zroad(s0,u0)+.035)+R@CG
def run(k,T=5.,dt=1/1600,ev=4,mu=.50,ks=3.2e5,e=.62):
    st=np.concatenate([p0,fw*V0,quat(R),[0,0,0]]); d=fw*k[0]+lf*k[1]+np.array([0,0,k[2]]); kk=np.array([.075,*d,k[3],k[4],k[5]]); n=int(T/dt)//ev+2; out=np.zeros((n,14)); m=L.sim(P(st),len(B),P(B),ct.c_double(1450.),P(I),ct.c_double(T),ct.c_double(dt),ev,ct.c_double(mu),ct.c_double(ks),ct.c_double(e),P(kk),P(out)); return out[:m] if m>0 else None
def info(o,ev=4,dt=1/1600):
    t=np.arange(len(o))*ev*dt; su=np.array([f.su(x,y) for x,y in o[::8,:2]]); s=np.interp(np.arange(len(o)),np.arange(len(o))[::8],su[:,0]); u=np.interp(np.arange(len(o)),np.arange(len(o))[::8],su[:,1]); return t,s,u
if __name__=='__main__':
    seed=int(sys.argv[1]); N=int(sys.argv[2]); r=np.random.default_rng(seed); G=[]
    for i in range(N):
        k=[-r.uniform(4,13),-r.uniform(.5,6.5),r.uniform(4.2,8.2),r.uniform(-3.5,3.5),-r.uniform(3.5,9.5),r.uniform(-4.5,2.5)]; mu=r.uniform(.40,.62); o=run(k,T=4.2,dt=1/800,ev=4,mu=mu)
        if o is None: continue
        t,s,u=info(o,4,1/800); j=np.argmax(s<=-205.3)
        if j==0: continue
        w=o[:,10:13]; v=np.linalg.norm(o[j,7:10]); air=o[:,13]<1; c=0
        c+=abs(u[j]+6.1)*1.4+max(0,o[j,2]-1.1)*2.5; c+=max(0,13-v)*.35+max(0,v-24)*.3; c+=max(0,np.abs(u[:j]).max()-6.9)*2.; tau=t[j]; c+=abs(tau-2.95)*1.4
        q=o[:j,3:7]; zz=1-2*(q[:,1]**2+q[:,2]**2)                                     # which way the roof points
        fl=np.sum(np.abs(np.diff((zz>0).astype(int)))); c+=abs(fl-7)*.55; hm=o[:j,2].max(); c+=max(0,1.9-hm)*2+max(0,hm-3.3)*1.6
        k1=np.argmax(t>.55); c+=max(0,.9-o[k1,2])*2; td=np.argmax((t>.3)&(o[:,13]>4e4)); c+=max(0,o[td:j,2].max()-1.75)*3 if td<j else 2; c+=max(0,.75-t[td])*3                                     # still in the air for the slow-motion part
        # clear of the barrier row until it ends, or above it
        m=(s[:j]>-152)&(s[:j]<-137.5); c+=np.sum((o[:j,2][m]<1.75)&(np.abs(u[:j][m]-1.15)<1.3))*.02
        G.append((c,mu,k,tau,v,u[j],o[j,2],fl,hm))
    G.sort(key=lambda g:g[0])
    for g in G[:6]: print('%.2f mu %.3f k %s tau %.2f v %.1f u %.1f z %.2f flips %d top %.2f'%(g[0],g[1],np.round(g[2],3).tolist(),*g[3:]))
