from kit import *; from ana import third
LAM={39:-24,49:-26,62:-26,78:-24,99:-14,125:-12,157:-14,198:-12,250:-13,314:-12,396:-10,500:-9,629:-8,793:-10,1000:-13,1259:-14,1587:-13,2000:-13,2519:-13,3174:-16,4000:-19,5039:-21,6349:-23,8000:-24,10079:-28,12699:-34,16000:-42}
def eqcurve(x,tgt,amt,fmax=16000):                 # third-octave difference to a target, as a gentle fixed filter
    fc,L=third(x); T=np.interp(np.log(fc),np.log(sorted(tgt)),[tgt[k] for k in sorted(tgt)]); g=np.clip((T-L),-14,14)*amt; g=np.convolve(np.pad(g,2,'edge'),[.1,.2,.4,.2,.1],'valid'); return fc,g-g.max()
def appl(x,fc,g): n=x.shape[-1]; f=np.maximum(np.fft.rfftfreq(n,1/SR),15); return np.fft.irfft(np.fft.rfft(x)*10**(np.interp(np.log(f),np.log(fc),g)/20),n).astype(f32)
SEG=((0,2.3),(2.4,5.1),(5.2,7.8),(7.9,9.7),(9.8,12),(12.2,14.6),(14.7,17.4),(18,20),(23,25.9),(28.3,30))
def avg(x):
    from chk3 import tag,G_,Bd,ear
    p=np.mean([tag(x[int(a*SR):int(b*SR)]) for a,b in SEG],0); return ' '.join('%.2f'%p[k] for k in G_)+' | '+' '.join('%.2f'%p[k] for k in Bd)+'  '+ear.top(p,3)
if __name__=='__main__':
    from chk3 import *; from gran import grain_engine
    print('              vehicle car race accel engine | music speech whistle siren water alarm')
    for car,k in(('red','svj'),('black','765lt')):
        S=source(car,95.,31); y=S['ex'][0]+.85*S['ex'][1]; n=len(y); z=np.load('eng_%s.npz'%car); thr=np.interp(np.arange(n),np.arange(len(z['thr']))*48,z['thr']); g=grain_engine(k,S['rpm'][:n],np.clip(thr*1.1-.08,0,1),5); p=np.sqrt(np.convolve(y*y,np.ones(9600)/9600,'same'))+1e-3; y=y/p**.5; y/=y.std(); g/=g.std(); print(car); fc,e=eqcurve(y,LAM,.7); q=appl(y,fc,e); q/=q.std(); ro=noise(n,3,'pink'); ro=bp(ro,650,1500,1)*1.5+bp(ro,90,330,1)*1.1+bp(noise(n,4,'pink'),2300,9000,1)*1.7; ro/=ro.std(); print('eq',{int(a):round(float(b)) for a,b in zip(fc,e)})
        i=S['inn'][:n]; i=i/i.std()
        for nm,x in(('raw',y),('eq',q),('eq+sat',np.tanh(q*.9)),('eq+sat+road-12',np.tanh(q*.9)/.75+ro*.25),('eq+sat+road-6',np.tanh(q*.9)/.75+ro*.5),('eq+sat+road 0',np.tanh(q*.9)/.75+ro),('+gran -8',np.tanh((q+g*.4)*.8)),('+gran -3',np.tanh((q+g*.7)*.7)),('+gran 0',np.tanh((q+g)*.6)),('gran-3+road-6',np.tanh((q+g*.7)*.7)/.75+ro*.5),('+intake',np.tanh((q+i*.4)*.8)),('wake.15',np.tanh(wake(q,3,.15,2.)[0]*.9))): print('  %-16s'%nm,avg(x))
