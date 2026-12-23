# the chosen tumble, then the blow of the exploding drums, saved for the film
from search import *
mu,k=.599,[-6.72,-1.257,6.86,.606,-4.897,-1.638]; ev,dt=4,1/1600
o=run(k,T=4.,dt=dt,ev=ev,mu=mu); t,s,u=info(o,ev,dt); j=int(np.argmax(s<=-204.6)); print('drums at %.3f s, speed %.1f, u %.2f z %.2f'%(t[j],np.linalg.norm(o[j,7:10]),u[j],o[j,2]))
best=None; r=np.random.default_rng(3)
for i in range(1500):
    q=o[j]; f2=f.at(s[j]-1,u[j])-f.at(s[j],u[j]); l2=f.at(s[j],u[j]+1)-f.at(s[j],u[j]); lat=np.dot(q[7:10],l2); fwv=np.dot(q[7:10],f2); d=-f2*fwv*r.uniform(.55,.8)+l2*(-lat+r.uniform(-.8,.8))+np.array([0,0,-q[9]+r.uniform(5.0,6.8)]); st=np.concatenate([q[:3],q[7:10],q[3:7],q[10:13]]); kk=np.array([.07,*d,*r.uniform([-3,-5,-2],[3,5,2])]); n=int(4.5/(1/800))//2+2; out=np.zeros((n,14)); m=L.sim(P(st),len(B),P(B),ct.c_double(1450.),P(I),ct.c_double(4.5),ct.c_double(1/800),2,ct.c_double(.7),ct.c_double(3.2e5),ct.c_double(.62),P(kk),P(out))
    if m<=0: continue
    e=out[m-1]; se,ue=f.su(e[0],e[1]); v=np.linalg.norm(e[7:10])+np.linalg.norm(e[10:13]); w=e[3:7]; up=1-2*(w[1]**2+w[2]**2); top=out[:m,2].max(); c=v*2+abs(ue+6.1)+abs(se+209)*.35+abs(up+1.)*1.2+abs(top-2.4)*.8+max(0,-6.9-out[:m,:2].min()*0)
    if best is None or c<best[0]: best=(c,kk,se,ue,up,top,st)
print('after the blow: rest at s %.1f u %.1f, roof up %.2f, top %.2f, cost %.2f'%(best[2],best[3],best[4],best[5],best[0]))
n=int(4.5/dt)//ev+2; out=np.zeros((n,14)); m=L.sim(P(best[6]),len(B),P(B),ct.c_double(1450.),P(I),ct.c_double(4.5),ct.c_double(dt),ev,ct.c_double(.7),ct.c_double(3.2e5),ct.c_double(.62),P(best[1]),P(out)); O=np.concatenate([o[:j],out[:m]]); np.savez_compressed('/home/claude/coast-chase-render/data/crash.npz',o=O.astype(np.float32),dt=ev*dt,boom=t[j],cg=CG,hull=H.astype(np.float32)); print(O.shape,'last',O[-1,:3].round(2),f.su(*O[-1,:2]))
N=O[:,13]; h=N>5e4; e=np.flatnonzero(np.diff(h.astype(int))==1); print('hits',[(round(x*ev*dt,2),round(float(N[x:x+40].max())/1e3)) for x in e][:24])
