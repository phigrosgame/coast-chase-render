# the mix with a world around the cars: the surroundings are set by what the ear hears of them next to the engines, and never jump at a cut
from remix import *
def main(src,out,want=1.,eng_=-2.5,road_=-2.,late=3.,trim=-.5,rel=dict(sea=-5.,wind=-3.,passing=-4.),soft=.55,video=None):
    z=np.load(src); S={k:z[k] for k in z.keys()}; n=S['eng'].shape[1]; e=np.load('env.npz'); fr=np.arange(n)/SR*24; i,j=int(170/24*SR),int(420/24*SR); L=lufs(S['eng'][:,i:j]); fade=np.interp(fr,[0,14,752,764],[0,1,1,0]); env=np.zeros((2,n),f32)
    for k,g in rel.items(): x=e[k][:,:n]; x=np.pad(x,((0,0),(0,n-x.shape[1]))); env+=(x*10**((L+g-lufs(x[:,i:j]))/20)).astype(f32)
    env*=fade.astype(f32); T=dict(S); T['eng']=S['eng']*(10**(np.interp(fr,[0,100,120,745,752],[0,0,eng_,eng_,0])/20)).astype(f32); T['road']=S['road']*(10**(np.interp(fr,[0,750,760,1045,1065],[road_,road_,0,0,2])/20)).astype(f32); T['amb']=S['amb']*(10**(np.interp(fr,[0,60,140,1045,1065],[2,2,0,0,late])/20)).astype(f32); g=[]
    for a,b in SH:
        q=np.arange(-14,11,3.); r=[]
        for v in q: x,y=pair(env*10**(v/20),T['eng']+T['echo'],T['mus']+T['road']+T['hit'],a/24,b/24); r.append(np.log(float(x.mean()/y.mean())+1e-6))
        g.append(float(np.interp(np.log(want),np.maximum.accumulate(np.array(r)+np.arange(len(q))*1e-6),q)))
    g=np.array(g); m=np.median(g[1:11]); g=m+soft*(g-m); g[0]=min(g[0],m-2.5); y=np.zeros(n)
    for (a,b),v in zip(SH,g): y[int(a/24*SR):int(b/24*SR)]=v
    y[int(750/24*SR):]=g[-1]; y=uniform_filter1d(uniform_filter1d(y,int(.7*SR)),int(.4*SR)); h=np.sqrt(np.maximum(uniform_filter1d((S['hit'].astype(np.float64)**2).mean(0),int(.12*SR)),0)); env*=(10**(y/20)*np.where(np.abs(fr-705)<48,1,np.maximum(1/(1+np.maximum(h-.10,0)*2.),.55))).astype(f32); T['env']=env; print('surroundings',' '.join('S%02d %+.1f'%(k+1,v) for k,v in enumerate(g)))
    d=np.zeros(n)                                    # everything steps back 5 dB for a moment under each cone
    for c in np.load('cone_t.npy'): a=int(c/24*SR)-int(.004*SR); m=int(.30*SR); q=np.arange(m)/SR; d[a:a+m]=np.maximum(d[a:a+m],np.minimum(q/.004,1)*np.exp(-np.maximum(q-.03,0)/.085))
    d=(10**(-5*d/20)).astype(f32)
    for k in T:
        if k not in('hit','mus'): T[k]=T[k]*d
    return mix(T,out,None,trim)
if __name__=='__main__':
    T,m=main(sys.argv[1],sys.argv[2],float(sys.argv[3]))
    for k,(a,b) in enumerate(SH): i,j=int(a/24*SR),int(b/24*SR); x,y=pair(T['env'],T['eng']+T['echo'],T['mus']+T['road'],a/24,b/24); print('S%02d surroundings %.2f : 1 engine | engine %.1f surroundings %.1f road %.1f mix %.1f'%(k+1,x.mean()/y.mean(),lufs(T['eng'][:,i:j]),lufs(T['env'][:,i:j]),lufs(T['road'][:,i:j]),lufs(m[:,i:j])))
    sys.path.insert(0,'/home/claude/film/ear'); import ear; from tkit import wv; wv('/tmp/em.wav',m/np.abs(m).max()*.9)
    for k,(a,b) in enumerate(SH+[(1140,1262)]): y=ear.audio('/tmp/em.wav',a/24,b/24); print('S%02d'%(k+1),ear.top(ear.tag(y/np.abs(y).max()*.5,.24).mean(0),6))
