# what the two judges measured, measured again
import sys; P=sys.argv[1]; sys.path.insert(0,'/home/claude/film/ear'); from kit import *; import ear; from mixdown import lufs; from tkit import wv
x=np.frombuffer(subprocess.run(['ffmpeg','-v','error','-i',P,'-vn','-ac','2','-ar','48000','-f','f32le','-'],capture_output=True).stdout,f32).reshape(-1,2).T; m=x.mean(0)
db=lambda a,b,lo=None,hi=None:(lambda y:10*np.log10((y**2).mean()+1e-12))(bp(m.astype(f32),lo,hi,1)[int(a*SR):int(b*SR)] if lo or hi else m[int(a*SR):int(b*SR)])
def loudest(a,b,w=.1,lo=None): y=bp(m.astype(f32),lo,None,1) if lo else m; k=int(w*SR); y=y[int(a*SR):int(b*SR)]; return 10*np.log10(np.convolve(y**2,np.ones(k)/k,'valid').max()+1e-12)
print('approach  ',' '.join('%.1fs %.0f'%(t,db(t-.15,t+.15)) for t in(.5,1,1.5,2,2.5,3,3.5,4,4.2,4.35,4.5,4.8,5.5)))
print('biggest 0.1 s, all / above 250 Hz:',' | '.join('%s %.1f / %.1f'%(n,loudest(a,b),loudest(a,b,.1,250)) for n,a,b in(('ram',17.4,17.8),('door',19.9,20.3),('door2',21.1,21.6),('rail',22.3,22.6),('cones',29.6,31.35),('CRASH',31.6,32.1),('land1',36.8,37.2),('land2',37.6,38.0),('digs in',38.05,38.35),('land3',39.0,39.4),('BOOM',40.3,41.2),('boom2',41.8,43.0))))
print('after the crash',' '.join('%.1fs %.0f'%(t,db(t-.1,t+.1,250,None)) for t in np.arange(31.7,39.6,.4)))
print('fire      ',' '.join('%.1fs %.0f'%(t,db(t-.1,t+.1)) for t in np.arange(40.2,47.6,.4)))
print('end       ',' '.join('%.0fs %.0f'%(t,db(t-.25,t+.25)) for t in np.arange(46,58.9,.75)))
def side(a,b,lo,hi): q=[10*np.log10((bp(np.asarray(c,f32),lo,hi,1)[int(a*SR):int(b*SR)]**2).mean()+1e-12) for c in x]; return q[0]-q[1]
print('left minus right 1.5-4 kHz: before the rail %+.1f, on the rail %+.1f, last fire %+.1f'%(side(21.7,22.3,1500,4000),side(22.45,24.2,1500,4000),side(48,50,1000,6000)))
ST=[110,170,250,290,340,390,450,530,590,660,720,750,860,950,1050,1140,1270]; print('step at every cut, 400 Hz - 8 kHz:',' '.join('%.1f:%+.0f'%(c/24,db(c/24+.02,c/24+.10,400,8000)-db(c/24-.10,c/24-.02,400,8000)) for c in ST))
def tones(a,b):
    from scipy.ndimage import median_filter
    n=int(.3*SR); o=[]
    for i in range(int(a*SR),int(b*SR)-n,n//2): Q=np.abs(np.fft.rfft(m[i:i+n]*np.hanning(n),1<<16))**2; f=np.fft.rfftfreq(1<<16,1/SR); q=Q[(f>200)&(f<3000)]; k=int(45/(f[1]-f[0]))|1; o.append(np.maximum(q-6*median_filter(q,k),0).sum()/q.sum())
    return 100*np.median(o)
print('share of clear tones:',' '.join('%s %.0f%%'%(n,tones(a,b)) for n,a,b in(('S02',4.7,7),('S03',7.2,10.3),('S04',10.5,12),('S05',12.2,14.1),('S06',14.3,16.2),('S07',16.3,17.4),('S08',19,19.8),('S10',24.7,27.4),('S11',27.6,29.5))))
wv('/tmp/c8.wav',x/np.abs(x).max()*.9); Q=ear.tag(ear.audio('/tmp/c8.wav'),.48)
for a in np.arange(0,58.5,1.5): i=int(a/.48); print('%4.1f s '%a,ear.top(Q[i:i+3].mean(0),5))
