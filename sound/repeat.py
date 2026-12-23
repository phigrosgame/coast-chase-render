# does anything play twice? slide every 90 ms of the film along the rest of it and look for the same waveform or the same grain of noise again
import sys; from kit import *
def rep(p,a,b,lo=2500,hi=9000):
    x=load(p,1) if isinstance(p,str) else np.atleast_2d(p).mean(0); x=bp(x[int(a*SR):int(b*SR)],lo,hi,3); y=resample_poly(x,1,2).astype(np.float64); sr=SR/2; w=int(.09*sr); n=len(y); nf=1<<int(np.ceil(np.log2(n+w))); F=np.fft.rfft(y,nf); c2=np.cumsum(np.concatenate([[0],y*y])); E=np.sqrt(np.maximum(c2[w:]-c2[:-w],1e-12)); out=[]
    for s in range(0,n-w,int(.045*sr)):
        q=y[s:s+w]; r=np.fft.irfft(F*np.conj(np.fft.rfft(q,nf)),nf)[:n-w+1]/(E*np.sqrt((q*q).sum()+1e-12)); g=int(.03*sr); r[max(0,s-g):s+g]=0; k=int(np.argmax(np.abs(r))); out.append((abs(r[k]),s/sr+a,k/sr+a))
    v=np.array([o[0] for o in out]); return v,out
if __name__=='__main__':
    for nm,p in(('old effects','/home/claude/chase/snd/mix/mix_fx.wav'),('new effects','/tmp/look.wav')):
        for t0,t1,tag in((4.6,17.2,'engines before the ram'),(22.4,31.2,'rail to brakes'),(31.6,53,'crash to end')):
            v,o=rep(p,t0,t1); print('%-12s %-24s same grain again: median %.2f, worst tenth %.2f, share above .5: %.0f%%'%(nm,tag,np.median(v),np.quantile(v,.9),100*(v>.5).mean()),[(round(a,2),round(b,2),round(c,2)) for a,b,c in sorted(o,reverse=True)[:2]])
