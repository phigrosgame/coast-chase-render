# both engines through the whole film, heard from every camera
from scene import *
def source(k,jr,seed):
    from var import eqcurve,appl,LAM; from gran import grain_engine
    z=np.load('eng_%s.npz'%k); s=lambda c:np.asarray(z[c],f32); n=len(s('ex0_p')); rpm=np.interp(np.arange(n),np.arange(len(z['rpm']))*48,z['rpm']); thr=np.interp(np.arange(n),np.arange(len(z['thr']))*48,z['thr']); gear=z['gear'][np.minimum(np.arange(n)//48,len(z['gear'])-1)]; red=k.startswith('red')
    e=[]
    for b in(0,1): p=s('ex%d_p'%b); q=np.sign(p)*np.minimum(np.abs(p),5200+(np.abs(p)-5200)*.22); e.append(q+jet(s('ex%d_u'%b),seed+b,jr))                         # the loudest pops held back a little, as air and microphone would
    r=(1.,.38) if red else (1.,.8); y=e[0]*r[0]+e[1]*r[1]; fc,g=eqcurve(y[int(.3*SR):],LAM,.7 if red else .6); st=y.std(); e=[appl(c,fc,g) for c in e]; q=e[0]*r[0]+e[1]*r[1]; e=[c*st/q.std() for c in e]                       # a real recording's balance of low and high
    if not red: g=grain_engine('765lt',rpm,np.clip(thr*1.1-.08,0,1),seed); a=np.sqrt(np.convolve((e[0]*r[0]+e[1]*r[1])**2,np.ones(4800)/4800,'same')); g/=g.std(); e[0]=e[0]+g*a*.38; e[1]=e[1]+g*a*.38                # and some of the texture of real cycles
    i=s('in0_p')+s('in1_p')*.6; i=i+jet((s('in0_u')+s('in1_u'))*2.2,seed+5,60.,500,6000)
    b=s('blk_b'); b=bp(b,350,None,1); b=bp(b,None,5200,1); b=b/b.std()*15*(.35+.65*thr)*(rpm/7000)**1.5
    if red:                                          # straight-cut gears: a thin whine that jumps with every shift
        tz=np.array([13,17,19,23,26,29,31.])[np.clip(gear.astype(int),1,6)]; ph=np.cumsum(rpm/60*tz)/SR*2*np.pi; am=np.clip(1+.5*wander(n,.02,seed+9),.1,2)*(.25+.75*thr)*(rpm/8000)**2; w=(np.sin(ph)+.45*np.sin(2*ph+1)+.3*np.sin(ph+.6*np.sin(np.cumsum(rpm/60)/SR*2*np.pi)))*am*2.5; b=b+w.astype(f32)
    q=np.clip(np.arange(n)/(.06*SR),0,1)**2 if t0_in(z) else 1.; e=[(c*q).astype(f32) for c in e]; i=i*q; b=b*q
    return dict(ex=e,inn=i.astype(f32),blk=b.astype(f32),t0=float(z['t0']),rpm=rpm,r=r)
def t0_in(z): return float(z['t0'])>0
def cars():
    return dict(red=source('red',95.,31),black=source('black',95.,41),red2=source('red2',95.,51),black2=source('black2',95.,61))
OFF=dict(H=dict(ex=((-2.15,.33,.55),(-2.15,-.33,.55)),inn=(-.5,0,1.1),blk=(-.9,0,.6)),R=dict(ex=((-2.2,.55,.35),(-2.2,-.55,.35)),inn=(1.9,0,.5),blk=(1.2,0,.6)))
def shot_engines(i,S,scale=dict(ex=1.,inn=1.,blk=1.)):
    s=Shot(i); s.zr=road_z(i); o={}
    for w,k in(('H','red' if i<14 else 'red2'),('R','black' if i<13 else 'black2')):
        if w not in s.car or (i>13 and w=='R' and i!=14) or i==13 or i==15: continue
        c=S[k]; y=0
        for m,(sig,of) in enumerate(zip(c['ex'],OFF[w]['ex'])): y=y+s.hear(w,sig*c['r'][m]*.053*scale['ex'],c['t0'],of,beam=.75,back=True)
        y=y+s.hear(w,c['inn']*.066*scale['inn'],c['t0'],OFF[w]['inn'],beam=.5,back=False)+s.hear(w,c['blk']*.066*scale['blk'],c['t0'],OFF[w]['blk'],beam=.0); o[w]=y
    return s,o
if __name__=='__main__':
    import pickle; S=cars(); t=time.time(); R={}
    for i in list(range(1,13))+[14,16,17]:
        s,o=shot_engines(i,S); R[i]=(s.a,s.n,o); print('S%02d'%i,{w:'%.0f dB (max %.0f)'%(94+db(rms(y)),94+db(np.abs(y).max())) for w,y in o.items()},'%.0fs'%(time.time()-t),flush=True)
    pickle.dump(R,open('eng_shots.pkl','wb'))
