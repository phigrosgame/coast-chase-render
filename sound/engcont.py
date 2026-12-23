# both engines as two unbroken sounds. A change of picture never touches them: only distance, side and direction move, and they glide
from scene import *; from kit import *; from var import eqcurve,appl; from ana import third; from gran import grain_engine
CTL=1000
T_RED={78:-24,99:-18,125:-17,157:-17,198:-15,250:-15,314:-14,396:-11,500:-10,629:-8,793:-8,1000:-9,1259:-11,1587:-11,2000:-13,2519:-15,3174:-18,4000:-21.5,5039:-24,6349:-27,8000:-30,10079:-34,16000:-44}
T_BLK={49:-22,78:-15,99:-13,125:-13,157:-12,198:-11,250:-11,314:-10,396:-9,500:-9,629:-9,793:-10,1000:-11,1259:-13,1587:-14,2000:-16,2519:-19,3174:-22,4000:-25.5,5039:-30,6349:-34,8000:-38,16000:-52}
EQ={}
def engine(k,drive=1.25):                           # one car's voice, as it comes out of the simulation; the same filter for all its scenes
    z=np.load('eng_%s.npz'%k); s=lambda c:np.asarray(z[c],f32); n=len(s('ex0_p')); up=lambda a:np.interp(np.arange(n),np.arange(len(a))*48,a); rpm=up(z['rpm']); thr=up(z['thr']); red=k.startswith('red'); r=(1.,.55) if red else (1.,.8); y=0
    for b in(0,1): p=s('ex%d_p'%b); lim_=4200.; q=np.sign(p)*np.minimum(np.abs(p),lim_+(np.abs(p)-lim_)*.18); y=y+(q+jet(s('ex%d_u'%b),70+b+len(k),62. if red else 70.))*r[b]
    y=y+(s('in0_p')+s('in1_p')*.6)*.25; ref=950. if red else 1250.; y=np.tanh(y/ref/drive*.8)*drive/.8                 # pipes, air and microphone are not linear when it is this loud
    if not red and k=='black': g=grain_engine('765lt',rpm*1.18,np.clip(thr*1.1-.08,0,1),9); a=np.sqrt(np.convolve(y*y,np.ones(4800)/4800,'same')); y=y+g/g.std()*a*.26
    c='red' if red else 'black'
    if c not in EQ:
        w=y[int(1.*SR):int(29*SR)]; EQ[c]=[eqcurve(w,T_RED if red else T_BLK,1.)]
        for _ in range(2): w=appl(w,*EQ[c][-1]); EQ[c].append(eqcurve(w,T_RED if red else T_BLK,.8))
        w=appl(w,*EQ[c][-1]); EQ[c].append(1./w.std())
    for e in EQ[c][:-1]: y=appl(y,*e)
    if k in('red','black'):
        lt=np.interp(np.arange(n),np.arange(len(z['thr']))*48,np.convolve(np.pad(np.asarray(z['thr'],float),(20,0)),np.ones(21)/21,'full')[20:20+len(z['thr'])]); cl=np.clip(1-lt,0,1).astype(f32); y=y*10**(-(5.5 if red else 4.5)*cl/20); y=y*(1-.55*cl)+bp(y.astype(f32),None,1500,1)*(.62*cl)
    y=(y*EQ[c][-1]).astype(f32); y=np.tanh(y*.55)/.55; q=np.clip(np.arange(n)/(.05*SR),0,1); return y*q,float(z['t0']),rpm,thr
def paths(w,shots,t0,t1,pre=.06,post=.26):          # distance, view from behind or front, side: along the film, gliding across the cuts
    n=int((t1-t0)*CTL)+2; t=t0+np.arange(n)/CTL; r=np.zeros(n);c=np.zeros(n);p=np.zeros(n); have=np.zeros(n,bool); cut=[]
    for i in shots:
        s=Shot(i,0.,0.)
        P,f=s.car[w]; d=s.M-P; q=np.linalg.norm(d,axis=1); tt=(s.a+s.g)/SR; m=(t>=F0[i-1]/24.)&(t<F0[i]/24.); r[m]=np.interp(t[m],tt,q); c[m]=np.interp(t[m],tt,-(d*f).sum(1)/np.maximum(q,.3)); p[m]=np.interp(t[m],tt,-(d*s.R).sum(1)/np.maximum(q,.5)); have|=m; cut.append(F0[i-1]/24.)
    k=np.flatnonzero(have); r[:k[0]]=r[k[0]]; c[:k[0]]=c[k[0]]; p[:k[0]]=p[k[0]]; r[k[-1]+1:]=r[k[-1]]; c[k[-1]+1:]=c[k[-1]]; p[k[-1]+1:]=p[k[-1]]; return t,r,c,p,cut[1:]
