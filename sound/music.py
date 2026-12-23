# the score: 144 beats a minute, one beat = 10 frames, D minor. Orchestra from samples, a synthetic pulse underneath
from lib import *; from scipy.signal import lfilter
BPM=144.; B=60/BPM; LEN=1270/24+7; N=int(LEN*SR); R=np.random.default_rng(4)
S='Strings/'; Br='Brass/'
I=dict(vc=Inst(V+S+'Cello Section/spic',shift=12),va=Inst(V+S+'Viola Section/spic',shift=12),vn=Inst(V+S+'Violin Section/Spic',shift=12),cb=Inst(V+S+'Solo Contrabass/Spic',shift=12),vcL=Inst(V+S+'Cello Section/susvib',shift=12),vaL=Inst(V+S+'Viola Section/susvib',shift=12),vnL=Inst(V+S+'Violin Section/susVib',shift=12),cbL=Inst(V+S+'Solo Contrabass/SusVib',shift=12),vcT=Inst(V+S+'Cello Section/trem',shift=12),vaT=Inst(V+S+'Viola Section/trem',shift=12),vnT=Inst(V+S+'Violin Section/Trem',shift=12),hn=Inst(V+Br+'F Horn/sus',shift=12),hnS=Inst(V+Br+'F Horn/stac',shift=12),tb=Inst(V+Br+'Tenor Trombone/stac',shift=12),tbL=Inst(V+Br+'Tenor Trombone/sus',shift=12),tp=Inst(V+Br+'Trumpet/stac',shift=12),tpL=Inst(V+Br+'Trumpet/sus',shift=12),tu=Inst(V+Br+'Tuba/stac',shift=12),tuL=Inst(V+Br+'Tuba/sus',shift=12))
# even out how loud the instruments were recorded
LV={}
for k,i in I.items():
    ks=sorted(i.z); m=ks[len(ks)//2]; x=i.note(m,.9,1.2 if k[-1] in'LT' or k=='hn' else None); LV[k]=.16/np.sqrt((x[:,:int(.35*SR)]**2).mean()+1e-9)*(.5 if k[-1] in'LT' or k=='hn' else 1.)
PAN=dict(vc=.32,va=.15,vn=-.38,cb=.45,vcL=.32,vaL=.12,vnL=-.38,cbL=.4,vcT=.3,vaT=.1,vnT=-.35,hn=-.22,hnS=-.22,tb=.28,tbL=.28,tp=.12,tpL=.12,tu=.2,tuL=.2)
T=dict(st=Track(LEN),br=Track(LEN),dr=Track(LEN),sy=Track(LEN),so=Track(LEN))
def n_(k,beat,m,vel=.8,dur=None,g=1.,rel=.12,att=0.,bus=None):
    x=I[k].note(m,min(max(vel,.05),.99),None if dur is None else dur*B,rel,att); T[bus or('br' if k[:2] in('hn','tb','tp','tu') else 'st')].add(x,beat*B+R.normal(0,.0035),LV[k]*g,PAN[k])
def ch(k,beat,ms,vel=.8,dur=None,g=1.,**q):
    for m in ms: n_(k,beat,m,vel,dur,g/len(ms)**.5,**q)
P_=C_+'Membranophones/Struck Membranophones/'; D_=C_+'Idiophones/Struck Idiophones/'
def fs(d,pat): r=sorted(f for f in glob.glob(glob.escape(d)+'/*.wav') if re.search(pat,f)); assert r,(d,pat); return r
KIT=dict(bd=fs(P_+'Bass Drum 1','v7|v5'),bdH=fs(P_+'Bass Drum 2','hit_ff|hit_f'),tom=fs(P_+'Tom 1','v4')+fs(P_+'Tom 1','v2'),fr=fs(P_+'Frame Drum','(f|v[34])')[:6],sn=fs(P_+'Snare Drum, Rope Tension','(f|v[34])')[:6],cy=fs(D_+'Clash Cymbals 1','')[:3],sus=fs(D_+'Suspended Cymbal 1','cresc_2s'),susL=fs(D_+'Suspended Cymbal 1','cresc_4s'),susS=fs(D_+'Suspended Cymbal 1','cresc_1.5s'),gong=fs(D_+'Gong 1','gong_fff'),anv=fs(D_+'Anvil','')[-3:],brk=fs(D_+'Brake Drum','')[-4:])
_rr={}
def d_(k,beat,g=.8,r=1.,pan=0.,lo=None,hi=None,cut=None,end=False):
    j=_rr.get(k,0); _rr[k]=j+1; x=load(KIT[k][j%len(KIT[k])],2); a=np.abs(x).max(0); x=x[:,max(int(np.argmax(a>a.max()*.05))-60,0):] if not end else x; x=np.stack([rate(c,r) for c in x]) if r!=1 else x; x=x/(np.abs(x).max()+1e-9)
    if lo or hi: x=np.stack([bp(c,lo,hi) for c in x])
    if cut: m=int(cut*SR); x=fade(x[:,:m],.0,.06)
    t=beat*B+R.normal(0,.0025) if not end else beat*B-np.argmax(np.abs(x).max(0))/SR
    T['dr'].add(x,t,g*.5,pan)
def big(beat,g=1.): d_('bd',beat,g*1.0,.82); d_('bdH',beat,g*.8,.62); d_('tom',beat,g*.55,.55,-.2); d_('fr',beat,g*.4,.6,.25); m=int(.55*SR); t=np.arange(m)/SR; T['sy'].add(soft(np.sin(np.cumsum(38+40*np.exp(-t*26))/SR*2*np.pi)*np.exp(-t*7.5)*1.6,1.)*.34*g,beat*B)
def saw(f,n,ph=0.,k=26): t=np.arange(n)/SR; y=np.zeros(n,f32); m=min(k,int(9000/f)); 
def tone(f,n,det=(0,.35,-.4)):                    # stacked, slightly detuned saws without aliasing
    t=np.arange(n)/SR; y=np.zeros(n)
    for d in det:
        f_=f*2**(d*.12/12*1.0); p=R.random()
        ph=(t*f_+p)%1; dt=f_/SR; w=2*ph-1; a=ph<dt; q=ph[a]/dt; w[a]-=q+q-q*q-1; b=ph>1-dt; q=(ph[b]-1)/dt; w[b]-=q*q+q+q+1; y+=w
    return (y/len(det)).astype(f32)
def pulse(b0,b1,notes,g,cut0,cut1,step=.25,acc=(1,.55,.75,.55)):          # the engine of the score
    k=0; b=b0
    while b<b1-1e-6:
        m=notes(b); n=int(step*B*SR*1.0); f=440*2**((m-69)/12); x=tone(f,n)+.5*tone(f/2,n,(0,)); q=(b-b0)/(b1-b0); fc=cut0*(cut1/cut0)**q*acc[k%4]**1.2; t=np.arange(n)/SR; lo=bp(x,None,fc*.8); hi=bp(x,None,min(fc*3.2,15000)); y=lo+(hi-lo)*np.exp(-t*24); y*=np.exp(-t*7)*np.clip(t/.002,0,1)*np.clip((n/SR-t)/.006,0,1)*acc[k%4]; T['sy'].add(soft(y*1.8,1.)*g,b*B,1.,(.22 if k%2 else -.22)*.6); b+=step; k+=1
# ---------------------------------------------------------------- before the chase: a low D, something coming
n=int(12.2*B*SR); t=np.arange(n)/SR; x=np.stack([bp(tone(36.7,n,(0,.5,-.6)),None,95+c*6)+.5*bp(tone(73.4,n,(0,.6)),None,170) for c in(0,1)]); T['sy'].add(x*np.interp(t,[0,2.2,4.45,4.62,5.0],[0,.55,1.,.0,0])*.30,0.)
ch('vcT',2,(38,45),.25,8.8,.50,att=1.6,rel=.1); ch('cbL',3,(26,),.3,7.9,.55,att=1.4,rel=.1); ch('vnT',6,(69,74),.35,4.95,.34,att=1.8,rel=.06); ch('vaT',7,(62,65),.35,3.95,.40,att=1.3,rel=.06); d_('susL',11,.55,1.,0.,end=True); d_('bdH',5,.30,.7); d_('bdH',8,.42,.7)
for i,b in enumerate(np.arange(9,11,.25)): d_('tom',b,.10+.045*i,.62,-.1+.05*i)
# ---------------------------------------------------------------- the chase, beats 11 to 75: written to the cuts, a new idea with every shot
def run(k,b0,notes,vel=.8,g=.6,step=.25,acc=(1,.55,.72,.55),swell=(1.,1.)):       # a line of short notes; None is a rest
    m=len(notes)
    for i,q in enumerate(notes):
        if q is None: continue
        v=vel*acc[i%len(acc)]*(swell[0]+(swell[1]-swell[0])*i/m); n_(k,b0+i*step,q,v,None,g*(.35+.65*v))
def drums(pat,b0,step=.25):                          # {drum: string}; 0-9 loudness, . rest
    for k,(st,r,pan,g) in pat.items():
        for i,c in enumerate(st):
            if c!='.': d_(k,b0+i*step,int(c)/9*g,r*(1+.012*((i*7)%5-2)),pan)
D,Eb,E_,F,Fs,G_,A_,Bb,B_,C5=38,39,40,41,42,43,45,46,47,48
# 11-17  the cars burst past: long-short figure of three and two, low strings and skins only
big(11,1.); d_('cy',11,.30,1.,.2); ch('tb',11,(38,45,50),.95,None,.6)
for b,m in((11,26),(12.5,26),(14,26),(15,29),(16,28)): n_('tu',b,m+12,.75,None,.55); n_('cb',b,m,.9,None,.8)
run('vc',11,[D,None,D,None,D,F,D,None,D,None,A_,None, D,None,D,None,Eb,None,F,None,E_,None,C5-12,None],.9,.85); run('va',14,[None,None,62,None,None,None,65,None,None,None,69,None],.55,.4)
drums(dict(bd=('8.....7...6.7...8...6.7.',.88,0.,.8),fr=('............5.......6.5.',.72,.15,.5)),11)
# 17-25  close on the red car: the violas run, never the same turn twice; horns call
run('va',17,[62,65,69,65,62,70,69,65, 64,65,62,65,69,74,72,69, 70,65,62,65,70,74,77,74, 72,67,64,67,72,76,74,72],.8,.55,acc=(1,.5,.66,.5,.85,.5,.6,.5),swell=(.75,1.)); run('vc',17,[D,None,None,D,None,None,D,None,D,None,None,D,None,D,None,None, Bb-12,None,None,Bb-12,None,None,Bb-12,None,C5-12,None,C5-12,None,None,C5-12,None,E_],.9,.8)
for b,m in((17,26),(19,26),(21,34),(23,36)): n_('cbL',b,m,.7,1.9,.5,.2,.05)
for b,m,d in((19.5,62,.45),(20,65,.45),(20.5,69,1.4),(22.5,70,.7),(23.25,69,.45),(23.75,67,1.2)): n_('hn',b,m,.85,d,.8,.18,.02); n_('hn',b,m-12,.8,d,.45,.18,.02)
drums(dict(bd=('8..6..7.8..6.7..8..6..7.8.7.8.78',.88,0.,.8),tom=('..3...4..3....5...3...4..5..5656',.68,-.3,.5),sn=('....4.......5.......4.......5.45',.78,-.1,.34)),17); d_('sus',25,.32,1.06,-.1,end=True)
# 25-29  the wheels: everything drops away but a pulse
pulse(25,29,lambda b:26 if b<28 else 27,.24,260,700); n_('cbL',25,26,.55,3.9,.5,.3,.2); run('va',25,[None,None,62,None,None,None,None,63,None,None,62,None,None,65,None,63],.38,.4); drums(dict(bd=('7..........6....',.8,0.,.8),fr=('......3......4.4',.9,.3,.4)),25)
# 29-34  the black car: low brass, five beats, a half-step that grinds
for b,c,d in((29,(26,38,45),1.2),(30.5,(27,39,46),1.2),(32,(26,38,45),.8),(33,(31,43,46),.45),(33.5,(33,45,49),.45)): ch('tbL',b,c[1:],.95,d,.85,rel=.15,att=.01); n_('tuL',b,c[0]+12,.95,d,.8,.15,.01); d_('bd',b,.85,.8); d_('bdH',b,.7,.7); d_('fr',b,.4,.6,.2)
ch('vcT',29,(38,45),.6,1.45,.6); ch('vcT',30.5,(39,46),.65,1.45,.6); ch('vcT',32,(38,45),.7,.95,.6); ch('vcT',33,(43,49),.8,.95,.65); drums(dict(tom=('......2.3.....3.4.45',.6,-.3,.55)),29)
# 34-39  on its bonnet: the bottom climbs a half-step with every beat
for i,m in enumerate((38,39,40,41,42)): run('vc',34+i,[m,None,m+12,m],.75+.05*i,.8); run('va',34+i,[None,m+19,m+24,None] if i<2 else [m+24,m+19,m+24,m+27],.6+.08*i,.5); n_('cbL',34+i,m-12 if m-12>=26 else m,.7+.05*i,.95,.5,.1,.02)
ch('vnT',34,(74,77),.35,2.4,.34); ch('vnT',36.5,(76,79),.5,2.45,.4); drums(dict(sn=('1...1.2.2.2.3.343456',.95,.1,.38),bd=('6...6...6...7...7.7.',.88,0.,.75)),34); d_('sus',39,.40,.92,.1,end=True)
# 39-45  the blow at 42: a run into it, a hole, then only a heart until he has the car again
big(39,.9); run('va',39,[62,65,69,74,72,69,65,62,64,67],.95,.62); run('vn',39,[74,None,77,None,81,None,77,None,76,79],.9,.42); run('vc',39,[D,D,None,D,F,F,None,F,A_,A_],1.,.9); ch('tb',39,(38,45,50),1.,None,.6); ch('tb',40,(41,48,53),1.,None,.6); ch('tb',41,(45,49,52),1.,None,.65); drums(dict(bd=('8..78..788',.88,0.,.8),tom=('..5..56567',.7,-.3,.55)),39)
for b,g in((42.75,.40),(43.5,.55),(44.25,.6)): d_('bdH',b,g,.55); 
ch('cbL',42.5,(27,),.5,2.4,.5,att=.5,rel=.2); ch('vcT',43,(39,45),.35,1.95,.42,att=.7); run('va',44,[63,64,65,68],.7,.5,swell=(.6,1.2))
# 45-53  door to door: phrases of three beats that end on the blows (48, 51)
for b0,rt,up in((45,38,(62,69,65,74,69,65)),(48,34,(62,70,65,74,70,65)),(51,33,(61,69,64,73))):
    n=6 if b0<51 else 4; run('vc',b0+.5*(b0>45),([rt,rt+12,rt+7]*8)[:2*n],.9,.8,acc=(1,.6,.7)); run('vn',b0+.5*(b0>45),[x for u in up for x in(u,None)][:2*n],.75,.42); n_('cbL',b0+.3*(b0>45),rt-12 if rt>37 else rt,.8,2.5 if b0<51 else 1.7,.55,.1,.03)
for b,m,d in((45,65,2.3),(48.5,62,1.2),(49.75,64,.95),(51.5,69,1.4)): n_('hn',b,m,.95,d,1.0,.16,.02); n_('hn',b,m-12,.9,d,.6,.16,.02); n_('tpL',b,m,.6,d,.22,.16,.03)
drums(dict(bd=('8..8..6.7.7.....8..8..6.7.7.....',.88,0.,.8)),45); drums(dict(brk=('....5.....5.........5.....5.....',.9,.4,.22),tom=('.3.3.4.4.565....3.3.4.4.565.....',.68,-.4,.5)),45)
# 53-59  steel on steel: no rhythm, a cluster that climbs
for i,(m1,m2) in enumerate(((68,69),(70,71),(71,73),(73,74),(74,76),(76,77))): ch('vnT',53+i,(m1+6,m2+6),.45+.08*i,1.04,.42,rel=.05); ch('vaT',53+i,(m1-7,m2-7),.45+.07*i,1.04,.42,rel=.05)
n_('tuL',53.5,27+12,.85,2.4,.6,.2,.5); n_('tbL',53.5,39,.85,2.4,.5,.2,.5); n_('tuL',56.2,28+12,.95,2.5,.7,.1,.5); n_('tbL',56.2,40,.95,2.5,.6,.1,.5); n_('cbL',53.5,27,.7,5.2,.5,.2,.3)
for b,g in((53.75,.6),(54.5,.35),(55.75,.65),(56.25,.4),(57.,.7),(57.5,.5),(58.,.75),(58.25,.6),(58.5,.75),(58.75,.8)): d_('tom',b,g*.8,.55,-.3); d_('bd',b,g*.7,.9)
d_('sus',59,.5,1.12,0.,end=True)
# 59-66  from the air: the wide tune
big(59,.95); d_('cy',59,.4,1.,.2)
for b,c,bs,d in((59,(50,57,62),38,2),(61,(46,53,62),34,2),(63,(48,55,64),36,1.5),(64.5,(45,52,61),33,1.5)): ch('vaL',b,[x+12 if x<53 else x for x in c],.75,d,.62,rel=.25,att=.05); ch('vcL',b,(bs,bs+7),.8,d,.7,rel=.25,att=.03); n_('cbL',b,bs-12 if bs>37 else bs,.85,d,.7,.2,.03); ch('tbL',b,(bs+12,bs+19),.6,d,.35,rel=.2,att=.05)
for b,m,d in((59,69,1.4),(60.5,65,.45),(61,70,1.4),(62.5,69,.45),(63,67,.95),(64,64,.45),(64.5,69,1.45)): n_('hn',b,m,.95,d,1.05,.2,.02); n_('vnL',b,m+12,.9,d,.62,.2,.03); n_('hn',b,m-12,.9,d,.6,.2,.02)
drums(dict(bd=('9.......7..6....9.......7...',.82,0.,.85),fr=('........6...............6.67',.66,.2,.5),tom=('......................4.5678',.66,-.3,.55)),59)
# 66-72  the road works: the first figure again, twice as thick, the harmony turning with every beat
for i,(rt,q) in enumerate(((38,(0,3,7)),(34,(0,4,7)),(31,(0,3,7)),(39,(0,4,7)),(33,(0,4,7)),(37,(0,3,6)))):
    b=66+i; t0,t1,t2=[rt+12+x+(12 if rt<36 else 0) for x in q]; run('va',b,([t0+12,t1+12,t2+12,t1+12],[t2+12,t1+12,t0+12,t2+12],[t0+12,t0+24,t2+12,t1+12])[i%3],.92,.60); run('vn',b,([t0+24,None,t2+24,t1+24],[t2+24,t0+24,None,t1+24])[i%2],.8,.40); run('vc',b,([rt+12,rt+12,None,rt+12],[rt+12,None,rt+19,rt+12])[i%2] if rt<36 else ([rt,rt,None,rt],[rt,None,rt+7,rt])[i%2],1.,.9); n_('cb',b,rt if rt<38 else rt-12,.95,None,.7); ch('tb',b,(rt if rt>=38 else rt+12,rt+7 if rt+7>=40 else rt+19),.95,None,.5); n_('tu',b,rt+12 if rt<34 else rt,.9,None,.6)
    if i in(1,3,5): ch('tp',b+.5,(t0+12,t2+12),.85,None,.30); ch('hnS',b+.5,(t0,t2),.9,None,.4)
drums(dict(bd=('8.7.8..78.7.8.788.788787',.88,0.,.8),sn=('....5..2....5.32....5355',.8,-.1,.36),tom=('.3.4.45..3.4.455.4545666',.68,-.4,.5)),66)
# 72-75  the barrier: straight up the scale
run('vn',72,[69,70,72,74,76,77,79,81,82,84,86,88],1.,.55,acc=(1,.8,.9,.8),swell=(.75,1.05)); run('va',72,[57,58,60,62,64,65,67,69,70,72,74,76],1.,.6,acc=(1,.8,.9,.8),swell=(.75,1.05)); run('vc',72,[45,46,48,50,52,53,55,57,58,60,61,64],1.,.7,acc=(1,.8,.9,.8),swell=(.75,1.05)); n_('tuL',72,33+12,.95,2.9,.6,.05,.4); ch('tbL',72,(45,49,52),.95,2.9,.55,rel=.05,att=.6); ch('tpL',73,(69,73),.8,1.9,.32,rel=.05,att=.5)
for i,b in enumerate(np.arange(72,75,.125)): d_('sn',b,.05+.0085*i,1.0,.0,lo=200)
for i,b in enumerate(np.arange(73.5,75,.25)): d_('tom',b,.35+.06*i,.55+.04*i,(-1)**i*.3); d_('bd',b,.35+.06*i,.95)
d_('sus',75,.75,.97,0.,end=True)
# beat 75: one last blow, then nothing until the crash
big(75,1.15); ch('tb',75,(33,40,45),1.,None,.95); n_('tu',75,33,1.,None,1.); ch('hnS',75,(57,61),1.,None,.7); ch('tp',75,(69,73),1.,None,.55); ch('vc',75,(45,57),1.,None,1.); ch('vn',75,(69,73,81),1.,None,.7)
# ---------------------------------------------------------------- slow motion (76 to 97): the ground gone
n=int(21.5*B*SR); t=np.arange(n)/SR; x=np.stack([bp(tone(36.7*2**(-1/12),n,(0,.7,-.8)),None,70+c*5) for c in(0,1)]); T['sy'].add(x*np.interp(t,[0,.8,6.,8.7,8.9],[0,.8,.7,1.,0])*.26,76*B)
ch('vcT',76.6,(37,38,44),.3,20.2,.55,att=1.5,rel=.05); ch('vaT',79,(50,51,56),.35,17.8,.42,att=2.0,rel=.05); ch('vnT',83,(74,75,81),.4,13.8,.36,att=2.8,rel=.05); ch('cbL',76.6,(25,),.4,10,.6,att=.8,rel=.3); ch('cbL',86.6,(26,),.4,10.2,.6,att=.5,rel=.05)
for b,m in((78,81),(80.5,80),(83,77),(85.5,76)): n_('vnL',b,m,.35,2.4,.36,.5,.35)
for b,g in((78,.42),(81,.42),(84,.46),(87,.5),(90,.55),(92,.6),(94,.66)): d_('bdH',b,g,.55); d_('bdH',b+.42,g*.55,.55)                                                             # a slow heart
ch('tbL',90,(37,44),.35,6.9,.55,att=1.8,rel=.05); ch('hn',91,(37,44),.4,5.9,.50,att=1.6,rel=.05); ch('vnL',89,(86,87),.45,7.9,.30,att=2.5,rel=.05); d_('susL',97,.95,1.,0.,end=True); 
for i,b in enumerate(np.arange(95,97,.25)): d_('tom',b,.18+.075*i,.6,-.2+.05*i)
# ---------------------------------------------------------------- 97: fire
big(97,1.35); d_('gong',97,.85,.8,-.1); d_('cy',97,.8,.95,.2); d_('bdH',97.02,1.0,.5)
ch('tbL',97,(38,45,50),.98,7.2,1.15,rel=.8); n_('tuL',97,38,.98,7.2,1.1,.8); n_('tuL',97,26,.98,7.2,.8,.8); ch('hn',97,(57,62,65),.98,7.4,1.15,rel=.8); ch('tpL',97,(65,69,74),.95,5.2,.60,rel=.9); ch('vnL',97,(74,77,81,86),.95,7.5,.95,rel=.8); ch('vaL',97,(57,62,65),.95,7.5,.8,rel=.8); ch('vcL',97,(38,45,50),.95,7.5,.95,rel=.8); n_('cbL',97,26,.95,7.5,1.,.8)
for b,g in((99.5,.55),(101,.7),(102.5,.55),(103.5,.45)): big(b,g)
# ---------------------------------------------------------------- 105 to the end: he is alive; home, into the morning
def pad(b,d,bs,mid,top,v=.55,g=1.): n_('cbL',b,bs-12 if bs-12>=26 else bs,v,d,.62*g,.7,.5); n_('vcL',b,bs,v,d,.60*g,.7,.45); ch('vcL',b,[mid[0]],v,d,.5*g,rel=.7,att=.45); ch('vaL',b,mid[1:],v,d,.62*g,rel=.7,att=.45); ch('vnL',b,top,v,d,.55*g,rel=.8,att=.5)
pad(105,4.6,34,(41,50,53),(62,65),.50,.75); pad(109.5,4.8,36,(43,52,55),(64,67),.52,.8); pad(114,6.4,38,(45,53,57),(65,69),.60,.95); pad(120.2,4.0,34,(41,50,58),(65,70),.62,.95); pad(124,3.6,36,(43,52,55),(64,72),.62,.9); 
n_('cbL',127.3,26,.6,9.2,.70,2.6,.5); ch('vcL',127.3,(38,45),.6,9.2,.75,rel=2.6,att=.5); ch('vaL',127.3,(54,57,62),.55,9.2,.72,rel=2.6,att=.6); ch('vnL',127.3,(66,69,74),.55,9.2,.62,rel=2.8,att=.8)       # the last chord turns to major
for b,m,d,v in((106,57,3,.55),(109.5,60,2.2,.6),(112,62,1.8,.6),(114,65,4,.72),(118.2,64,1.8,.65),(120.2,62,3.6,.7),(124,64,3.0,.7),(127.3,66,7.5,.7)): n_('hn',b,m,v,d,.70,.7,.12)
for b,m,d,v in((114,77,3.6,.5),(118,76,1.9,.5),(120.2,74,3.6,.55),(124,79,3.0,.55),(127.3,78,8.6,.5)): n_('vnL',b,m,v,d,.40,1.4,.35)
def piano(b,m,v,g=.5):
    r=getattr(piano,'z',None)
    if r is None:
        r={}; 
        for f in sorted(glob.glob(glob.escape('/home/claude/chase/snd/dl/VCSL/Chordophones/Zithers/Grand Piano, Steinway B/Sus')+'/*.wav')):
            q=re.findall(r'(?:^|_|\s)([A-G]#?-?\d)(?=_|\s|\.|$)',os.path.basename(f)[:-4])
            if q: r.setdefault(midi(q[0]),[]).append(f)
        piano.z=r
    if not r: return
    k=min(r,key=lambda q:abs(q-m)); x=load(r[k][min(int(v*len(r[k])),len(r[k])-1)],2); x=np.stack([rate(c,2**((m-k)/12)) for c in x]); a=np.abs(x).max(0); x=x[:,max(int(np.argmax(a>a.max()*.03))-80,0):][:,:int(7*SR)]; T['so'].add(fade(x/(np.abs(x).max()+1e-9),.0,.5),b*B,g*v,-.05)
for b,ms in((114,(62,69,77)),(115.5,(74,)),(116.5,(69,)),(118.2,(76,)),(120.2,(58,65,74)),(121.7,(70,)),(122.7,(77,)),(124,(60,67,76)),(125.5,(72,)),(127.3,(50,62,66,74)),(128.8,(69,)),(129.8,(78,)),(131,(81,)),(133,(74,))): 
    for m in ms: piano(b,m,.45)
AU=dict(st=((0,14),(10.7,13),(11,-2),(53,-2),(53.2,3),(59,3),(59.2,-1),(66,-1),(66.2,-3),(75.9,-3),(76.2,9),(96.6,9),(97,1),(104,1),(106,-1),(136,-1)),br=((0,0),(11,3),(39,3),(43,0),(75.9,0),(76.2,13),(96.6,12),(97,2),(104,2),(106,7),(136,7)),dr=((0,2),(10.8,4),(11,8.5),(75.9,8.5),(76.2,3),(96.4,4),(97,5),(106,5),(136,5)),sy=((0,0),(10.9,0),(11,3),(75.9,3),(76.2,1),(97,0),(136,0)),so=((0,0),(136,0)))
bt=np.arange(N)/SR/B; T_={k:v.b*(10**(np.interp(bt,[p[0] for p in AU[k]],[p[1] for p in AU[k]])/20)).astype(f32) for k,v in T.items()}; Hh=ir(2.6,77,120,7000,((.021,.5),(.034,.45),(.049,.4),(.071,.3)),.012,6.2); snd=T_['st']*.55+T_['br']*.62+T_['dr']*.42+T_['so']*.75; rv=conv(np.stack([bp(c,140) for c in snd]),Hh)*.42
mx=T_['st']*.95+T_['br']*1.0+T_['dr']*1.0+T_['sy']*.95+T_['so']*.55+rv
t=np.arange(N)/SR/B; g=np.interp(t,[75.62,75.80,75.98,76.0],[1,0,0,1]); mx*=g        # the silent beat
np.save('st_mus2.npy',mx.astype(f32)); print('music rms by section',[round(float(np.sqrt((mx[:,int(a*B*SR):int(b*B*SR)]**2).mean())),3) for a,b in((0,11),(11,27),(27,39),(39,59),(59,75),(76,97),(97,105),(105,114),(114,127),(127,136))],'peak',round(float(np.abs(mx).max()),2))

db=lambda v:round(20*np.log10(v+1e-9),1); print('tracks rms dB by section'); W=dict(st=.95,br=1.,dr=1.,sy=.95,so=.55)
for k,v in T_.items(): print(k,[db(float(np.sqrt((v[:,int(a*B*SR):int(b*B*SR)]**2).mean()))*W[k]) for a,b in((0,11),(11,27),(27,39),(39,59),(59,75),(76,97),(97,105),(105,114),(114,127),(127,136))])
print('rv',[db(float(np.sqrt((rv[:,int(a*B*SR):int(b*B*SR)]**2).mean()))) for a,b in((0,11),(11,27),(27,39),(39,59),(59,75),(76,97),(97,105),(105,114),(114,127),(127,136))])
