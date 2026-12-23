# real engine cycles in an order that never repeats: each turn of the simulated crank picks another recorded cycle of the right speed
from kit import *
def loops(k,ty,skip=()): 
    o=[]
    for f in glob.glob(SRC+k+'_%s_*.ogg'%ty): q=int(re.search(r'_(\d+)\.ogg',f)[1]); x=load(f); o.append((q,x/np.sqrt((x**2).mean())*.1)) if q not in skip else 0
    return sorted(o,key=lambda q:q[0])
def grain_engine(k,rpm,load_,seed,keep=.0):         # rpm, load at audio rate
    n=len(rpm); r=np.random.default_rng(seed); y=np.zeros(n+20000,f32); cyc=np.cumsum(rpm/120.)/SR; m=int(cyc[-1])-1; tc=np.interp(np.arange(m+2),cyc,np.arange(n)); L={t:loops(k,t) for t in('on','off')}; last={}
    for c in range(1,m):
        a=tc[c-1]; b=tc[c+1]; ln=int(b-a); q=float(rpm[int(tc[c])]); ld=float(load_[int(tc[c])]); w=np.sin(np.pi*(np.arange(ln)+.5)/ln)**2; g=np.zeros(ln)
        for ty,am in(('on',np.sqrt(ld)),('off',np.sqrt(1-ld)*.8)):
            if am<.05: continue
            S=L[ty]; rs=np.array([v[0] for v in S]); i=int(np.clip(np.searchsorted(rs,q)-1,0,len(S)-1)); j=min(i+1,len(S)-1); f=np.clip((q-rs[i])/max(rs[j]-rs[i],1),0,1); pick=j if r.random()<f else i
            q0,x=S[pick]; P=120./q0*SR; N_=int(len(x)/P); 
            for _ in range(8):
                z=int(r.integers(0,N_))
                if (ty,pick) not in last or abs(z-last[(ty,pick)][-1]) not in(0,1) and z not in last[(ty,pick)][-6:]: break
            last.setdefault((ty,pick),[]).append(z); pos=(z*P+np.arange(ln)*(2*P/ln))%(len(x)-1); e=pos.astype(int); h=pos-e; g+=(x[e]*(1-h)+x[e+1 if False else np.minimum(e+1,len(x)-1)]*h)*am
        y[int(a):int(a)+ln]+=(g*w).astype(f32)
    return y[:n]
if __name__=='__main__':
    from chk3 import sc
    for k,car in(('svj','red'),('765lt','black')):
        z=np.load('eng_%s.npz'%car); n=len(z['ex0_p']); rpm=np.interp(np.arange(n),np.arange(len(z['rpm']))*48,z['rpm']); thr=np.interp(np.arange(n),np.arange(len(z['thr']))*48,z['thr']); t=time.time(); g=grain_engine(k,rpm,np.clip(thr*1.1-.08,0,1),5); np.save('gran_%s.npy'%car,g); print(car,'%.1fs'%(time.time()-t))
        for a,b in((0,2.3),(2.4,5.1),(5.2,7.8),(7.9,9.7),(9.8,12),(12.2,15)): print('  %.1f-%.1f'%(a,b),sc(g[int(a*SR):int(b*SR)]))
