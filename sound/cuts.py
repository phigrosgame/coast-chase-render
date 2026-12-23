# can the ear find the picture cuts? jump in loudness and in colour across each cut, against the same measure at 300 ordinary moments between them
import sys; from kit import *
FC=1000*2.**(np.arange(-10,12)/3)
def col(x): X=(np.abs(np.fft.rfft(x*np.hanning(x.shape[1]),axis=1))**2).sum(0); f=np.arange(len(X))*SR/x.shape[1]; return 10*np.log10(np.array([X[(f>=c/2**(1/6))&(f<c*2**(1/6))].sum() for c in FC])+1e-9)
def jump(x,t,w=.13,g=.0): a=x[:,int((t-g-w)*SR):int((t-g)*SR)]; b=x[:,int((t+g)*SR):int((t+g+w)*SR)]; A,B=col(a),col(b); lo=lambda C:10*np.log10((10**(C/10)).sum()); d=B-A; return abs(lo(B)-lo(A)),float(np.sqrt(((d-d.mean())**2).mean()))
CUT=[170,250,290,340,390,450,530,590,660,720]
def test(nm,x):
    r=np.random.default_rng(1); ref=[]
    while len(ref)<300:
        t=r.uniform(5,29.5)
        if min(abs(t-c/24) for c in CUT)>.3 and min(abs(t-q) for q in(17.5,20,21.25,22.4))>.25: ref.append(jump(x,t))
    ref=np.array(ref); c=np.array([jump(x,q/24) for q in CUT]); print('%-22s ordinary moments: loudness %.1f dB, colour %.1f dB | cuts: loudness %.1f, colour %.1f | worst cut: %.1f, %.1f'%(nm,*np.median(ref,0),*np.median(c,0),*c.max(0)))
if __name__=='__main__':
    R=lambda p:np.frombuffer(subprocess.run(['ffmpeg','-v','error','-i',p,'-ac','2','-ar','48000','-f','f32le','-'],capture_output=True).stdout,f32).reshape(-1,2).T
    for nm,p in(('first version','/home/claude/chase/snd/mix/mix_fx.wav'),('second version','mix2_fx.wav'),('third version','mix3_fx.wav'),('second with music','mix2.wav'),('third with music','mix3.wav')): test(nm,R(p))
