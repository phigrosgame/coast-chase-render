# scene.pkl + pictures -> one binary scene for ct2. python3 pack.py exportdir out.scene sunbearing sky
import os; os.environ["OPENCV_IO_ENABLE_OPENEXR"]="1"
import numpy as np, cv2, pickle, sys, os, struct
os.environ['OPENCV_IO_ENABLE_OPENEXR']='1'; from glbtex import read; f32=np.float32; HQ='/home/claude/chase/hq/'; BL='/home/claude/chase/bl/'; src,out,sun,skyn=sys.argv[1],sys.argv[2],float(sys.argv[3]),sys.argv[4]
S=pickle.load(open(src+'/scene.pkl','rb')); T=[]; TI={}
def p2(n,mx=4096): k=1; 
def pow2(n,mx): 
    k=int(round(np.log2(n))); return min(2**k,mx)
def add(key,a,lin,mx=4096,size=None):            # a: HxWx3/4 RGB(A) uint8, top row first
    if key in TI: return TI[key]
    if a.ndim==2: a=np.dstack([a]*3)
    if a.shape[2]==3: a=np.dstack([a,np.full(a.shape[:2],255,np.uint8)])
    h,w=size or (pow2(a.shape[0],mx),pow2(a.shape[1],mx)); a=cv2.resize(a,(w,h),interpolation=cv2.INTER_AREA if h*w<=a.shape[0]*a.shape[1] else cv2.INTER_CUBIC)[::-1]; mips=[np.ascontiguousarray(a)]
    while min(mips[-1].shape[:2])>1:
        q=mips[-1]; H,W=max(q.shape[0]//2,1),max(q.shape[1]//2,1); x=q.astype(f32)/255
        if not lin: x[...,:3]=x[...,:3]**2.2
        x=cv2.resize(x,(W,H),interpolation=cv2.INTER_AREA).reshape(H,W,4)
        if not lin: x[...,:3]=np.clip(x[...,:3],0,1)**(1/2.2)
        mips.append(np.uint8(np.clip(x*255+.5,0,255)))
    TI[key]=len(T); T.append((w,h,len(mips),int(lin),np.concatenate([m.reshape(-1,4) for m in mips]))); return TI[key]
def rd(p,flag=1): a=cv2.imread(p,flag); assert a is not None,p; return cv2.cvtColor(a,cv2.COLOR_BGR2RGB) if a.ndim==3 and a.shape[2]==3 else cv2.cvtColor(a,cv2.COLOR_BGRA2RGBA) if a.ndim==3 else a
def exr(p):
    import OpenEXR; c=OpenEXR.File(p).channels(); k=next((k for k in('G','Y','RGB','RGBA') if k in c),list(c)[0]); a=c[k].pixels.astype(f32); return a if a.ndim==2 else a[...,1]
enc=lambda x:np.uint8(np.clip(x*127.5+127.5,0,255)+.5)
# ---- textures made here: noise, beads, ripples, asphalt with relief
r=np.random.default_rng(8)
def tile(n,cells,octs,fall,seed):
    r=np.random.default_rng(seed); a=np.zeros((n,n),f32); w=1.; t=0
    for o in range(octs):
        c=cells*2**o; g=r.random((c,c),f32); g=np.pad(g,3,mode='wrap'); k=n//c; b=cv2.resize(g,((c+6)*k,(c+6)*k),interpolation=cv2.INTER_CUBIC)[3*k:3*k+n,3*k:3*k+n]; a+=w*b; t+=w; w*=fall
    a/=t; return (a-a.mean())/a.std()
nz=np.dstack([np.clip(.5+.135*tile(1024,16,5,.55,s),0,1) for s in(1,2,3)]); tN=add('noise',np.uint8(nz*255),True)
h=cv2.imread(BL+'beads.png',-1).astype(f32)/65535; n=h.shape[0]; d=.22/n; gx=(np.roll(h,-1,1)-np.roll(h,1,1))/(2*d)*.0010; gy=-(np.roll(h,-1,0)-np.roll(h,1,0))/(2*d)*.0010; tB=add('beads',np.dstack([enc(gx),enc(gy),np.uint8(h*255)]),True)
w=tile(512,32,3,.62,5); gx=np.roll(w,-1,1)-np.roll(w,1,1); gy=-(np.roll(w,-1,0)-np.roll(w,1,0)); k=.33/gx.std(); tR=add('ripple',np.dstack([enc(gx*k),enc(gy*k),np.full((512,512),128,np.uint8)]),True)
A=HQ+'mat/asphalt_pit_lane_'; dif=rd(A+'diff_4k.jpg'); hh=cv2.imread(A+'disp_4k.png',-1); hh=(hh if hh.ndim==2 else hh[...,0]).astype(f32)/65535; rg=exr(A+'rough_4k.exr'); tA=add('asA',np.dstack([dif,np.uint8(np.clip((hh-.35)/.17,0,1)*255)]),False); d=2.4/4096; gx=(np.roll(hh,-1,1)-np.roll(hh,1,1))/(2*d)*.0125; gy=-(np.roll(hh,-1,0)-np.roll(hh,1,0))/(2*d)*.0125; tAN=add('asN',np.dstack([enc(gx/1.5),enc(gy/1.5),np.uint8(np.clip(rg,0,1)*255)]),True); print('asphalt slope rms',gx.std(),'rough',rg.mean(),'height',np.percentile(hh,[5,50,95]))
def turn(a,*bands):                               # numbers on roof and tail read from behind
    a=a.copy(); h=len(a)
    for x,y in bands: i,j=int(x*h),int(y*h); a[i:j]=a[i:j][::-1,::-1]
    return a
tS=add('side',rd(BL+'side.png',-1),False,size=(1024,4096)); tT=add('top',np.ascontiguousarray(turn(rd(BL+'top.png',-1)[:,::-1],(.44,.595),(.765,.81))),False,size=(4096,2048)); tRA=add('ra',rd(BL+'road_a.png'),True,size=(8192,1024)); tRB=add('rb',rd(BL+'road_b.png'),True,size=(8192,1024)); print('textures',len(T))
# ---- materials
rows=[]
def row(ty=0,base=(1,1,1),rough=.5,metal=0,coat=0,crough=.05,emi=(0,0,0),tb=-1,tn=-1,tm=-1,mtex=0,uvs=1,nstr=1,sat=1,val=1,cut=0,dirt=0,beads=0,liv=0,rmul=1,paint=0,f0=.04,t2=-1,n2=-1,uv2=1,n0=.5,n1=.6,r0=.4,r1=.7,lamp=0,zoff=0):
    a=np.zeros(40,f32); a[0]=ty; a[1:4]=base; a[4:8]=rough,metal,coat,crough; a[8:11]=emi; a[11:27]=tb,tn,tm,mtex,uvs,nstr,sat,val,cut,dirt,beads,liv,rmul,paint,f0,0; a[27:34]=t2,n2,uv2,n0,n1,r0,r1; a[35]=lamp; a[36]=zoff; return a
hz=lambda n,k:add('hz_%s_%s'%(n,k),rd(HQ+'git/hz/%s_%s.png'%(n,k)),k=='nor')
def scan(dirp,nm,res,dark,rough,sat):
    p=HQ+'scan/%s/textures/%s_'%(dirp,nm); return dict(tb=add(nm+'d',rd(p+'diff_%s.jpg'%res),False),tn=add(nm+'n',rd(p+'nor_gl_%s.jpg'%res),True),tm=add(nm+'r',rd(p+'arm_%s.jpg'%res),True),val=dark,rmul=rough,sat=sat)
_g={}
def glb(fn): 
    if fn not in _g: _g[fn]=read(fn)
    return _g[fn]
def gm(fn,mat,dark=1,rmul=1,sat=1,**k):
    M,im=glb(fn); m=M[mat]; o=dict(base=m['bf'][:3],rough=m['rf'],metal=m['mf'],val=dark,rmul=rmul,sat=sat); tag=os.path.basename(fn)
    c=lambda a:(cv2.cvtColor(a,cv2.COLOR_BGR2RGB) if a.ndim==3 and a.shape[2]==3 else cv2.cvtColor(a,cv2.COLOR_BGRA2RGBA) if a.ndim==3 else a)
    mx=1024 if fn.startswith(HQ+'env') else 2048
    if m['base'] is not None: o['tb']=add('%s%d'%(tag,m['base']),c(im[m['base']]),False,mx)
    if m['nor'] is not None: o['tn']=add('%s%d'%(tag,m['nor']),c(im[m['nor']]),True,mx); o['nstr']=m['ns']
    if m['mr'] is not None: o['tm']=add('%s%d'%(tag,m['mr']),c(im[m['mr']]),True,mx); o['mtex']=int(m['mf']>0)
    if m['base'] is None: o['base']=[x*dark for x in o['base']]
    if m['mr'] is None: o['rough']*=rmul; o['rmul']=1
    o.update(k); return o
ST=HQ+'a/strix_gt7_hero.dec.glb'; CC='/home/claude/chase/dl/CarConcept.glb'; E=HQ+'env/'
RED=(.42,.018,.012)
def plate():
    from PIL import Image,ImageDraw,ImageFont; im=Image.new('RGB',(1024,256),(205,205,196)); d=ImageDraw.Draw(im); f=ImageFont.truetype('/usr/share/fonts/opentype/inter/Inter-Black.otf' if os.path.exists('/usr/share/fonts/opentype/inter/Inter-Black.otf') else '/usr/share/fonts/opentype/inter/Inter-BlackItalic.otf',170); d.text((512,128),'NX 0913',font=f,fill=(16,16,18),anchor='mm'); d.rectangle((8,8,1015,247),outline=(20,20,22),width=6); return np.array(im)
def material(k):
    b=k.split('.')[0]
    if b=='asphalt': return row(2)
    if b=='shoulder': return row(5,tb=hz('gravel_road','diff'),tn=hz('gravel_road','nor'),t2=hz('forest_ground_04','diff'),n2=hz('forest_ground_04','nor'),uvs=1/2.,uv2=1/2.6,val=.30,n0=.47,n1=.58,r0=.22,r1=.60)
    if b=='bank': return row(5,tb=hz('aerial_grass_rock','diff'),tn=hz('aerial_grass_rock','nor'),t2=hz('gravel_road','diff'),n2=hz('gravel_road','nor'),uvs=1/4.,uv2=1/3.,val=.40,n0=.50,n1=.62,r0=.45,r1=.85)
    if b=='hill': return row(5,tb=hz('aerial_grass_rock','diff'),tn=hz('aerial_grass_rock','nor'),t2=hz('cliff_side','diff'),n2=hz('cliff_side','nor'),uvs=1/9.,uv2=1/11.,val=.40,n0=.50,n1=.62,r0=.6,r1=.9)
    if b=='coastal_cliff_02': return row(0,**scan(b,b,'2k',.50,.62,.85))
    if b=='coastal_cliff_04': return row(0,**scan(b,b,'2k',.52,.62,.85))
    if b=='coast_rocks_03': return row(0,**scan(b,b,'1k',.55,.6,1))
    if b=='grass_medium_02': return row(0,**scan(b,b,'1k',.62,.7,1))
    if b=='boulder_01': return row(0,**gm(E+'boulder_01.glb','boulder_01',.42,.6,.6))
    if b=='coast_land_rocks_02': return row(0,**gm(E+'coast_land_rocks_02.glb','coast_land_rocks_02',.42,.6,.6))
    if b.startswith('wild_rooibos'):
        o=gm(E+'wild_rooibos_bush.glb',b,.75,.7)
        if b!='wild_rooibos_bush': o['tb']=add('rooibos_rgba',rd(E+'wild_rooibos_bush_rgba.png',-1),False,1024); o['cut']=1
        return row(0,**o)
    if b in('Hot-dip galvanized steel','Recycled plastic blockout'): return row(0,**gm(E+'guardrail_cc0.glb',b,.62,.55))
    if b.startswith('modular_electricity_poles'):
        p=HQ+'env/poles/textures/%s_'%b; return row(0,tb=add(b+'d',rd(p+'diff_1k.jpg'),False),tn=add(b+'n',rd(p+'nor_gl_1k.jpg'),True),tm=add(b+'r',rd(p+'arm_1k.jpg'),True),mtex=1,metal=1,val=.55,rmul=.7)
    if b=='reflector': return row(0,(.9,.30,.02),.12,coat=1,emi=(.6,.21,.018))
    if b=='wire': return row(0,(.01,.01,.011),.45)
    if b=='steelpost': return row(0,(.30,.31,.32),.42,.9)
    if b=='board': return row(7,rough=.35,coat=.6)
    if b=='post': return row(0,(.62,.62,.60),.4)
    if b=='band': return row(0,(.01,.01,.01),.5)
    if b=='sea': return row(6,(.010,.026,.030),.06)
    if b=='helmet': return row(0,(.75,.74,.70),.4,coat=1)
    if b=='visor': return row(0,(.01,.01,.012),.05)
    if b=='suit': return row(0,(.02,.02,.025),.8)
    if b=='hero_paint': return row(1,RED,.27,.85,1,liv=1,dirt=1,beads=1,paint=1)
    if b=='hero_second': return row(1,(.010,.011,.013),.27,.35,1,liv=1,dirt=.6,beads=1,paint=1)
    if b=='rival_paint': a=row(1,(.012,.013,.016),.27,.55,1,dirt=.9,beads=1,paint=1); a[26]=1; return a
    if b=='hero_glass': return row(3,(.58,.62,.63),beads=2.2)
    if b=='rival_glass': return row(3,(.16,.17,.18),beads=2.2)
    if b=='beam': return row(4,emi=[520*x for x in(1,.95,.88)],lamp=1)
    if b=='rival_head': return row(4,emi=[190*x for x in(.86,.93,1)],lamp=1)
    if b=='tail': return row(4,emi=[26*x for x in(1,.018,.008)])
    if b=='rival_tail': return row(4,emi=[20*x for x in(1,.02,.01)])
    if b=='rev': return row(4,emi=[1.2*x for x in(1,.6,.3)])
    if b=='rival_bar': return row(4,emi=[14*x for x in(1,.02,.01)])
    if b=='trim_black': return row(1,(.006,.006,.007),.35,dirt=.5,coat=.5,beads=.6)
    if b=='trim_steel': return row(1,(.55,.54,.52),.18,1,dirt=.4,coat=0)
    if b=='plate': return row(0,(1,1,1),.35,tb=add('plate',plate(),False,size=(256,1024)),uvs=1)
    if b=='cone_orange': return row(0,(.75,.13,.02),.45,coat=.3)
    if b=='cone_white': return row(0,(.75,.75,.72),.3)
    if b=='cone_base': return row(0,(.015,.015,.015),.6)
    if b=='concrete_road_barrier_02': return row(0,**scan(b,b,'2k',.62,.62,1))
    if b in('barrel_03','old_tyre','portable_generator'): return row(0,mtex=1,metal=1,**scan(b,b,'1k',.65,.65,1))
    if b=='Barrel_01': return row(0,mtex=1,metal=1,**scan(b,'Barrel_01_explosive','1k',.65,.6,1))
    if b=='portable_generator_glass': return row(0,(.02,.02,.02),.08)
    if b=='flood_lights': return row(0,mtex=1,metal=1,**scan(b,b,'1k',.7,.7,1))
    if b=='flood_lights_glass': return row(4,emi=(70,62,48))
    if b=='x_glass': return row(0,(.10,.12,.12),.06,coat=1,crough=.05)
    if b=='x_black': return row(0,(.008,.008,.009),.32,coat=.7,crough=.1)
    if b=='x_paint': return row(0,(.02,.02,.024),.25,.5,1)
    if b=='x_concrete': return row(0,(.42,.40,.37),.85)
    if b=='x_amber': return row(4,emi=(260,95,6))
    if b=='x_amber_off': return row(0,(.45,.16,.01),.2,coat=1)
    if b=='x_burn': return row(0,(.012,.011,.010),.8)
    if b=='sidewall': return row(1,(.010,.010,.011),.5,dirt=.4)
    if b=='Tiretread' : return row(1,**gm(CC,b,dirt=.5,coat=.3,crough=.2))
    M=glb(ST)[0]
    if b in M:
        x={'CarbonFibre':dict(dirt=.7,coat=1,liv=1,beads=1),'CarbonFibreChassis':dict(dirt=1.3,coat=.5,beads=1),'TireTread':dict(dirt=.5,coat=.35,crough=.2),'RimMain':dict(dirt=.8,coat=.3,rough=.22,beads=.5),'RimSecondary':dict(dirt=.8,coat=.3,rough=.25,beads=.5),'RimAccent':dict(dirt=.6,coat=.6,rough=.28,base=(.05,.05,.055),beads=.5),'BlackPlastic':dict(dirt=1.2,coat=.4,rough=.5,beads=1)}.get(b); o=gm(ST,b); 
        if x: o.update(x); return row(1,**o)
        o['rough']=max(o['rough'],.05); return row(0,**o)
    C=glb(CC)[0]
    if b in C or k in C:
        kk=k if k in C else b; o=gm(CC,kk); x={'Paint 2 Carmine':dict(dirt=1.2,coat=.4,rough=.42,beads=1,tn=-1),'Rim1':dict(dirt=.7,coat=.4,beads=.5),'Rim2':dict(dirt=.7,coat=.3,rough=.2,base=(.10,.10,.11),beads=.5)}.get(kk)
        if x: o.update(x); return row(1,**o)
        if kk=='Disc': o['uvs']=20
        if kk.startswith('Interior') or kk in('Panel Sides','Floormat'): o['tn']=-1
        o['rough']=max(o['rough'],.05); return row(0,**o)
    print('!! no material for',k); return row(0,(.05,.05,.05),.5)
mats=[material(k) for k in S['mats']]; print('materials',len(mats),'textures',len(T))
# ---- geometry
rg=np.random.default_rng(12)
import sys as _s; _s.path.insert(0,'/home/claude/coast-chase-render/src'); import film as _f, math as _m
props=[]; keep_=[]                               # what stands at the depot can be thrown about
for k,m in S['inst']:
    ms={S['mats'][int(i)].split('.')[0] for i in np.unique(np.asarray(S['meshes'][k][4]))} if S['meshes'][k] else set(); g=None
    if ms&{'flood_lights','flood_lights_glass','portable_generator','portable_generator_glass','old_tyre'}:
        c=np.asarray(S['meshes'][k][0]).mean(0)@m[:,:3].T+m[:,3]; s0,u0=_f.su(c[0],c[1]); g=('flo1' if s0>-206 else 'flo2') if ms&{'flood_lights','flood_lights_glass'} else 'tyre' if 'old_tyre' in ms else 'gen'; g+='#'+('g' if 'flood_lights_glass' in ms else '')
    elif k.startswith('Concrete') and abs(_f.su(m[0,3],m[1,3])[0]+198.5)<1: g='dbar1#'
    if g: props.append((g+str(len(props)),k,m))
    else: keep_.append((k,m))
S['dyn']+=props; S['inst']=keep_; print('props',len(props),sorted({q[0].split('#')[0] for q in props}))
for i,(k,m) in enumerate(S['inst']):              # keep the big rocks off the road
    if k!='Plane.002': continue
    P=np.asarray(S['meshes'][k][0])[::5]; W=P@m[:,:3].T+m[:,3]; W=W[(W[:,2]>.0)&(W[:,2]<9)]
    q=np.array([_f.su(x,y) for x,y in W[::9,:2]]); um=np.percentile(q[:,1],99.8)
    if abs(q[:,0].mean())<320 and um>-8.2: s0=float(q[q[:,1]>um-2,0].mean()); a=_f.center(s0)[2]; d=-8.2-um; m[0,3]+=d*_m.cos(a); m[1,3]-=d*_m.sin(a); print('rock at s=%.0f moved %.1f m'%(s0,d))
S['dyn']+=[('cone%d'%i,k,m) for i,(k,m) in enumerate([q for q in S['inst'] if q[0]=='cone'])]; S['inst']=[q for q in S['inst'] if q[0]!='cone']
def flatmesh(P,F,mat):                            # own corners per face, so edges stay sharp
    P=np.asarray(P,f32); V=[];N=[];T=[]
    for f in F:
        a=P[list(f)]; n=np.cross(a[1]-a[0],a[2]-a[0]); n/=np.linalg.norm(n)+1e-9; b=len(V); V+=list(a); N+=[n]*len(a); T+=[(b,b+i,b+i+1) for i in range(1,len(a)-1)]
    V=np.array(V,f32); return V,np.array(N,f32),V[:,:2]*4,np.array(T,np.int32),np.full(len(T),S['mats'].index(mat),np.int32)
def sheet(k,sz,th,mat,bend=0.):
    n=int(rg.integers(3,6)); a=np.sort(rg.random(n)*6.283); r=sz*rg.uniform(.45,1.,n); p=np.stack([r*np.cos(a),r*np.sin(a)],1); z=bend*(p[:,0]**2)/sz; P=np.concatenate([np.c_[p,z-th/2],np.c_[p,z+th/2]]); F=[tuple(range(n))[::-1],tuple(range(n,2*n))]+[(i,(i+1)%n,n+(i+1)%n,n+i) for i in range(n)]; return flatmesh(P,F,mat)
def chunk(sz,mat):                                # broken concrete: flat fracture faces with a rough grain
    n=420; k=np.arange(n)+.5; ph=np.arccos(1-2*k/n); th=np.pi*(1+5**.5)*k; d=np.stack([np.cos(th)*np.sin(ph),np.sin(th)*np.sin(ph),np.cos(ph)],1); m=11; pn=rg.normal(0,1,(m,3)); pn/=np.linalg.norm(pn,axis=1,keepdims=True); pd=rg.uniform(.50,.95,m); r=np.minimum((pd/np.maximum(d@pn.T,1e-3)).min(1),1.25); wv=rg.normal(0,5.,(7,3)); r*=1+.035*np.sin(d@wv.T+rg.uniform(0,6,7)).sum(1)/2.6+rg.normal(0,.018,n); q=d*r[:,None]*sz*np.array([1,.78,.62])
    from scipy.spatial import ConvexHull; T=ConvexHull(d).simplices; F=[]
    for t in T: a,b,c=d[t]; F.append(tuple(t) if np.dot(np.cross(b-a,c-a),a+b+c)>0 else tuple(t[::-1]))
    return flatmesh(q,F,mat)
def orb(r,mat): 
    V=[];F=[]; n,m=20,12
    for j in range(m+1):
        for i in range(n): t=np.pi*j/m; p=2*np.pi*i/n; V.append((np.sin(t)*np.cos(p),np.sin(t)*np.sin(p),np.cos(t)))
    V=np.array(V,f32); T=[]
    for j in range(m):
        for i in range(n): a=j*n+i; b=j*n+(i+1)%n; T+=[(a,a+n,b),(b,a+n,b+n)]
    return V*r,V,V[:,:2].copy(),np.array(T,np.int32),np.full(len(T),S['mats'].index(mat),np.int32)
for k in('x_glass','x_black','x_paint','x_concrete','x_amber','x_amber_off'):
    if k not in S['mats']: S['mats'].append(k); mats.append(material(k))
for i in range(4): S['meshes']['@glass%d'%i]=sheet(i,.016,.004,'x_glass'); S['meshes']['@bit%d'%i]=sheet(i,.10,.004,'x_black',.25); S['meshes']['@pan%d'%i]=sheet(i,.17,.003,'x_paint',.2); S['meshes']['@rock%d'%i]=chunk(.09,'x_concrete')
S['meshes']['@amber']=orb(.07,'x_amber'); S['meshes']['@amberoff']=orb(.07,'x_amber_off')
def refine(m,Lm):                                 # split long edges so that the metal can crumple
    P,N,U,T,M=[np.asarray(x) for x in m]; P=P.astype(f32);N=N.astype(f32);U=U.astype(f32);T=T.astype(np.int64)
    for it in range(9):
        E=np.concatenate([T[:,[0,1]],T[:,[1,2]],T[:,[2,0]]]); L=np.linalg.norm(P[E[:,0]]-P[E[:,1]],axis=1); lg=(L>Lm).reshape(3,-1).T
        if not lg.any(): break
        k=np.sort(E,1); key=k[:,0]*len(P)+k[:,1]; sel=L>Lm; uq,inv=np.unique(key[sel],return_inverse=True); a,b=uq//len(P),uq%len(P); n0=len(P); mid_=np.full(len(E),-1,np.int64); mid_[sel]=n0+inv; mid_=mid_.reshape(3,-1).T
        P=np.concatenate([P,(P[a]+P[b])/2]); n=N[a]+N[b]; N=np.concatenate([N,n/np.maximum(np.linalg.norm(n,axis=1,keepdims=True),1e-9)]); U=np.concatenate([U,(U[a]+U[b])/2]); O=[T[~lg.any(1)]]; Mo=[M[~lg.any(1)]]; c=lg.sum(1)
        for r in range(3):                         # one long edge, turned to position r
            s=(c==1)&lg[:,r]; v=T[s]; x,y,z=v[:,r],v[:,(r+1)%3],v[:,(r+2)%3]; q=mid_[s,r]; O+=[np.stack([x,q,z],1),np.stack([q,y,z],1)]; Mo+=[M[s]]*2
            s=(c==2)&~lg[:,r]; v=T[s]; x,y,z=v[:,r],v[:,(r+1)%3],v[:,(r+2)%3]; q1=mid_[s,(r+1)%3]; q2=mid_[s,(r+2)%3]; O+=[np.stack([q1,z,q2],1),np.stack([x,y,q1],1),np.stack([x,q1,q2],1)]; Mo+=[M[s]]*3
        s=c==3; v=T[s]; q=mid_[s]; O+=[np.stack([v[:,0],q[:,0],q[:,2]],1),np.stack([q[:,0],v[:,1],q[:,1]],1),np.stack([q[:,2],q[:,1],v[:,2]],1),np.stack([q[:,0],q[:,1],q[:,2]],1)]; Mo+=[M[s]]*4; T=np.concatenate(O); M=np.concatenate(Mo)
    return P.astype(f32),N.astype(f32),U.astype(f32),T.astype(np.int32),M.astype(np.int32)
for k in('@rival',):                              # number plate: picture across the whole face, read from behind
    P,N,U,Tr,M_=[np.asarray(x).copy() for x in S['meshes'][k]]; t=M_==S['mats'].index('plate'); v=np.unique(Tr[t]); q=P[v]; a,b=q.min(0),q.max(0); U[v]=np.stack([(b[0]-q[:,0])/(b[0]-a[0]),(q[:,2]-a[2])/(b[2]-a[2])],1); S['meshes'][k]=(P,N,U,Tr,M_); print('plate',a.round(2),b.round(2))
for k in('@rival','@rv_hood','@rv_doorL','@rv_doorR'): n0=len(S['meshes'][k][3]); S['meshes'][k]=refine(S['meshes'][k],.062 if k=='@rival' else .045); print(k,n0,'->',len(S['meshes'][k][3]))
names=[k for k,m in S['meshes'].items() if m]; mid={k:i for i,k in enumerate(names)}
# ---- sky, turned so that the glow sits at the wanted bearing
a=cv2.imread(HQ+'sky/%s.hdr'%skyn,-1)[...,::-1].astype(f32); H,W=a.shape[:2]; hzc=a[int(H*.485):int(H*.497)].mean(0,keepdims=True); hzc=cv2.GaussianBlur(np.hstack([hzc]*3),(0,0),60)[:,W:2*W]; ramp=np.linspace(1,.5,H-H//2,dtype=f32)[:,None,None]; a[H//2:]=hzc*.42*ramp; lo=cv2.resize(a,(2048,1024),interpolation=cv2.INTER_AREA)
suno=.5+(-sun+37.6)/360.
pad=lambda b:b+b'\0'*(-len(b)%16)
with open(out,'wb') as f:
    off=0; hdr=[]; blob=[]
    for w,h,nl,lin,px in T: hdr+=[off,w,h,nl,lin]; off+=len(px); blob.append(px)
    head=np.zeros(32,np.int32); head[0]=2; head[1]=len(T); head[2]=off; head[3]=len(mats); head[4]=len(names); head[5]=len(S['inst']); head[6:10]=2048,1024,W,H; head[10]=struct.unpack('i',struct.pack('f',suno))[0]; head[11:20]=tN,tB,tR,tS,tT,tRA,tRB,tA,tAN; f.write(head.tobytes()); f.write(pad(np.array(hdr,np.int32).tobytes()))
    n=0
    for px in blob: f.write(px.tobytes()); n+=px.nbytes
    f.write(b'\0'*(-n%16)); f.write(pad(np.array(mats,f32).tobytes())); f.write(pad(np.ascontiguousarray(lo,f32).tobytes())); f.write(pad(np.ascontiguousarray(a,f32).tobytes()))
    for k in names:
        P,N,U,Tr,M=S['meshes'][k]; f.write(np.array([len(P),len(Tr),0,0],np.int32).tobytes()); [f.write(pad(np.ascontiguousarray(x,t).tobytes())) for x,t in((P,f32),(N,f32),(U,f32),(Tr,np.int32),(M,np.int32))]
    noshadow={i for i,k in enumerate(S['mats']) if k.startswith('wild_rooibos_bush_') }
    f.write(pad(np.array([[mid[k],0] for k,m in S['inst']],np.int32).tobytes())); X=np.array([np.concatenate([m[:,0],m[:,1],m[:,2],m[:,3]]) for k,m in S['inst']],f32); f.write(pad(X.tobytes()))
fl=lambda m:np.concatenate([m[:,0],m[:,1],m[:,2],m[:,3]])
pickle.dump(dict(mid=mid,groups=S['groups'],dyn=[(a,b,fl(c)) for a,b,c in S['dyn']],cen={k:np.asarray(S['meshes'][k][0]).mean(0) for k in names if k[0]=='@'},box={k:(np.asarray(S['meshes'][k][0]).min(0),np.asarray(S['meshes'][k][0]).max(0)) for k in names if k[0]=='@'},nv={k:len(S['meshes'][k][0]) for k in names}),open(out+'.idx','wb')); print('wrote %.0f MB'%(os.path.getsize(out)/1e6))
