# the whole chase as two drivers live it. One unbroken line for each car; every shot hears something else.
# (second, revs, what happens from here on): P full throttle, U change up, L off the throttle, D change down with a blip, C half throttle, T wheels spinning on the wet road, X on the limiter, S stalled
from eng import *; import sys
f32=np.float32
# Both cars do about 187 km/h all the way, so the revs are tied to the road: they stay where the gear puts them. What changes is the driver's foot,
# Second 16: the black car is a hand's breadth from the red one; its driver lifts, the red car drops a gear and pulls clear; then the black one goes down a gear too and hits at 17.5.
# a gear down to attack (the note jumps up), a gear up again seconds later, a wheel that slips. Three changes up in half a minute, none like the other.
RED=[(0,6150,'P'),(3.05,7780,'U'),(3.12,6280,'P'),(5.40,6520,'H'),(6.45,6560,'l'),(6.62,6480,'H'),(8.20,6640,'L'),(8.66,6120,'D'),(8.80,7480,'P'),(9.90,7700,'H'),(11.38,7760,'U'),(11.46,6380,'H'),(13.30,6600,'H'),(14.86,6680,'L'),(15.32,6180,'P'),(15.90,6340,'D'),(16.03,7440,'P'),(16.95,7700,'H'),
     (17.50,7680,'X'),(17.64,8350,'L'),(17.95,6220,'P'),(18.30,6340,'H'),(18.98,6400,'D'),(19.12,7520,'P'),(20.00,7720,'l'),(20.16,7560,'H'),(20.80,7700,'U'),(20.88,6340,'H'),(21.25,6400,'l'),(21.48,6200,'P'),(22.60,6480,'H'),(25.55,6640,'L'),(25.98,6200,'P'),(26.90,6480,'H'),
     (28.62,6620,'L'),(29.02,6060,'D'),(29.16,7360,'L'),(29.50,6860,'P'),(30.60,7520,'H'),(31.9,7700,'H')]
BLK=[(0,4300,'P'),(2.35,5620,'U'),(2.43,4520,'P'),(4.60,4760,'H'),(7.60,4840,'L'),(8.15,4420,'P'),(9.30,4700,'H'),(12.30,4760,'D'),(12.45,5560,'P'),(13.40,5700,'H'),(15.05,5740,'U'),(15.14,4660,'P'),(15.93,5030,'L'),(16.46,4340,'D'),(16.60,5380,'P'),(17.50,5780,'L'),(18.02,4240,'P'),(19.20,4680,'H'),(20.00,4720,'l'),(20.20,4560,'H'),(21.25,4720,'l'),(21.55,4460,'P'),
     (22.40,4700,'C'),(22.95,4420,'C'),(23.55,4640,'C'),(24.30,4460,'P'),(24.95,4640,'D'),(25.10,5480,'P'),(26.20,5660,'H'),(27.30,5700,'U'),(27.39,4640,'H'),(29.95,4860,'L'),(30.35,2000,'S'),(31.0,900,'S'),(31.9,800,'S')]
# the slide: off the throttle, the engine falls to idle; then away gently in second gear, 30 to 55 km/h, a fifth of the throttle
RED2=[(43.4,4500,'L'),(45.0,1650,'I'),(45.9,1120,'I'),(47.45,1060,'G'),(48.0,1800,'G'),(52.7,3150,'u'),(53.05,2250,'G'),(57.3,2850,'G')]
BLK2=[(35.7,4200,'P'),(36.25,7000,'X'),(36.62,6950,'L'),(36.93,4300,'C'),(37.12,5600,'L'),(37.75,1700,'S'),(38.4,600,'S')]
def track(pts,seed):
    r=np.random.default_rng(seed); t0=pts[0][0]; n=int((pts[-1][0]-t0)*1000)+3; w=np.zeros(n);th=np.zeros(n);fu=np.ones(n);po=np.zeros(n); os_=np.zeros(n); feather=np.zeros(n)
    for (a,ra,m),(b,rb,_) in zip(pts[:-1],pts[1:]):
        i,j=int(round((a-t0)*1000)),int(round((b-t0)*1000)); k=np.arange(j-i); u=k/max(j-i,1); g=len(k)
        sh={'P':lambda u:(1-(1-u)**1.35),'T':lambda u:u,'L':lambda u:1-(1-u)**1.6,'D':lambda u:np.sin(u*np.pi/2)**1.2,'U':lambda u:np.sin(u*np.pi/2)**1.5}.get(m,lambda u:u*u*(3-2*u))
        w[i:j]=ra+(rb-ra)*sh(u); th[i:j]=dict(P=1.,T=.85,L=.075,D=.75,U=.6,C=.42,X=1.,S=.0,I=.045,G=.17,u=.08,H=.80,l=.30)[m]
        if m=='U': fu[i:i+38]=0; po[i:i+38]=22
        if m=='L': fu[i:j]=.50*np.exp(-k/900.)+.12; fu[i:i+60]=0; po[i:j]=np.maximum(20*np.exp(-k/420.)*(ra/7000)**2,.5) if ra>5000 else 1.2*np.exp(-k/700.)
        if m=='S': fu[i:j]=.10
        if m in'IGH': fu[i:j]=1
        if m=='l': fu[i:j]=.8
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
        if m=='H':                                   # nobody holds a pedal still at this speed: short breaths off and on, never in step, and the car answers
            q=int(r.uniform(180,620)); fe=np.zeros(g)
            while q<g-120:
                ln=int(r.uniform(80,260)); de=r.uniform(.25,.75); e=min(q+ln,g); fe[q:e]=np.maximum(fe[q:e],de*np.sin(np.linspace(0,np.pi,ln))[:e-q]**.6); q+=ln+int(r.uniform(260,1150))
            th[i:j]=.86*(1-fe); lag=np.convolve(np.pad(fe,(130,0)),np.hanning(130)/np.hanning(130).sum(),'full')[130:130+g]; w[i:j]*=1-.022*lag; feather[i:j]=1
        if m in'PDT' and i>0: q=np.arange(min(700,n-i)); os_[i:i+len(q)]+=.017*r.uniform(.7,1.3)*np.exp(-q/170.)*np.sin(2*np.pi*r.uniform(8.5,12.)*q/1000)                    # the driveline winds up and swings back
    w[int(round((pts[-1][0]-t0)*1000)):]=pts[-1][1]; th[-3:]=th[-4]
    c=lambda ms:np.interp(np.arange(n),np.arange(0,n+2*ms,ms),r.normal(0,1,len(np.arange(0,n+2*ms,ms)))); k=np.hanning(9); k/=k.sum(); w=np.convolve(np.pad(w,4,'edge'),k,'valid')*(1+os_+.0050*c(160)+.0034*c(47)+.0020*c(14))
    g_=np.isin(np.round(th,3),[.17]); h_=feather>0; th=th*np.where(g_,1+.12*c(400),1.); th=np.where(h_,np.clip(th*(1+.10*c(330)+.05*c(120)),.12,1.),th); k_=np.hanning(301); k_/=k_.sum(); hs=np.convolve(h_.astype(float),k_,'same'); w=w*(1+hs*(.0125*c(760)+.0095*c(380)+.0045*c(190))); y=np.empty(n); v=th[0]; 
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
