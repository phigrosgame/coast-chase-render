# the whole chase as two drivers live it. One unbroken line for each car; every shot hears something else.
# (second, revs, what happens from here on): P full throttle, U change up, L off the throttle, D change down with a blip, C half throttle, T wheels spinning on the wet road, X on the limiter, S stalled
from eng import *; import sys
f32=np.float32
# the revs run on through every cut: each change of picture falls into the middle of a climb
RED=[(0,5300,'P'),(3.25,7650,'U'),(3.31,5850,'P'),(6.20,7600,'U'),(6.26,5800,'P'),(9.05,7450,'L'),(9.42,6500,'D'),(9.53,7300,'L'),(9.75,6500,'P'),(12.75,7700,'U'),(12.81,5850,'P'),(15.45,7500,'U'),(15.51,5750,'P'),(17.50,6900,'X'),(17.62,7600,'L'),(17.90,6100,'P'),
     (20.00,7150,'C'),(20.10,6900,'P'),(20.75,7500,'U'),(20.81,5750,'P'),(21.25,6000,'C'),(21.40,5800,'P'),(23.70,7400,'U'),(23.76,5700,'P'),(26.20,7350,'U'),(26.26,5700,'P'),(28.95,7300,'L'),(29.30,6300,'D'),(29.42,7300,'L'),(29.62,6500,'P'),(31.9,7600,'P')]
BLK=[(0,3500,'P'),(2.40,5300,'U'),(2.47,4000,'P'),(5.30,5500,'U'),(5.37,4150,'P'),(8.60,5500,'L'),(9.15,4600,'P'),(11.20,5500,'U'),(11.27,4150,'P'),(14.85,5600,'U'),(14.92,4250,'P'),(17.50,5500,'L'),(17.95,4100,'P'),(20.00,5000,'C'),(20.20,4700,'P'),(21.25,5200,'C'),(21.50,4700,'P'),(22.40,5050,'C'),(23.30,4650,'P'),
     (25.55,5600,'U'),(25.62,4200,'P'),(28.40,5450,'U'),(28.47,4150,'P'),(29.95,4800,'L'),(30.35,2000,'S'),(31.0,900,'S'),(31.9,800,'S')]
