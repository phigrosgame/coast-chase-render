# all stems together: the effects lead, the music gives way to every blow
from lib import *; import sys,json
from scipy.ndimage import maximum_filter1d,uniform_filter1d,minimum_filter1d
FPS=24.; ST=[0,110,170,250,290,340,390,450,530,590,660,720,750,860,950,1050,1140,1270]; END=float(sys.argv[1]) if len(sys.argv)>1 else 1270/24+6; N=int(END*SR); G=json.loads(sys.argv[2]) if len(sys.argv)>2 else {}
S={k:np.load('st_%s.npy'%k)[:,:N] for k in('eng','road','dry','low','fire','amb','rev','mus')}
n=min(v.shape[1] for v in S.values()); S={k:np.pad(v[:,:n],((0,0),(0,max(N-n,0)))) for k,v in S.items()}
fr=np.arange(N)/SR*24
def steps(v,x=30): y=np.ones(N,f32); 
g=dict(eng=1.2,road=.72,dry=.40,low=.34,fire=1.,amb=1.25,rev=.20,mus=.25); g.update(G)
es=[1.45,1.10,1.55,.95,.82,.74,.95,1.75,.74,1.35,.90,2.9,1.5,1.3,1.2,1.7,2.0]; k=np.repeat(np.array(es,f32),[int(round(b/24*SR))-int(round(a/24*SR)) for a,b in zip(ST[:-1],ST[1:])]); k=np.pad(k[:N],(0,max(N-len(k),0)),mode='edge'); k=uniform_filter1d(k,int(.02*SR))
env=lambda x,a,r:uniform_filter1d(maximum_filter1d(np.abs(x).max(0)[::48],a),r).repeat(48)[:N] if 0 else np.interp(np.arange(N),np.arange(0,N,48),uniform_filter1d(maximum_filter1d(np.abs(x).max(0)[::48],a),r))
eng=S['eng']*k*g['eng']+S['road']*g['road']
# engines and tyres duck a little under the big blows, so that these stay clean
hits=S['dry']*g['dry']+S['low']*g['low']+S['rev']*g['rev']; h=env(hits,60,120); eng=eng*(1/(1+np.maximum(h-.15,0)*1.2))
fx=eng+hits+S['fire']*g['fire']+S['amb']*g['amb']
# the music steps back when something happens
e1=env(eng,120,300); d=1/(1+np.maximum(h-.12,0)*2.6+np.maximum(e1-.14,0)*.7); mg=np.interp(fr,[0,100,111,590,660,715,722,750,759,762,965,969.5,970,1000,1050,1100,1140,1200,1270],[1.5,1.5,1.05,1.05,1.05,1.,.80,.86,1.08,2.0,2.4,2.4,1.25,1.25,1.6,1.8,1.9,2.0,2.1]); mu=S['mus']*g['mus']*mg*np.clip(d,.28,1)
def limit(x,c):                                   # look-ahead peak limiter on four times the samples
    p=np.abs(resample_poly(x,4,1,axis=1)).max(0)[:N*4].reshape(-1,4).max(1); q=np.minimum(1,c/np.maximum(p,1e-9)); L=int(.004*SR); q=minimum_filter1d(q,2*L+1); q=uniform_filter1d(q,L); 
    r=np.empty(len(q)//16+1); v=1.; a=np.exp(-16/(SR*.09)); z=q[::16]
    for i,w in enumerate(z): v=min(w,1-(1-v)*a); r[i]=v
    s=np.interp(np.arange(len(q)),np.arange(len(z))*16,r[:len(z)]); s=np.minimum(uniform_filter1d(s,33),q); return x*s
fxb=limit(np.stack([soft(c*.80,1.)*1.0 for c in fx]).astype(f32),.90); fo=np.interp(fr,[0,8,1270,END*24-30,END*24-1],[0,1,1,.55,0])
mast=limit((fxb+mu)*fo*float(G.get('out',1.)),.885).astype(f32)
def wav(p,x): r=subprocess.Popen(['ffmpeg','-y','-v','error','-f','f32le','-ac','2','-ar',str(SR),'-i','-','-c:a','pcm_s24le',p],stdin=subprocess.PIPE); r.stdin.write(np.ascontiguousarray(x.T,f32).tobytes()); r.stdin.close(); r.wait()
wav('mix.wav',mast); wav('mix_fx.wav',(fxb*fo).astype(f32)); wav('mix_mu.wav',(mu*fo).astype(f32))
def lufs(p):
    t=subprocess.run(['ffmpeg','-hide_banner','-nostats','-i',p,'-af','ebur128=peak=true','-f','null','-'],capture_output=True,text=True).stderr; a=t[t.rindex('Summary'):]; return [re.search(k+r':\s+(-?[\d.]+|-inf)',a)[1] for k in('I','LRA','Peak')]
print('mix  LUFS, range, true peak',lufs('mix.wav'),' effects',lufs('mix_fx.wav'),' music',lufs('mix_mu.wav')); D=lambda v:round(20*np.log10(v+1e-9),1); q=lambda x,a,b:D(float(np.sqrt((x[:,int(a/24*SR):int(b/24*SR)]**2).mean())))
print('shot  eng  fx  music  mix (dB rms)'); 
for i in range(17): a,b=ST[i],ST[i+1]; print('S%02d'%(i+1),q(eng,a,b),q(fxb,a,b),q(mu,a,b),q(mast,a,b),' peak',D(float(np.abs(mast[:,int(a/24*SR):int(b/24*SR)]).max())))
