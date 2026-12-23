import sys; sys.path.insert(0,'/home/claude/chase/snd/mix'); from lib import *; import ctypes as ct,time
LIB=ct.CDLL('/home/claude/chase/snd/sim/libengine.so'); FS=144000
WALL,VALVE,JUNC,OPEN=0,1,2,3
A=lambda d:np.pi*d*d/4
class Net:
    def __init__(s): s.P=[];s.J=[];s.T=[];s.m=0;s.out={}
    def junc(s,V,g=1.35,Tw=900,h=2.): s.J.append([V,g,Tw,h]); return len(s.J)-1
    def pipe(s,L,d,e0,e1,dx=.015,fr=.03,ht=1.,Tw=900,g=1.35):
        n=max(int(round(L/dx)),4); s.P.append([n,L/n,A(d),fr,ht,Tw,g,*e0,*e1]); return len(s.P)-1
def v12(R=None,asym=1.,runner=.46,sec=.42,main=.55,tail=.55,muf=.005,xo=True):
    R=R or np.random.default_rng(3); n=Net(); C=[]; order=[1,12,4,9,2,11,6,7,3,10,5,8]                         # firing order, 60 degrees apart; 1-6 left bank, 7-12 right
    off={c:i*60. for i,c in enumerate(order)}; bank={}
    for b in(0,1):
        cols=[n.junc(.00035) for _ in(0,1)]; mj=n.junc(.0005,Tw=850); mu=n.junc(muf,Tw=700,h=6.); pl=n.junc(.0075,1.4,320,2.); bank[b]=(cols,mj,mu,pl)
        for q in cols: n.pipe(sec*(1+R.normal(0,.03*asym)),.052,(JUNC,q),(JUNC,mj),fr=.035,Tw=880)
        n.pipe(main,.068,(JUNC,mj),(JUNC,mu),fr=.06,Tw=800); t=n.pipe(tail,.075,(JUNC,mu),(OPEN,b),fr=.04,Tw=650); n.out['ex%d'%b]=t
    for b in(0,1): pl=bank[b][3]; d=n.pipe(.60,.095,(VALVE,0),(OPEN,2+b),g=1.4,Tw=310,fr=.02); n.out['in%d'%b]=d; n.T.append([pl,d,0])
    if xo: n.pipe(.25,.05,(JUNC,bank[0][2]),(JUNC,bank[1][2]),fr=.05,Tw=700)
    for c in range(1,13):
        b=0 if c<=6 else 1; k=(c-1)%6; cols,mj,mu,pl=bank[b]; e=n.pipe(runner*np.clip(1+R.normal(0,.05*asym),.6,1.5),.043,(VALVE,0),(JUNC,cols[k//3]),fr=.03,Tw=950); i=n.pipe(.28*(1+R.normal(0,.01)),.050,(VALVE,0),(JUNC,pl),g=1.4,Tw=330,fr=.02); C.append([off[c],e,i,1+R.normal(0,.018*asym)])
    n.C=C; n.cy=dict(B=.095,S=.0764,rod=.140,CR=11.8,evo=118,evc=382,ivo=338,ivc=598,Ae=.00125,Ai=.00165,cov=.022,turb=.10,Ath=.0052,popE=1000.,covph=1.6,pj0=0,pj1=7); return n
def v8(R=None,asym=1.,runner=.55,main=1.0,tail=.6,muf=.007):         # cross-plane crank: the two banks fire unevenly
    R=R or np.random.default_rng(5); n=Net(); C=[]; order=[1,8,4,3,6,5,7,2]; off={c:i*90. for i,c in enumerate(order)}; bank={}
    for b in(0,1):
        col=n.junc(.0006); mu=n.junc(muf,Tw=700,h=6.); pl=n.junc(.0085,1.4,320,2.); bank[b]=(col,mu,pl); n.pipe(main,.076,(JUNC,col),(JUNC,mu),fr=.06,Tw=800); t=n.pipe(tail,.080,(JUNC,mu),(OPEN,b),fr=.04,Tw=650); n.out['ex%d'%b]=t
    for b in(0,1): pl=bank[b][2]; d=n.pipe(.70,.100,(VALVE,0),(OPEN,2+b),g=1.4,Tw=310,fr=.02); n.out['in%d'%b]=d; n.T.append([pl,d,0])
    n.pipe(.30,.055,(JUNC,bank[0][1]),(JUNC,bank[1][1]),fr=.05,Tw=700)
    for c in range(1,9):
        b=(c+1)%2; col,mu,pl=bank[b]; e=n.pipe(runner*np.clip(1+R.normal(0,.07*asym),.6,1.5),.049,(VALVE,0),(JUNC,col),fr=.03,Tw=950); i=n.pipe(.24*(1+R.normal(0,.01)),.056,(VALVE,0),(JUNC,pl),g=1.4,Tw=330,fr=.02); C.append([off[c],e,i,1+R.normal(0,.02*asym)])
    n.C=C; n.cy=dict(B=.1033,S=.0923,rod=.154,CR=11.0,evo=112,evc=390,ivo=332,ivc=606,Ae=.0015,Ai=.0020,cov=.030,turb=.10,Ath=.0068,popE=1100.,covph=2.0,pj0=0,pj1=3); return n
def run(net,rpm,thr,fuel=None,pop=None,boost=None,seed=1,ktr=FS//1000,outs=None,fs=FS):       # tracks are given once a millisecond
    n=(len(rpm)-2)*ktr; f=lambda a,d:np.ascontiguousarray(np.full(len(rpm),d) if a is None else a,np.float32); rpm=f(rpm,0);thr=f(thr,1);fuel=f(fuel,1);pop=f(pop,0);boost=f(boost,1)
    P=np.ascontiguousarray(net.P,np.float64);J=np.ascontiguousarray(net.J,np.float64);C=np.ascontiguousarray(net.C,np.float64);T=np.ascontiguousarray(net.T,np.int32); c=net.cy; geo=np.array([c['B'],c['S'],c['rod'],c['CR'],c['evo'],c['evc'],c['ivo'],c['ivc'],c['Ae'],c['Ai'],c['cov'],c['turb'],c['Ath'],c['popE'],c['covph'],c['pj0'],c['pj1'],0.])
    outs=outs or [(k,w) for k in net.out for w in('p','u')]+[('blk','b')]; op=[]
    for k,w in outs: op+= [net.out[k],0 if w=='p' else 1] if w in 'pu' else [0,2]
    op=np.array(op,np.int32); o=np.zeros((len(outs),n),f32); st=np.zeros(8); v=lambda a:a.ctypes.data_as(ct.c_void_p); LIB.run.restype=ct.c_int
    r=LIB.run(len(P),v(P),len(J),v(J),len(C),v(C),v(geo),ct.c_int(fs),ct.c_long(n),ct.c_int(ktr),v(rpm),v(thr),v(fuel),v(pop),v(boost),len(outs),v(op),v(o),len(T),v(T),ct.c_uint64(seed),v(st)); assert r>0,r
    return {'%s_%s'%(k,w):o[i] for i,(k,w) in enumerate(outs)},st,r
def dn(x): return resample_poly(x,1,FS//48000).astype(f32)
if __name__=='__main__':
    for name,mk,rs in(('v12',v12,(3000,6000,8000)),('v8',v8,(2500,4500,6300))):
        for r in rs:
            net=mk(); t=time.time(); o,st,N=run(net,np.full(1502,r),np.ones(1502)); print(name,r,'cells',N,'%.2fs for 1.5s'%(time.time()-t),'exhaust %.0f K, %.0f hp'%(st[0],st[1]),{k:(round(float(np.abs(v[48000:]).max()),1),bool(np.isfinite(v).all())) for k,v in o.items()})
