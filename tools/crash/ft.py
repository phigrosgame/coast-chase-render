import sys,time; sys.path.insert(0,'/home/claude/coast-chase-render/src')
from fire import *; import cv2, film as f, json
o=json.loads(sys.argv[1]) if len(sys.argv)>1 else {}; q=o.get('q',2); n=(112*q//2,112*q//2,128*q//2); h=.40/q; F=Fire(*n,h,o.get('par',{})); cx=n[0]*h/2; B=o.get('burst',13.); tb=o.get('temp',1.2)
fu=o.get('fuel',1.6); F.src=[Src(cx+.2,cx+1.6,1.0,2.1,0,.07,fu,2.1,.4,0,-7,5,17,3),Src(cx+1.5,cx+.2,.8,1.7,.05,.12,fu,2.0,.4,4,-4,7,15,3),Src(cx-1.6,cx-.6,.8,1.6,.11,.18,fu,2.0,.4,-4,-3,8,15,3),Src(cx+.4,cx-2.2,.9,1.8,.24,.32,fu,2.0,.4,1,-6,9,16,3),Src(cx-.6,cx+.4,.8,1.5,.52,.60,fu,1.9,.4,-2,-1,10,15,3),Src(cx,cx-.2,.3,1.7,.3,9.,1.0,1.1,.5,0,0,1.5,1.5,5),Src(cx+.8,cx-2.4,.2,1.1,.4,9.,.9,1.1,.5,0,0,1.5,1.5,5)]
W,H=640,268; tan=.2432; cam=f.look(np.array([0,-24.,1.2]),np.array([0,0,5.6]),0).astype(f32); T=o.get('t',[.08,.16,.3,.5,.75,1.0,1.4,1.9,2.5]); I=[]; t0=time.time()
def show(V,cam,W,H,tan,img,z,ox=0,oy=0,gain=1.,kap=2.2,alb=.22,glow=.10,amb=(.42,.40,.55),sun=(.5,.35,.25)):
    m=4; Lg=np.zeros((n[0]//m)*(n[1]//m)*(n[2]//m)*4,f32); L.fire_light(P(V),*n,m,ct.c_float(h),ct.c_float(kap),ct.c_float(gain),P(BB),P(Lg),NTH,ct.c_float(glow)); a3=lambda x:(ct.c_float*3)(*x)
    G=View((ct.c_float*12)(*cam),tan*W/H,tan,h,ox,oy,-.1,a3((1,0,0)),a3((0,1,0)),kap,alb,gain,.3,a3(amb),a3((.545,.839,.05)),a3(sun),W,H,*n,m); L.fire_draw(ct.byref(G),P(V),P(Lg),P(BB),P(z),P(img),NTH)
for t in T:
    F.to(t); V=F.snap(); img=np.zeros((H,W,3),f32); yy=np.linspace(0,1,H)[:,None]; img[...]=np.array([.55,.50,.62])*(.6+.6*yy[...,None]); img[int(H*.86):]=(.05,.05,.06); z=np.full((H,W),1e8,f32); t1=time.time(); show(V,cam,W,H,tan,img,z,**o.get('show',{})); dt=time.time()-t1
    x=img*.6; K=np.full((3,3),.05)+np.eye(3)*.85; x=x@K; s=np.log2(np.maximum(x,1e-6)/.18); hi=1-(1-.42)*np.power(np.clip(1-s/5.2,0,1),1.4*5.2*.17/.58); lo=.42*np.power(np.clip(1+s/8.5,0,1),1.4*8.5*.17/.42*.55); x=np.where(s>0,hi,lo); im=np.uint8(np.clip(x,0,1)*255)[...,::-1].copy(); cv2.putText(im,'%.2f s'%t,(6,16),0,.45,(255,255,255),1); I.append(im)
print('sim %.1f s, picture %.2f s, steps %d'%(time.time()-t0,dt,F.steps)); c=3
while len(I)%c: I.append(I[0]*0)
cv2.imwrite('/home/claude/chase/cr/ft.png',np.vstack([np.hstack(I[i:i+c]) for i in range(0,len(I),c)]))
