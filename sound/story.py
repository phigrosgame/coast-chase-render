# the whole chase as two drivers live it. One unbroken line for each car; every shot hears something else.
# (second, revs, what happens from here on): P full throttle, U change up, L off the throttle, D change down with a blip, C half throttle, T wheels spinning on the wet road, X on the limiter, S stalled
from eng import *; import sys
f32=np.float32
RED=[(0,5700,'P'),(2.30,8420,'U'),(2.37,6150,'P'),(5.15,8480,'U'),(5.22,6330,'P'),(7.86,8050,'L'),(8.22,7000,'D'),(8.33,8250,'L'),(8.74,6300,'D'),(8.86,7600,'L'),(9.22,6100,'T'),(9.80,6900,'P'),(11.05,8500,'U'),(11.12,6250,'P'),(12.62,7700,'L'),(12.80,7350,'P'),
     (14.62,8520,'U'),(14.69,6200,'P'),(15.36,6900,'L'),(15.66,5900,'D'),(15.77,7600,'L'),(15.97,6900,'P'),(17.48,8260,'X'),(17.76,8600,'L'),(17.95,6300,'P'),(20.00,8080,'C'),(20.12,7500,'P'),(20.78,8450,'U'),(20.85,6200,'P'),(21.25,6700,'L'),(21.42,5900,'P'),(23.02,7900,'L'),(23.36,6700,'D'),(23.47,8100,'L'),(23.90,6000,'T'),(24.42,6700,'P'),
     (26.05,8480,'U'),(26.12,6300,'P'),(28.36,8300,'L'),(28.70,7000,'D'),(28.80,8350,'L'),(29.08,6900,'D'),(29.18,8200,'L'),(29.44,6600,'D'),(29.55,7900,'L'),(29.78,6500,'T'),(30.15,7300,'P'),(30.95,8500,'U'),(31.02,6300,'P'),(31.9,7100,'P')]
BLK=[(0,3900,'P'),(1.55,6300,'U'),(1.64,4500,'P'),(4.30,6750,'U'),(4.40,4850,'P'),(6.62,6500,'L'),(7.02,5600,'P'),(8.30,6400,'L'),(8.72,5000,'D'),(8.86,6100,'L'),(9.45,4300,'T'),(10.1,4900,'P'),(11.62,6300,'L'),(11.95,5100,'P'),(13.72,6820,'U'),(13.82,4700,'P'),(15.52,6100,'L'),(15.80,4700,'D'),(15.93,5500,'P'),(16.72,6900,'U'),(16.82,4600,'P'),
     (17.50,6750,'L'),(17.92,3900,'T'),(18.45,4500,'P'),(20.00,5700,'L'),(20.20,4700,'P'),(21.25,5600,'L'),(21.55,4300,'P'),(22.40,5000,'C'),(22.95,4300,'T'),(23.60,5200,'C'),(24.05,4500,'P'),(25.10,5500,'L'),(25.42,4600,'D'),(25.55,5700,'P'),(27.05,6780,'U'),(27.14,4750,'P'),(29.20,6800,'U'),(29.29,4900,'P'),(29.94,5500,'L'),(30.35,2100,'S'),(31.0,900,'S'),(31.9,800,'S')]
RED2=[(43.6,6900,'L'),(44.10,4900,'D'),(44.24,7000,'L'),(44.82,4300,'D'),(44.97,6500,'L'),(45.62,3300,'D'),(45.74,4700,'L'),(46.45,1500,'I'),(46.9,1180,'I'),(48.02,1100,'C'),(48.30,3600,'T'),(48.95,4300,'P'),(50.45,8100,'U'),(50.53,5400,'P'),(52.75,8300,'U'),(52.82,5900,'P'),(55.4,8350,'U'),(55.47,6250,'P'),(57.2,7600,'P')]
BLK2=[(35.7,4200,'P'),(36.25,7000,'X'),(36.62,6950,'L'),(36.93,4300,'C'),(37.12,5600,'L'),(37.75,1700,'S'),(38.4,600,'S')]
def track(pts,seed):
    r=np.random.default_rng(seed); t0=pts[0][0]; n=int((pts[-1][0]-t0)*1000)+3; w=np.zeros(n);th=np.zeros(n);fu=np.ones(n);po=np.zeros(n); os_=np.zeros(n)
    for (a,ra,m),(b,rb,_) in zip(pts[:-1],pts[1:]):
        i,j=int(round((a-t0)*1000)),int(round((b-t0)*1000)); k=np.arange(j-i); u=k/max(j-i,1); g=len(k)
        sh={'P':lambda u:(1-(1-u)**1.35),'T':lambda u:u,'L':lambda u:1-(1-u)**1.6,'D':lambda u:np.sin(u*np.pi/2)**1.2,'U':lambda u:np.sin(u*np.pi/2)**1.5}.get(m,lambda u:u*u*(3-2*u))
        w[i:j]=ra+(rb-ra)*sh(u); th[i:j]=dict(P=1.,T=.85,L=.075,D=.75,U=.6,C=.42,X=1.,S=.0,I=.05)[m]
        if m=='U': fu[i:j]=0; po[i:j]=26
        if m=='L': fu[i:j]=.50*np.exp(-k/900.)+.12; fu[i:i+60]=0; po[i:j]=np.maximum(20*np.exp(-k/420.)*(ra/7000)**2,.5)
        if m=='S': fu[i:j]=.10
        if m=='I': fu[i:j]=1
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
    y=np.empty(n); v=th[0]; 
    for i in range(n): v+=(th[i]-v)*(1-np.exp(-1/ (12. if th[i]<v else 24.))); y[i]=v
    return dict(rpm=w.astype(f32),thr=y.astype(f32),fuel=fu.astype(f32),pop=po.astype(f32),gear=np.cumsum([0]+[0]*(n-1))+3)
JOB_=lambda:dict(red=(RED,lambda:v12(muf=.0009),dict(cov=.12,covph=5.5,turb=.7),11),black=(BLK,lambda:v8(muf=.0045,main=1.25,tail=.8),dict(cov=.13,covph=6.,turb=.65),12),red2=(RED2,lambda:v12(muf=.0009),dict(cov=.12,covph=6.,turb=.7),13),black2=(BLK2,lambda:v8(muf=.0045,main=1.25,tail=.8),dict(cov=.16,covph=7.,turb=.65),14))
def wide(p,k,q):                                      # wider steps between the gears: the revs fall further at every change up
    o=[]
    for i,(a,b,c) in enumerate(p): o.append((a,b*q*(k if i and p[i-1][2]=='U' else 1.),c))
    return o
RED=wide(RED,.865,.90); BLK=wide(BLK,.90,.83); RED2=[(a,b*.92 if b>2000 else b,c) for a,b,c in RED2]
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
