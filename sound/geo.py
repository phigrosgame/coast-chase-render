# where camera and cars are at every moment of the film, for the sound
import sys,numpy as np; sys.path.insert(0,'/home/claude/coast-chase-render/src'); import os; os.environ['FIREQ']='1'
import chase as c, film as f
class FakeCloud:
    def __init__(s,*a): s.lamps=[[[],[]]]*400
import types; fk=types.ModuleType('fire'); fk.Cloud=FakeCloud; sys.modules['fire']=fk
N=[getattr(c,'S%02d'%i)() for i in range(1,18)]; O={}; F0=np.cumsum([0]+[s.n for s in N]); K=4
for i,s in enumerate(N):
    x=np.arange(0,s.n*K+1)/K; T=np.array([s.T(q) for q in x]); C=[];H=[];R=[];Y=[]
    for t in T:
        v=s.view(t)[0]; C.append(v); H.append(s.hero.pose(t)[1] if s.hero else [np.nan]*3); r=s.W.pose(t)[1] if hasattr(s,'W') else (s.rival.pose(t)[1] if s.rival else [np.nan]*3); R.append(r)
    O['T%d'%i]=T; O['C%d'%i]=np.array(C); O['H%d'%i]=np.array(H); O['R%d'%i]=np.array(R)
W=c.Wreck(); o=f.Out(c.RT+'/data/scene.idx'); ev={}
s=N[10]; s.o=o; H=c.cones(o,s.rival,0,2.8,seed=4,up=(4.5,9.0)); ev['cones11']=[b.t0*24 for b in H.values()]; s=N[11]; H=c.cones(o,s.rival,-.8,1.3,seed=7,up=(1.5,4.5)); ev['cones12']=[b.t0*24 for b in H.values()]
inv=lambda s,t:float(np.interp(t,[s.T(q) for q in range(s.n+1)],np.arange(s.n+1)))
s=N[12]; s.make(); ev['impact']=inv(s,0); ev['marks13']=[inv(s,t) for t in(.03,.055,.075,.2,.4)]; bodies={**s.C['B'],**s.C['H'],**s.C['G']}
def bounces(b): z=b.P[:,2]; v=np.diff(z)/b.dt; k=np.flatnonzero((v[:-1]<-.8)&(v[1:]>v[:-1]+.8)); return [(b.t0+(j+1)*b.dt,float(-v[j])) for j in k]
ev['bounce']={n:bounces(b) for n,b in bodies.items()}; ev['hits']=[(d[0],float(W.o[int(d[0]/W.dt):int(d[0]/W.dt)+60,13].max())) for d in W.D]; ev['boom']=W.boom; ev['wreck']=W.o[:,[0,1,2,7,8,9,13]]; ev['dt']=W.dt
K_=c.S15.drums(N[14]); ev['drums']={n:bounces(b) for n,b in K_.items()}; np.savez('geo.npz',F0=F0,K=K,**O); import pickle; pickle.dump(ev,open('ev.pkl','wb')); print(F0.tolist()); print({k:(np.round(v,1).tolist() if isinstance(v,list) and v and not isinstance(v[0],tuple) else '') for k,v in ev.items() if k.startswith(('con','imp','mar'))}); print({k:[(round(a,2),round(b,1)) for a,b in v][:5] for k,v in ev['bounce'].items()}); print('drums',{k:[(round(a,2),round(b,1)) for a,b in v][:3] for k,v in ev['drums'].items()})