# the slide: off the throttle, the engine falls to idle; then away gently in second gear, 30 to 55 km/h, a fifth of the throttle
RED2=[(43.4,4500,'L'),(45.0,1650,'I'),(45.9,1120,'I'),(47.45,1060,'G'),(48.0,1800,'G'),(52.7,3150,'u'),(53.05,2250,'G'),(57.3,2850,'G')]
BLK2=[(35.7,4200,'P'),(36.25,7000,'X'),(36.62,6950,'L'),(36.93,4300,'C'),(37.12,5600,'L'),(37.75,1700,'S'),(38.4,600,'S')]
def track(pts,seed):
    r=np.random.default_rng(seed); t0=pts[0][0]; n=int((pts[-1][0]-t0)*1000)+3; w=np.zeros(n);th=np.zeros(n);fu=np.ones(n);po=np.zeros(n); os_=np.zeros(n)
    for (a,ra,m),(b,rb,_) in zip(pts[:-1],pts[1:]):
        i,j=int(round((a-t0)*1000)),int(round((b-t0)*1000)); k=np.arange(j-i); u=k/max(j-i,1); g=len(k)
        sh={'P':lambda u:(1-(1-u)**1.35),'T':lambda u:u,'L':lambda u:1-(1-u)**1.6,'D':lambda u:np.sin(u*np.pi/2)**1.2,'U':lambda u:np.sin(u*np.pi/2)**1.5}.get(m,lambda u:u*u*(3-2*u))
        w[i:j]=ra+(rb-ra)*sh(u); th[i:j]=dict(P=1.,T=.85,L=.075,D=.75,U=.6,C=.42,X=1.,S=.0,I=.045,G=.17,u=.08)[m]
        if m=='U': fu[i:i+38]=0; po[i:i+38]=22
        if m=='L': fu[i:j]=.50*np.exp(-k/900.)+.12; fu[i:i+60]=0; po[i:j]=np.maximum(20*np.exp(-k/420.)*(ra/7000)**2,.5) if ra>5000 else 1.2*np.exp(-k/700.)
        if m=='S': fu[i:j]=.10
        if m in'IG': fu[i:j]=1
        if m=='u': fu[i:j]=.35
        if m=='D': fu[i:j]=1
        if m=='T':                                   # the wheels let go and grip again, the ignition stutters to catch them
            sl=np.interp(k,np.arange(0,g+60,60),np.abs(r.normal(0,1,len(np.arange(0,g+60,60))))); w[i:j]*=1+.034*sl; q=0
            while q<g: on=int(r.uniform(22,70)); of=int(r.uniform(16,40)); fu[i+q+on:min(i+q+on+of,j)]=0; q+=on+of
            po[i:j]=5
        if m=='X':
            q=0
            while q<g: on=int(r.uniform(24,34)); of=int(r.uniform(26,38)); fu[i+q+on:min(i+q+on+of,j)]=0; q+=on+of
            po[i:j]=7
        if m in'PDT' and i>0: q=np.arange(min(700,n-i)); os_[i:i+len(q)]+=.017*r.uniform(.7,1.3)*np.exp(-q/170.)*np.sin(2*np.pi*r.uniform(8.5,12.)*q/1000)                    # the driveline winds up and swings back
    w[int(round((pts[-1][0]-t0)*1000)):]=pts[-1][1]; th[-3:]=th[-4]
    c=lambda ms:np.interp(np.arange(n),np.arange(0,n+2*ms,ms),r.normal(0,1,len(np.arange(0,n+2*ms,ms)))); k=np.hanning(9); k/=k.sum(); w=np.convolve(np.pad(w,4,'edge'),k,'valid')*(1+os_+.0050*c(160)+.0034*c(47)+.0020*c(14))
    g_=np.isin(np.round(th,3),[.17]); th=th*np.where(g_,1+.12*c(400),1.); y=np.empty(n); v=th[0]; 
    for i in range(n): v+=(th[i]-v)*(1-np.exp(-1/ (12. if th[i]<v else 24.))); y[i]=v
    return dict(rpm=w.astype(f32),thr=y.astype(f32),fuel=fu.astype(f32),pop=po.astype(f32),gear=np.cumsum([0]+[0]*(n-1))+3)
JOB_=lambda:dict(red=(RED,lambda:v12(muf=.0009,asym=2.6),dict(cov=.16,covph=6.5,turb=.8),11),black=(BLK,lambda:v8(muf=.0045,main=1.25,tail=.8),dict(cov=.13,covph=6.,turb=.65),12),red2=(RED2,lambda:v12(muf=.0009,asym=4.),dict(cov=.30,covph=11.,turb=.8),13),black2=(BLK2,lambda:v8(muf=.0045,main=1.25,tail=.8),dict(cov=.16,covph=7.,turb=.65),14))
def wide(p,k,q):                                      # wider steps between the gears: the revs fall further at every change up
    o=[]
    for i,(a,b,c) in enumerate(p): o.append((a,b*q*(k if i and p[i-1][2]=='U' else 1.),c))
    return o
def gears(pts,n,g0=3):                               # which gear is in, for the whine of the gear train
    g=np.full(n,g0); 
    for t,_,m in pts: 
        i=int((t-pts[0][0])*1000)
        if m=='U': g[i:]+=1
        if m=='D': g[i:]-=1
    return np.clip(g,1,6)
if __name__=='__main__':
    JOB=JOB_()
    for k in sys.argv[1:]:
        pts,mk,cy,sd=JOB[k]; d=track(pts,sd); d['gear']=gears(pts,len(d['rpm']),3 if k in('red','black') else 4); net=mk(); net.cy.update(cy); t=time.time(); o,st,N=run(net,d['rpm'],d['thr'],d['fuel'],d['pop'],seed=sd); np.savez('/tmp/eng_%s.npz'%k,t0=pts[0][0],**{a:dn(b) for a,b in o.items()},**d); os.replace('/tmp/eng_%s.npz'%k,'eng_%s.npz'%k); print(k,'%.0f s'%(time.time()-t),'pops',st[2],{a:round(float(np.abs(b).max())) for a,b in o.items() if a.endswith('_p')},flush=True)
