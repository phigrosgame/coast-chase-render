from kit import *
def flat(x,lo,hi,w=4096,h=1024):                    # how noise-like a band is, per 85 ms: 1 noise, 0 pure tones
    x=np.atleast_2d(x).mean(0); f=np.fft.rfftfreq(w,1/SR); s=(f>=lo)&(f<hi); o=[];e=[]
    for i in range(0,len(x)-w,h): X=np.abs(np.fft.rfft(x[i:i+w]*np.hanning(w)))[s]**2+1e-14; o.append(np.exp(np.log(X).mean())/X.mean()); e.append(X.sum())
    o=np.array(o); e=np.array(e); return float(np.median(o[e>np.median(e)*.3]))
B_=((150,600),(600,1500),(1500,3500),(3500,8000))
def row(nm,x): print('%-26s'%nm,' '.join('%.2f'%flat(x,a,b) for a,b in B_))
if __name__=='__main__':
    R=lambda p:np.frombuffer(subprocess.run(['ffmpeg','-v','error','-i',p,'-ac','1','-ar','48000','-f','f32le','-'],capture_output=True).stdout,f32)
    print('band Hz                    ',B_); l=R('/home/claude/chase/snd/git2/deisling22_soundcombo/public/sounds/lambo.wav'); row('real Aventador, revving',l[int(3.3*SR):int(9*SR)])
    for r in(4000,5000,6000,7000): row('real SVJ %d'%r,load(SRC+'svj_on_%d.ogg'%r))
    for r in(3000,5000,7000): row('real 765LT %d'%r,load(SRC+'765lt_on_%d.ogg'%r))
    o=R('/home/claude/chase/snd/mix/mix_fx.wav'); n=R('mix2_fx.wav')
    for nm,a,b in(('S02-S04',4.6,12),('S05',12.1,14.1),('S06',14.2,16.2),('S10-11',24.6,29.4)): row('old '+nm,o[int(a*SR):int(b*SR)]); row('new '+nm,n[int(a*SR):int(b*SR)])
    for k in('red','black'): z=np.load('eng_%s.npz'%k); row('raw sim '+k,z['ex0_p'][int(2.6*SR):int(12*SR)])
