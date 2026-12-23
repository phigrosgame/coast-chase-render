# the mix: unbroken engines, unbroken score; only blows stand out
from mixdown import *
import engcont
def main(G):
    B={k:v for k,v in np.load('fx.npz').items()}; e,ro,info=engcont.build_eng(); i0,i1=int(170/24*SR),int(420/24*SR); g0=10**((-18.4-lufs(e[:,i0:i1]))/20); e=e*g0; ro=ro*g0*10**(G.get('road',0)/20)
    j0,j1=int(1150/24*SR),int(1262/24*SR); k0,k1=int(1095/24*SR),int(1138/24*SR); q=np.ones(N,f32); a=10**((G.get('last',-30.5)-lufs(e[:,j0:j1]))/20); q[int(1048/24*SR):]=a; e=e*q; z_=int(1190/24*SR); ro[:,int(1048/24*SR):]*=10**((-36.5-lufs(ro[:,z_:j1]))/20)                          # the slow drive home is a murmur, not a race
    hit=(np.tanh((B['hit']+B['low'])*np.interp(fr,[0,758,759,775,968,969,1010,1270],[1.12,1.12,1.3,1.12,1.12,1.6,1.12,1.1])*1.05)*.93).astype(f32); h=follow(hit,.004,.25); o=np.maximum(1/(1+np.maximum(h-.10,0)*2.0),.60)                                                            # engines step back a little under a blow, never vanish
    f=B['fire']; p=np.sqrt(uniform_filter1d((f**2).mean(0),int(.1*SR)))+1e-6; f=np.tanh(f/(p*4.2))*(p*4.2); sk=B['skid']*10**(-3.6/20)
    fx=dict(eng=e*o,road=ro*o,skid=sk,hit=hit,far=B['far']*.85,fire=(f*.72).astype(f32),amb=B['amb']*.80); s=sum(fx.values())
    mu=np.load('/home/claude/chase/snd/mix/st_mus3.npy')[:,:N]; mu=np.pad(mu,((0,0),(0,max(N-mu.shape[1],0)))); sec=[(0,108,-31.5),(108,760,-25.2),(760,860,-26),(860,966,-26.5),(966,1052,-20.5),(1052,1140,-26.5),(1140,1270,-26),(1270,END*24,-23.5)]; k=np.zeros(N)
    for a,b,L in sec: i,j=int(a/24*SR),min(int(b/24*SR),N); k[i:j]=np.clip(L+G.get('mu',0)-lufs(mu[:,i:j]),-30,14)
    k[int(END*SR):]=k[int(END*SR)-1]; g=10**(uniform_filter1d(k,int(.5*SR))/20); h2=follow(hit,.004,.45); d=np.maximum(1/(1+np.maximum(h2-.10,0)*2.6),.5); mu=(mu*g*d).astype(f32)
    n=M; fd=np.interp(np.arange(n)/SR*24,[0,6,END*24-40,END*24-1],[0,1,1,0]); fxo=limit(s[:,:n]*fd,.93); mix=limit(fxo+mu[:,:n]*fd,.84,.10)
    def w24(p,y): r=subprocess.Popen(['ffmpeg','-y','-v','error','-f','f32le','-ac','2','-ar',str(SR),'-i','-','-c:a','pcm_s24le',p],stdin=subprocess.PIPE); r.stdin.write(np.ascontiguousarray(y.T,f32).tobytes()); r.stdin.close(); r.wait()
    w24('mix3.wav',mix); w24('mix3_fx.wav',fxo.astype(f32)); np.savez('stems3.npz',mus=(mu[:,:n]*fd).astype(f32),**{k:v[:,:n].astype(f32) for k,v in fx.items()}); L=moment(mix)
    print('shot    eng   road  skid   hit    far   fire   amb  music |   mix | loudest quietest moment')
    for i in range(18):
        a=int(ST[i]/24*SR); b=int((ST[i+1] if i<17 else END*24)/24*SR); q=lambda x:'%6.1f'%max(lufs(x[:,a:b]),-70); print('S%02d '%(i+1),*[q(fx[k]) for k in('eng','road','skid','hit','far','fire','amb')],q(mu),'|',q(mix),'| %6.1f %6.1f'%(L[int(a/SR/.05):int(b/SR/.05)].max(),L[int(a/SR/.05):int(b/SR/.05)].min()))
    t=subprocess.run(['ffmpeg','-hide_banner','-nostats','-i','mix3.wav','-af','ebur128=peak=true:framelog=quiet','-f','null','-'],capture_output=True,text=True).stderr; print(' '.join(re.findall(r'(?:I|LRA|Peak):\s+-?[\d.]+',t)))
if __name__=='__main__': main(json.loads(sys.argv[1]) if len(sys.argv)>1 else {})
