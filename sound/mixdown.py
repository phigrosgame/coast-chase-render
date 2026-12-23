# every sound at the size it should have: by distance and by force, with room between quiet and loud
from kit import *; from scene import F0,FPS,LEN,N,put,rms,db; import pickle,sys,json
from scipy.signal import lfilter; from scipy.ndimage import maximum_filter1d,minimum_filter1d,uniform_filter1d
ST=[int(v) for v in F0]; END=1270/24+6; M=int(END*SR); fr=np.arange(N)/SR*24
def kw(x):                                          # the ear's weighting (ITU-R BS.1770)
    y=lfilter([1.53512485958697,-2.69169618940638,1.19839281085285],[1,-1.69065929318241,.73248077421585],np.asarray(x,np.float64),axis=-1); return lfilter([1,-2,1],[1,-1.99004745483398,.99007225036621],y,axis=-1)
def lufs(x): return -.691+10*np.log10((kw(x)**2).mean(-1).sum()+1e-12)
def moment(x,w=.4,h=.05):                           # loudness of the moment
    y=(kw(x)**2).sum(0); k=int(w*SR); c=np.cumsum(np.pad(y,(k//2,k-k//2))); c=(c[k:]-c[:-k])/k; return -.691+10*np.log10(c[::int(h*SR)]+1e-9)
def follow(x,a,r):                                  # level of x over time (seconds up, seconds down), at audio rate
    e=maximum_filter1d(np.abs(x).max(0)[::48],3); o=np.empty(len(e)); v=0.; ca,cr=1-np.exp(-.001/a),1-np.exp(-.001/r)
    for i,q in enumerate(e): v+=(q-v)*(ca if q>v else cr); o[i]=v
    return np.interp(np.arange(x.shape[1]),np.arange(len(e))*48,o).astype(f32)
def ride(x,ratio,w=.35):                            # a hand on the fader: long swings are halved, short ones left alone
    p=uniform_filter1d((kw(x)**2).sum(0),int(w*SR)); g=(p/(np.median(p)+1e-12)+1e-4)**(-.5*(1-1/ratio)); return x*np.clip(g,.12,8.).astype(f32)
def limit(x,c,rel=.09):
    n=x.shape[1]; p=np.abs(resample_poly(x,4,1,axis=1)).max(0)[:n*4].reshape(-1,4).max(1); q=np.minimum(1,c/np.maximum(p,1e-9)); L=int(.004*SR); q=minimum_filter1d(q,2*L+1); q=uniform_filter1d(q,L); r=np.empty(len(q)//16+1); v=1.; a=np.exp(-16/(SR*rel)); z=q[::16]
    for i,w in enumerate(z): v=min(w,1-(1-v)*a); r[i]=v
    s=np.interp(np.arange(len(q)),np.arange(len(z))*16,r[:len(z)]); s=np.minimum(uniform_filter1d(s,33),q); return (x*s).astype(f32)
#        shot: red, black, road   (loudness over the shot, LUFS)
LV={1:(-19.5,-23,-33),2:(-16.,-25,-31),3:(-15.3,-25.5,-31),4:(-15.5,-28,-27),5:(-25.,-15.5,-30),6:(-15.,-23.5,-30),7:(-22.,-15.8,-31),8:(-15.8,-24,-31),9:(-24.5,-17.,-32),10:(-20.5,-28,-32),11:(-24.,-15.8,-31),12:(-15.5,-26,-30),14:(None,-26,None),16:(-19.5,None,-36),17:(-22.5,None,-38)}
def engines(R,B):
    e=np.zeros((2,N),f32); ro=np.zeros((2,N),f32)
    for i,(a,n,o) in R.items():
        y=0
        for w,k in(('H',0),('R',1)):
            if w not in o or LV[i][k] is None: continue
            x=np.stack([bp(c,52,None) for c in o[w]]); x=wake(x,i*10+k,.14,2.,24.); x=ride(x,2.6 if i==1 else 1.9 if i==12 else 1.35); x=x*10**((LV[i][k]-lufs(x))/20); p=follow(x,.004,.12).mean()+1e-9; x=np.tanh(x/(p*1.7))*(p*1.7); y=y+x
        put(e,y,a)
        if LV[i][2] is not None: s=slice(a,a+n); z=B['tyre'][:,a:a+n].copy(); z=ride(z,2.4 if i in(1,12) else 1.); m=min(z.shape[1],n); z=np.tanh(z*10**((LV[i][2]-lufs(z))/20)*1.6)/1.6; put(ro,z,a,.02)
    return e,ro
def build(G={}):
    R=pickle.load(open('eng_shots.pkl','rb')); B={k:v for k,v in np.load('fx.npz').items()}; sw=B['tyre']*0
    e,ro=engines(R,B); hit=B['hit']+B['low']; h=follow(hit,.002,.22); sk=follow(B['skid'],.02,.2); d=1/(1+np.maximum(h-.06,0)*5.5); d*=1/(1+np.maximum(sk-.06,0)*2.2); f=B['fire']; p=np.sqrt(uniform_filter1d((f**2).mean(0),int(.1*SR)))+1e-6; f=np.tanh(f/(p*4.2))*(p*4.2)
    fx=dict(eng=e*d,road=ro*d,skid=B['skid'],hit=hit,far=B['far'],fire=f,amb=B['amb']); return fx
if __name__=='__main__':
    G=json.loads(sys.argv[1]) if len(sys.argv)>1 else {}; fx=build(G); np.savez('stems.npz',**fx); s=sum(fx.values()); L=moment(s); print('S   eng   road  skid  hit   far   fire  amb  | all, loudest moment')
    for i in range(17):
        a,b=int(ST[i]/24*SR),int(ST[i+1]/24*SR); q=lambda x:'%5.1f'%max(lufs(x[:,a:b]),-70); print('S%02d'%(i+1),*[q(fx[k]) for k in('eng','road','skid','hit','far','fire','amb')],'|',q(s),'%.1f'%L[int(a/SR/.05):int(b/SR/.05)].max())
