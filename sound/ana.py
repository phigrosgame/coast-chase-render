# measure recordings: order spectrum, how alike one engine cycle is to the next, noise share
import sys; sys.path.insert(0,'/home/claude/chase/snd/mix'); from lib import *
def order_spec(x,rpm,nmax=48):                      # level at every half order, dB re the strongest, with the floor between them
    n=len(x); w=np.hanning(n); X=np.abs(np.fft.rfft(x*w,n*4)); f=np.arange(len(X))*SR/(n*4); f1=rpm/60; o=[];fl=[]
    for k in range(1,2*nmax+1):
        c=k*.5*f1; bw=max(1.6*SR/n,.06*f1); s=(f>c-bw)&(f<c+bw); o.append(X[s].max() if s.any() else 1e-9)
        c2=(k*.5+.25)*f1; s=(f>c2-bw*.8)&(f<c2+bw*.8); fl.append(np.median(X[s]) if s.any() else 1e-9)
    o=20*np.log10(np.array(o)+1e-9); fl=20*np.log10(np.array(fl)+1e-9); return o-o.max(),fl-o.max()
def third(x):                                       # third-octave levels
    fc=1000*2.**(np.arange(-14,14)/3); X=np.abs(np.fft.rfft(x*np.hanning(len(x))))**2; f=np.arange(len(X))*SR/len(x); L=np.array([X[(f>=c/2**(1/6))&(f<c*2**(1/6))].sum()+1e-12 for c in fc]); L=10*np.log10(L/X.sum()); return fc,L
def cyc(x,rpm):                                     # correlation of one engine cycle with the next, in three bands
    P=120/rpm*SR; o=[]
    for lo,hi in((60,600),(600,2500),(2500,9000)):
        y=bp(x,lo,hi,3); y=y[int(.02*SR):]; best=0
        for d in range(int(P*.985),int(P*1.015)+1):
            if d+int(P*2)>=len(y): break
            a=y[:-d];b=y[d:]; c=float((a*b).sum()/np.sqrt((a*a).sum()*(b*b).sum()+1e-12)); best=max(best,c)
        o.append(round(best,2))
    return o
if __name__=='__main__':
    for car in('svj','765lt'):
        for ty in('on','off'):
            for f in sorted(glob.glob(SRC+car+'_%s_*.ogg'%ty),key=lambda f:int(re.search(r'_(\d+)\.ogg',f)[1])):
                rpm=int(re.search(r'_(\d+)\.ogg',f)[1]); x=load(f); x=x/np.sqrt((x**2).mean()); o,fl=order_spec(x,rpm); top=np.argsort(o)[::-1][:9]; cr=float(np.abs(x).max()); fc,L=third(x); cen=float((fc*10**(L/10)).sum()/(10**(L/10)).sum())
                print(f"{car} {ty} {rpm:5d} {len(x)/SR:.2f}s top orders",' '.join(f"{(k+1)*.5:g}:{o[k]:.0f}" for k in sorted(top)),'| floor',round(float(np.median(fl[4:40])),0),'| cycle likeness',cyc(x,rpm),'| crest',round(cr,1),'centroid',int(cen))
