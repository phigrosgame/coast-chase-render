# the whole mix in one place, after two strangers had judged the film: engines clear, surroundings in single events, the crash the biggest thing in it
from remix import *; import engcont,ground,json
def shots(db,n,over=.35,default=0.):                # a fader position for every shot, gliding across the cuts
    y=np.zeros(n); 
    for i in range(1,18): y[int(ST[i-1]/24*SR):int(ST[i]/24*SR)]=db.get(i,default)
    y[int(ST[17]/24*SR):]=db.get(17,default); return (10**(uniform_filter1d(uniform_filter1d(y,int(over*SR)),int(over*.5*SR))/20)).astype(f32)
def main(G,out='mix.wav'):
    B={k:v for k,v in np.load('fx.npz').items()}; e,_,info=engcont.build_eng(); e=e[:,:N]; fr=np.arange(N)/SR*24; ip=lambda x,y:np.interp(fr,x,y).astype(f32)
    gr,ec,_=ground.build_ground(info,rk=dict(film=1.35,deep=11.,puddle=(30.,95.)),tk=dict(roar=.75,hiss=.80,rumble=.30,joint=.62,tread=.35)); yl,al=ground.last_drive(info); i0,i1=int(170/24*SR),int(420/24*SR); c0=int(1035/24*SR)
    E=G.get('eng',-19.4); g0=10**((E-lufs(e[:,i0:i1]))/20); e=e*g0*shots({5:-1.5,6:-1.5,7:-1.},N); ec=ec*g0*10**(G.get('echo',-8.)/20); gr=gr[:,:N]*shots({10:-4.,3:-1.,2:1.},N,.8); gr=gr*10**((E+G.get('road',-8.)-lufs(gr[:,i0:i1]))/20)
    j0,j1=int(1150/24*SR),int(1230/24*SR); q=np.ones(N,f32); q[c0:]=10**((G.get('last',-28.5)-lufs(e[:,j0:j1]))/20); e=e*q; la=np.zeros((2,N),f32); m=min(yl.shape[1],N-al); la[:,al:al+m]=yl[:,:m]; la=la*ip([1050,1061,1236,1262],[0,1,1,0]); la*=10**((G.get('roll',-32.)-lufs(la[:,j0:j1]))/20)
    hit=(np.tanh((B['hit']+B['low'])*ip([0,758,759,790,830,968,969,1030,1060,1270],[1.05,1.05,1.45,1.25,1.12,1.12,1.42,1.30,1.12,1.1])*1.05)*.93).astype(f32); h=follow(hit,.004,.25); o=np.maximum(1/(1+np.maximum(h-.10,0)*2.0),.60)
    r_=np.random.default_rng(5); H=np.zeros((2,N),f32); hm=bp((hit*ip([0,415,416,752,757],[0,0,1,1,0])).mean(0),90,2600,1)
    for j,(ta,ga) in enumerate(((.052,.50),(.071,.42),(.096,.30),(.128,.26),(.171,.20),(.233,.15),(.310,.11),(.420,.08))): p=r_.uniform(-.8,.8); d=int(ta*SR); y=np.zeros(N,f32); y[d:]=bp(hm,None,2600/(1+j*.22),1)[:-d]; H+=np.stack([y*np.cos((p+1)*np.pi/4),y*np.sin((p+1)*np.pi/4)]).astype(f32)*ga*.65
    f=B['fire']; p=np.sqrt(uniform_filter1d((f.astype(np.float64)**2).mean(0),int(.1*SR)))+1e-6; f=np.tanh(f/(p*4.2))*(p*4.2)
    z=np.load('env.npz'); fade=ip([0,14,752,764],[0,1,1,0]); env=np.zeros((2,N),f32); L0=lufs(e[:,i0:i1])
    for k,g in G.get('env',dict(sea=-9.,wind=-10.,passing=-3.)).items(): x=z[k][:,:N]; x=np.pad(x,((0,0),(0,N-x.shape[1]))); env+=(x*10**((L0+g-lufs(x[:,i0:i1]))/20)*(shots({1:3.,3:-1.5,8:-1.5,9:1.,10:1.5},N,.7) if k!='passing' else shots({7:-1.},N,.5))).astype(f32)
    env*=fade; T=dict(eng=e*o,road=gr*o+la,echo=(ec*o+H).astype(f32),skid=B['skid']*10**(-3.6/20)*ip([0,1035,1036],[1,1,1.25]),hit=hit,far=B['far']*ip([0,758,759,806,826,866,884,960],[.85,.85,1.15,1.1,.50,.50,1.05,.9]),fire=(f*.72).astype(f32),amb=B['amb']*ip([0,1250,1275],[1.,1.,.55])); q_=np.arange(-14,11,3.); g=[]
    for a,b in SH:                                   # surroundings against engines, as the ear hears them
        r=[]
        for v in q_: x,y=pair(env*10**(v/20),T['eng']+T['echo'],T['road']+T['hit'],a/24,b/24); r.append(np.log(float(x.mean()/y.mean())+1e-6))
        g.append(float(np.interp(np.log(G.get('want',.42)),np.maximum.accumulate(np.array(r)+np.arange(len(q_))*1e-6),q_)))
    g=np.array(g); md=np.median(g[1:11]); g=md+.8*(g-md); g[0]=max(g[0],md-2.); T['env']=(env*shots({k+1:v for k,v in enumerate(g)},N,.7,g[-1])).astype(f32); print('surroundings',' '.join('S%02d %+.1f'%(k+1,v) for k,v in enumerate(g)))
    T['eng']=T['eng']*(10**(np.interp(fr,[0,60,104,742,752,1185,1205,1262,1275],[0,.5,1.,1.,0,0,1.25,1.25,1.])*G.get('boost',3.4)/20)).astype(f32)      # and now the engines step forward; the surroundings stay where they are
    d=np.zeros(N)
    for c in np.load('cone_t.npy'): a=int(c/24*SR)-int(.004*SR); m=int(.20*SR); q=np.arange(m)/SR; d[a:a+m]=np.maximum(d[a:a+m],np.minimum(q/.004,1)*np.exp(-np.maximum(q-.02,0)/.040))
    d=(10**(-4*d/20)).astype(f32)
    for k in('eng','road','echo','skid','env'): T[k]=T[k]*d
    mu=np.load('/home/claude/chase/snd/mix/st_mus3.npy')[:,:N]; mu=np.pad(mu,((0,0),(0,max(N-mu.shape[1],0)))); ch=ip([0,100,125,745,765],[0,0,1,1,0]); mu=mu-ch*.68*np.stack([bp(np.asarray(c,f32),390,760,2) for c in mu])          # in the chase the score leaves the engines their notes
    sec=[(0,108,-31.5),(108,760,G.get('mu',-28.)),(760,860,-25.),(860,966,-27),(966,1052,-21.5),(1052,1140,-26.5),(1140,1255,-25.5),(1255,END*24,-22.5)]; k=np.zeros(N)
    for a,b,L in sec: i,j=int(a/24*SR),min(int(b/24*SR),N); k[i:j]=np.clip(L-lufs(mu[:,i:j]),-30,14)
    k[int(END*SR):]=k[int(END*SR)-1]; gm=10**(uniform_filter1d(k,int(.5*SR))/20); h2=follow(hit,.004,.45); T['mus']=(mu*gm*np.maximum(1/(1+np.maximum(h2-.10,0)*2.6),.5)).astype(f32)
    n=M; fd=np.interp(np.arange(n)/SR*24,[0,6,END*24-40,END*24-1],[0,1,1,0]).astype(f32); T={k:(v[:,:n]*fd).astype(f32) for k,v in T.items()}; np.savez('stems.npz',**T)
    _,mx=mix(T,out,None,G.get('trim',0.)); Lm=moment(mx); print('shot    eng   road   env  echo  skid   hit    far   fire   amb  music |   mix | loudest quietest')
    for i in range(18): a=int(ST[i]/24*SR); b=int((ST[i+1] if i<17 else END*24)/24*SR); q=lambda x:'%6.1f'%max(lufs(x[:,a:b]),-70); w=Lm[int(a/SR/.05):int(b/SR/.05)]; print('S%02d '%(i+1),*[q(T[k]) for k in('eng','road','env','echo','skid','hit','far','fire','amb','mus')],'|',q(mx),'| %6.1f %6.1f'%(w.max(),w.min()))
    return T,mx
if __name__=='__main__': main(json.loads(sys.argv[1]) if len(sys.argv)>1 else {})