LONG={4.583:.85,16.25:.62,24.583:.90}                # where the new angle is much further away, the old sound runs on longer
def glide(t,y,cut,pre=.05,post=.30):                # at every cut the old value flows into the new one
    y=y.copy()
    for q in cut:
        po=max([post]+[v for k,v in LONG.items() if abs(k-q)<.03]); i=int(round((q-t[0])*CTL)); d=y[min(i+1,len(y)-1)]-y[max(i-1,0)]; a,b=q-pre,q+po; u=np.clip((t-a)/(b-a),0,1); S=u*u*(3-2*u); y=y+np.where(t<q,d*S,-d*(1-S))
    return y
def voice(k,w,shots,t0,t1,alpha,far=22.,near=3.8,pw=.56,extra=None,trim={}):
    y,ts,rpm,thr=engine(k); t,r,c,p,cut=paths(w,shots,t0,t1)
    if extra is not None: r=extra(t,r)
    lr=np.log(np.clip(r,near,None)); hi=np.log(far); lim_=np.zeros(len(t),bool); st=np.searchsorted(np.array([F0[i-1]/24. for i in shots]),t,side='right')-1; sh=np.array(shots)[np.clip(st,0,len(shots)-1)]; lr=np.where((sh>1)&(sh<13),np.minimum(lr,hi),lr); lr=glide(t,lr,cut); c=glide(t,c,cut); p=glide(t,p,cut)
    v=np.gradient(r)*CTL; al=np.array([alpha.get(int(q),0.) for q in sh]); v=np.clip(v,-60,60)*al; kk=np.hanning(141); kk/=kk.sum(); v=np.convolve(np.pad(v,70,'edge'),kk,'valid'); D=np.cumsum(v)/CTL/C0+(r[0]/C0*(alpha.get(shots[0],0.)>0)); 
    if shots[0]==1:                                  # after the pass the delay goes back to nothing, too slowly to be heard
        e=F0[1]/24.; i=int(e*CTL); D=np.where(t<e,D,D-D[i]*np.clip((t-e)/1.6,0,1)) 
    n=int((t1-t0)*SR); x=np.arange(n)/SR; up=lambda q:np.interp(x,np.arange(len(t))/CTL,q); pos=(x+t0-up(D)-ts)*SR; ok=(pos>2)&(pos<len(y)-4)
    b=[y,bp(y,None,3000,1),bp(y,None,1100,1)]; am=1.; dull=np.clip(.55*(1-c)*.5+np.clip((np.exp(lr)-14)/70,0,1)*1.5,0,1.7); w1=1-np.abs(np.clip(dull,0,2)-1); w0=np.clip(1-dull,0,1); w2=np.clip(dull-1,0,1); z=cub(b[0],pos)*up(w0)+cub(b[1],pos)*up(np.clip(w1,0,1))+(cub(b[2],pos)*up(w2) if w2.max()>0 else 0); z=np.where(ok,z,0)
    rr=np.exp(lr); g=(np.minimum(rr,22.)/7.)**-pw*(np.maximum(rr,22.)/22.)**-(.80 if shots[0]==1 else pw)*(.80+.20*c)
    if shots[0]==1: ad=np.where(sh==1,.42*np.log(22./np.clip(r,5.,22.)),0.)+np.array([trim.get(int(q),0.) for q in sh])/8.686; g=g*np.exp(glide(t,ad,cut))      # they come at the camera out of the distance: the first pass grows without end
    far_=np.clip((np.exp(lr)-25)/80,0,1); z=z*up(g)*(1+up(far_)*np.clip(.42*wander(n,.16,77+len(k))+.25*wander(n,.05,78+len(k)),-.8,1.2)); z=wake(z,91,.30,3.,22.)[0]*up(far_)+z*(1-up(far_)); z=z.astype(f32); pn=up(np.clip(p*.62,-.8,.8)); o=np.stack([z*np.cos((pn+1)*np.pi/4),z*np.sin((pn+1)*np.pi/4)])*1.414
    if len(shots)>3:
        r1=up(np.clip(rr,4,60)); hs=.42 if k.startswith('red') else .55; ta=2*hs*1.25/(r1*C0)*(1+.30*wander(n,.42,177+len(k))+.10*wander(n,.09,178+len(k))); q=bp(z,None,3800,1); z=(z+.50*cub(q,np.clip(np.arange(n)-ta*SR,2,n-4)))/1.12
        z=z*10**((.85*wander(n,.115,181+len(k))+.7*wander(n,.045,182+len(k))+.8*wander(n,.8,183+len(k)))*(1-.8*up(far_))/20); z=z.astype(f32); o=np.stack([z*np.cos((pn+1)*np.pi/4),z*np.sin((pn+1)*np.pi/4)])*1.414
    H=ir(.85,17,160,4200,((.031,1.2),(.052,.9),(.083,.7),(.127,.5)),.022,6.5); wet=conv(z[None],H); wg=up(.075+.16*np.clip((np.exp(lr)-10)/90,0,1)); return (o+wet*wg*1.0).astype(f32),dict(t=t,r=r,g=g,lr=lr,c=c,p=p,z=z)
