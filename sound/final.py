# the mix: unbroken engines, unbroken score; only blows stand out
from mixdown import *
import engcont,ground
def main(G):
    B={k:v for k,v in np.load('fx.npz').items()}; e,ro,info=engcont.build_eng(); gr,ec,_=ground.build_ground(info); yl,al=ground.last_drive(info); i0,i1=int(170/24*SR),int(420/24*SR); g0=10**((-18.4-lufs(e[:,i0:i1]))/20); e=e*g0; ro=ro*g0
    c0=int(1048/24*SR); ro[:,:c0]=0; w0=lufs(gr[:,i0:i1]); gr=gr*10**((-18.4+G.get('ground',-4.0)-w0)/20); ec=ec*g0*10**(G.get('echo',-4.0)/20); ro[:,:]=0; ro+=gr[:,:N]
    j0,j1=int(1150/24*SR),int(1262/24*SR); q=np.ones(N,f32); a=10**((G.get('last',-30.5)-lufs(e[:,j0:j1]))/20); q[c0:]=a; e=e*q; la=np.zeros((2,N),f32); m=min(yl.shape[1],N-al); la[:,al:al+m]=yl[:,:m]; u=np.arange(N)/SR; la=la*np.interp(u,[43.75,44.2,55.0,57.1],[0,1,1,0]).astype(f32); z_=int(1160/24*SR); la*=10**((G.get('roll',-29.3)-lufs(la[:,z_:j1]))/20); ro=ro+la                          # the slow drive home is a murmur: tyres on wet asphalt, and an engine that hardly works
    hit=(np.tanh((B['hit']+B['low'])*np.interp(fr,[0,758,759,775,968,969,1010,1270],[1.12,1.12,1.3,1.12,1.12,1.6,1.12,1.1])*1.05)*.93).astype(f32); h=follow(hit,.004,.25); o=np.maximum(1/(1+np.maximum(h-.10,0)*2.0),.60)                                                            # engines step back a little under a blow, never vanish
    f=B['fire']; p=np.sqrt(uniform_filter1d((f**2).mean(0),int(.1*SR)))+1e-6; f=np.tanh(f/(p*4.2))*(p*4.2); sk=B['skid']*10**(-3.6/20)
    r_=np.random.default_rng(5); H=np.zeros((2,N),f32); w=np.interp(np.arange(N)/SR*24,[0,415,416,752,757],[0,0,1,1,0]).astype(f32); hm=bp((hit*w).mean(0),90,2600,1)                       # the blows come back off the rock face too
    for j,(ta,ga) in enumerate(((.052,.50),(.071,.42),(.096,.30),(.128,.26),(.171,.20),(.233,.15),(.310,.11),(.420,.08))): p=r_.uniform(-.8,.8); d=int(ta*SR); y=np.zeros(N,f32); y[d:]=bp(hm,None,2600/(1+j*.22),1)[:-d]; H+=np.stack([y*np.cos((p+1)*np.pi/4),y*np.sin((p+1)*np.pi/4)]).astype(f32)*ga*G.get('slap',.75)
    fx=dict(eng=e*o,road=ro*o,echo=(ec*o+H).astype(f32),skid=sk,hit=hit,far=B['far']*.85,fire=(f*.72).astype(f32),amb=B['amb']*.80); s=sum(fx.values())
    mu=np.load('/home/claude/chase/snd/mix/st_mus3.npy')[:,:N]; mu=np.pad(mu,((0,0),(0,max(N-mu.shape[1],0)))); sec=[(0,108,-31.5),(108,760,-25.2),(760,860,-26),(860,966,-26.5),(966,1052,-20.5),(1052,1140,-26.5),(1140,1270,-26),(1270,END*24,-23.5)]; k=np.zeros(N)
    for a,b,L in sec: i,j=int(a/24*SR),min(int(b/24*SR),N); k[i:j]=np.clip(L+G.get('mu',0)-lufs(mu[:,i:j]),-30,14)
    k[int(END*SR):]=k[int(END*SR)-1]; g=10**(uniform_filter1d(k,int(.5*SR))/20); h2=follow(hit,.004,.45); d=np.maximum(1/(1+np.maximum(h2-.10,0)*2.6),.5); mu=(mu*g*d).astype(f32)
    n=M; fd=np.interp(np.arange(n)/SR*24,[0,6,END*24-40,END*24-1],[0,1,1,0]); fxo=limit(s[:,:n]*fd,.93); mix=limit(fxo+mu[:,:n]*fd,.84,.10)
    def w24(p,y): r=subprocess.Popen(['ffmpeg','-y','-v','error','-f','f32le','-ac','2','-ar',str(SR),'-i','-','-c:a','pcm_s24le',p],stdin=subprocess.PIPE); r.stdin.write(np.ascontiguousarray(y.T,f32).tobytes()); r.stdin.close(); r.wait()
    w24('mix3.wav',mix); w24('mix3_fx.wav',fxo.astype(f32)); np.savez('stems3.npz',mus=(mu[:,:n]*fd).astype(f32),**{k:v[:,:n].astype(f32) for k,v in fx.items()}); L=moment(mix)
    print('shot    eng   road  echo  skid   hit    far   fire   amb  music |   mix | loudest quietest moment')
    for i in range(18):
        a=int(ST[i]/24*SR); b=int((ST[i+1] if i<17 else END*24)/24*SR); q=lambda x:'%6.1f'%max(lufs(x[:,a:b]),-70); print('S%02d '%(i+1),*[q(fx[k]) for k in('eng','road','echo','skid','hit','far','fire','amb')],q(mu),'|',q(mix),'| %6.1f %6.1f'%(L[int(a/SR/.05):int(b/SR/.05)].max(),L[int(a/SR/.05):int(b/SR/.05)].min()))
    t=subprocess.run(['ffmpeg','-hide_banner','-nostats','-i','mix3.wav','-af','ebur128=peak=true:framelog=quiet','-f','null','-'],capture_output=True,text=True).stderr; print(' '.join(re.findall(r'(?:I|LRA|Peak):\s+-?[\d.]+',t)))
if __name__=='__main__': main(json.loads(sys.argv[1]) if len(sys.argv)>1 else {})
