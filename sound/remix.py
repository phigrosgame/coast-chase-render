# only the faders: the finished sounds, mixed again with the surroundings at a chosen share of what the ear hears
from loud import *; from mixdown import *
SH=[(0,110),(110,170),(170,250),(250,290),(290,340),(340,390),(390,450),(450,530),(530,590),(590,660),(660,720),(720,750)]
def half(S,want=.5,lo=2.,hi=8.):                   # for every shot: how many dB until surroundings : engines = want
    eng=S['eng']+S['echo']; rest=S['mus']+S['hit']*0; o=[]
    for a,b in SH:
        g_=[-2,0,2,4,6,8]; r=[]; 
        for g in g_: x,y=pair((S['road']+S['amb'])*10**(g/20),eng,rest,a/24,b/24); r.append(np.log(float(x.mean()/y.mean())+1e-6))
        o.append(float(np.clip(np.interp(np.log(want),np.maximum.accumulate(np.array(r)+np.arange(6)*1e-6),g_),lo,hi)))
    return o
def curve(g,N):                                     # the fader moves within a third of a second at every cut
    y=np.zeros(N); 
    for (a,b),q in zip(SH,g): y[int(a/24*SR):int(b/24*SR)]=q
    y[int(750/24*SR):]=0; return 10**(uniform_filter1d(uniform_filter1d(y,int(.30*SR)),int(.15*SR))/20)
def mix(S,name,env=None,trim=0.):
    S=dict(S); N_=S['eng'].shape[1]; g=None
    if env is not None: g=half(S,env); c=curve(g,N_).astype(f32); S['road']=S['road']*c; S['amb']=S['amb']*np.where(np.arange(N_)<750/24*SR,c,1).astype(f32); print('road up by',' '.join('S%02d %+.1f'%(i+1,q) for i,q in enumerate(g)))
    fx=limit(sum(S[k] for k in S if k!='mus')*10**(trim/20),.93); m=limit(fx+S['mus']*10**(trim/20),.84,.10)
    r=subprocess.Popen(['ffmpeg','-y','-v','error','-f','f32le','-ac','2','-ar',str(SR),'-i','-','-c:a','pcm_s24le',name],stdin=subprocess.PIPE); r.stdin.write(np.ascontiguousarray(m.T,f32).tobytes()); r.stdin.close(); r.wait(); print(name,'%.1f LUFS'%lufs(m),'peak %.2f'%np.abs(m).max()); return S,m
if __name__=='__main__':
    z=np.load('stems5.npz'); S={k:z[k] for k in z.keys()}; T,m=mix(S,sys.argv[2],float(sys.argv[1]))
    for a,b in SH[1:]: x,y=pair(T['road']+T['amb'],T['eng']+T['echo'],T['mus'],a/24,b/24); print('%.2f'%(x.mean()/y.mean()),end=' ')
    print('= surroundings : engines as heard, shot by shot')
