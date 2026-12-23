# how "whistly" is it? share of the energy that sits in narrow lines, and how much those lines wander, against real cars
import sys; sys.path.insert(0,'/home/claude/film/ear'); from kit import *; import glob
from scipy.ndimage import median_filter
def tone(x,lo=200,hi=3000,W=.30):
    n=int(W*SR); o=[]
    for i in range(0,len(x)-n,n//2):
        s=x[i:i+n]*np.hanning(n); P=np.abs(np.fft.rfft(s,1<<16))**2; f=np.fft.rfftfreq(1<<16,1/SR); m=(f>=lo)&(f<hi); Q=P[m]; k=int(45/(f[1]-f[0]))|1; b=median_filter(Q,k); L=np.maximum(Q-6*b,0); o.append((L.sum()/Q.sum(),np.sort(Q)[-3:].mean()/np.median(Q),np.max(np.convolve(Q,np.ones(9),'same'))/Q.sum()))
    o=np.array(o); return 'lines %.0f%% of energy, strongest line %.0f dB over the floor, strongest single line %.0f%% of energy'%(100*np.median(o[:,0]),10*np.log10(np.median(o[:,1])),100*np.median(o[:,2]))
def env(x,lo=300,hi=3000):                          # how much the loudness moves in half-second steps and in 60 ms steps
    y=bp(x.astype(f32),lo,hi,2)**2; k=int(.06*SR); e=10*np.log10(y[:len(y)//k*k].reshape(-1,k).mean(1)+1e-12); return 'level moves %.1f dB between 60 ms steps, spread %.1f dB'%(np.median(np.abs(np.diff(e))),np.std(e))
if __name__=='__main__':
    from kit import load
    lam=load('lambo.wav'); print('real lambo %.1f s'%(len(lam)/SR),tone(lam[int(3.3*SR):int(9*SR)]),env(lam[int(3.3*SR):int(9*SR)]))
    import ana
    for f in('svj_on_6000','svj_on_5000','765lt_on_5000'): x=load(ana.SRC+f+'.ogg'); x=np.tile(x,6)[:SR*2]; print('real loop',f,tone(x),env(x))
    z=np.load('stems3.npz'); e=z['eng'].mean(0); r=z['road'].mean(0) if 'road' in z else 0
    for a,b in((7.1,10.4),(10.4,12.1),(12.1,14.1),(14.2,16.2),(24.6,27.4),(27.5,29.9)): print('now %5.1f-%5.1f'%(a,b),tone(e[int(a*SR):int(b*SR)]),env(e[int(a*SR):int(b*SR)]))
    print(list(z.keys()))
