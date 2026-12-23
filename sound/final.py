# effects lead, music gives way; quiet is quiet and loud is loud
from mixdown import *
def main(G):
    fx=build(); b_=10**(-3.6/20)
    for q in('eng','road','skid'): fx[q]=fx[q]*b_
    fx['far']=fx['far']*.85; fx['fire']=fx['fire']*.72; fx['amb']=fx['amb']*.80; w=np.interp(fr,[0,758,759,775,968,969,1010,1270],[1.12,1.12,1.3,1.12,1.12,1.6,1.12,1.1]); fx['hit']=(np.tanh(fx['hit']*w*1.05)*.93).astype(f32)                # each blow is allowed its full weight, once
    h0=follow(fx['hit'],.002,.16); o=1/(1+np.maximum(h0-.12,0)*3.2)
    for q in('eng','road','far','fire','skid'): fx[q]=fx[q]*(o if q!='far' else o**.5)
    s=sum(fx.values()); mu=np.load('/home/claude/chase/snd/mix/st_mus2.npy')[:,:N]; mu=np.pad(mu,((0,0),(0,max(N-mu.shape[1],0))))
    # the score, section by section, to its own place under (or over) the effects
    sec=[(0,108,-28),(108,170,-21.5),(170,250,-21.5),(250,290,-25),(290,340,-21),(340,390,-22),(390,420,-20.5),(420,450,-27),(450,530,-21.5),(530,590,-24),(590,660,-18),(660,720,-21),(720,758,-19.5),(758,860,-22),(860,966,-22.5),(966,1050,-15.5),(1050,1140,-20.5),(1140,1270,-18.5),(1270,END*24,-19.)]
    k=np.zeros(N); 
    for a,b,L in sec:
        i,j=int(a/24*SR),min(int(b/24*SR),N); l=lufs(mu[:,i:j]); k[i:j]=np.clip(L+G.get('mu',0)-l,-30,12)
    k[int(END*SR):]=k[int(END*SR)-1]; g=10**(uniform_filter1d(k,int(.16*SR))/20); h=follow(fx['hit']+fx['skid']*.5,.004,.35); e=follow(fx['eng'],.05,.4); d=1/(1+np.maximum(h-.10,0)*4.5)/(1+np.maximum(e-.16,0)*1.2); q=np.interp(fr,[968,970,990,1010],[0,1,1,0]); d=np.maximum(d,q*.62); mu=mu*(g*d*10**(-3.4/20)).astype(f32)
    n=M; x=s[:,:n]; m=mu[:,:n]; fade_=np.interp(np.arange(n)/SR*24,[0,6,END*24-40,END*24-1],[0,1,1,0]); fxo=limit(x*fade_,.93); mix=limit((fxo+m*fade_)*10**(G.get('out',0)/20),.84,.10)
    from tkit import wv
    def w24(p,y): r=subprocess.Popen(['ffmpeg','-y','-v','error','-f','f32le','-ac','2','-ar',str(SR),'-i','-','-c:a','pcm_s24le',p],stdin=subprocess.PIPE); r.stdin.write(np.ascontiguousarray(y.T,f32).tobytes()); r.stdin.close(); r.wait()
    w24('mix2.wav',mix); w24('mix2_fx.wav',(fxo).astype(f32)); w24('mix2_mu.wav',(m*fade_).astype(f32)); L=moment(mix); Lf=moment(fxo)
    print('shot    fx   music   mix  | loudest moment, quietest moment'); 
    for i in range(18):
        a=int(ST[i]/24*SR); b=int((ST[i+1] if i<17 else END*24)/24*SR); a2,b2=int(a/SR/.05),max(int(b/SR/.05),1); print('S%02d  %6.1f %6.1f %6.1f | %6.1f %6.1f'%(i+1,lufs(fxo[:,a:b]),lufs(m[:,a:b]),lufs(mix[:,a:b]),L[a2:b2].max(),L[a2:b2].min()))
    t=subprocess.run(['ffmpeg','-hide_banner','-nostats','-i','mix2.wav','-af','ebur128=peak=true:framelog=quiet','-f','null','-'],capture_output=True,text=True).stderr; print(' '.join(re.findall(r'(?:I|LRA|Peak):\s+-?[\d.]+',t))); return fxo,m,mix
if __name__=='__main__': main(json.loads(sys.argv[1]) if len(sys.argv)>1 else {})