def bed(t0,t1,info,seed,lv=.18,whoosh=True,horn=1.,hiss=.18):                    # road and wind, one unbroken noise that follows the same distance
    n=int((t1-t0)*SR); x=np.arange(n)/SR; g=np.interp(x,np.arange(len(info['t']))/CTL,info['g']); o=[]
    for c in(0,1): z=noise(n,seed+c,'pink'); q=bp(z,650,1500,1)*1.15+bp(z,820,1180,2)*horn+bp(z,80,330,1)*(1+.5*wander(n,.05,seed+c+5))*.85+bp(noise(n,seed+c+9,'pink'),1800,6500,1)*hiss*(1+.3*wander(n,.04,seed+c+7)); o.append(q/q.std()*np.clip(1+.22*wander(n,.17,seed+c+3),.3,2))
    o=np.stack(o); r=np.random.default_rng(seed); u=t0+5.3                              # poles, rocks and rail ends rushing past, never in step
    while whoosh and u<t1-1.2:
        m=int(r.uniform(.11,.24)*SR); i=int((u-t0)*SR); lo=r.uniform(180,520); w=np.stack([bp(noise(m,int(u*997)+c,'pink'),lo,lo*r.uniform(5,9),1) for c in(0,1)])*np.hanning(m)**1.4*r.uniform(1.1,3.); p=r.choice([-1,1])*r.uniform(.2,.7); o[0,i:i+m]+=w[0]*np.sqrt(.5*(1-p)); o[1,i:i+m]+=w[1]*np.sqrt(.5*(1+p)); u+=r.uniform(.45,1.9)
    return (o*g**.7*lv).astype(f32)
def put_at(bus,y,t0,fi=.03,fo=.03):
    y=y.copy(); n=y.shape[1]; a=int(t0*SR); i=int(fi*SR); j=int(fo*SR); y[:,:i]*=np.linspace(0,1,i); y[:,-j:]*=np.linspace(1,0,j); m=min(n,bus.shape[1]-a); bus[:,a:a+m]+=y[:,:m]
def build_eng():
    e=np.zeros((2,N),f32); ro=np.zeros((2,N),f32); S=list(range(1,13)); al={1:1.,12:.5}
    h,ih=voice('red','H',S,0.,31.75,al,trim={3:1.5,6:-3.,10:-2.,11:-.5}); r_,ir_=voice('black','R',S,0.,31.75,al,near=2.8,trim={2:-1.5,6:6.,7:1.5,10:-3.,11:-.5}); r_*=10**(-6.5/20); put_at(e,h+r_,0.,.02,.50); put_at(ro,bed(0.,31.75,ih,501,.26),0.,.5,.50)
    # the wreck's engine, off its wheels, for a moment
    b,_=voice('black2','R',[14],35.83,38.4,{},far=60.); put_at(e,b*10**(-13/20),35.83,.25,.3)
    ex=lambda t,r:np.where(t>F0[17]/24.,r[min(int((F0[17]/24.-t[0])*CTL)-2,len(r)-1)]+np.clip(t-F0[17]/24.,0,None)*15.5,r)
    g,ig=voice('red2','H',[16,17],43.35,57.2,{},far=400.,pw=.42,extra=ex); g=np.stack([shelf(bp(q-.62*bp(q,135,270,1),70,None),320,4.) for q in g]).astype(f32); put_at(e,g*10**(3./20),43.35,.75,2.2); v_=np.interp(np.arange(int(13.4*SR))/SR+43.75,[43.75,46.6,47.6,48.2,52.8,57.2],[.0,.0,.0,.55,1.,1.05]); w_=bed(43.75,57.15,ig,601,.11,False,.25,.45)[:, :len(v_)]; m=min(w_.shape[1],len(v_)); put_at(ro,(w_[:,:m]*v_[:m]**1.6).astype(f32),43.75,.3,2.2); return e,ro,dict(red=ih,black=ir_,red2=ig)
if __name__=='__main__':
    e,ro,info=build_eng(); np.savez('engcont.npz',eng=e,road=ro); from mixdown import lufs,ST
    print('shot   engines  road'); 
    for i in range(17): a,b=int(ST[i]/24*SR),int(ST[i+1]/24*SR); print('S%02d  %6.1f %6.1f'%(i+1,max(lufs(e[:,a:b]),-70),max(lufs(ro[:,a:b]),-70)))
