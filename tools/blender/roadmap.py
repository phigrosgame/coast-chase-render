# macro maps of the road, 1 cm per pixel, repeating every 96 m: paint, tar, repairs, standing water, tone
import numpy as np, cv2
PX=100; W,L=12,96; h,w=L*PX,W*PX; rng=np.random.default_rng(11)
def vn(cy,cx,seed):                     # value noise; cy, cx: cell size in metres; repeats along the road
    r=np.random.default_rng(seed); ny=max(int(round(L/cy)),2); nx=int(W/cx)+3; g=r.random((ny,nx),np.float32); g=np.vstack([g[-2:],g,g[:2]])
    sy=h/ny; big=cv2.resize(g,(int(nx*cx*PX),int((ny+4)*sy)),interpolation=cv2.INTER_CUBIC); return big[int(2*sy):int(2*sy)+h,:w]
def fbm(cy,cx,seed,o=4):
    a=np.zeros((h,w),np.float32); k=1.;t=0
    for i in range(o): a+=k*vn(cy/2**i,cx/2**i,seed+i*17); t+=k; k*=.55
    return a/t
def ss(a,b,x): t=np.clip((x-a)/(b-a),0,1); return t*t*(3-2*t)
X=np.linspace(-W/2,W/2,w,dtype=np.float32)[None,:]; Y=np.linspace(0,L,h,dtype=np.float32)[:,None]
fine=fbm(.10,.06,3,3); mid=fbm(.7,.4,5,4); big=fbm(9,2.6,9,4); wob=(vn(3,20,21)-.5)*.03
def line(x0,wd,s): return ss(wd/2+.012,wd/2-.012,np.abs(X-x0+wob+(vn(.05,.05,s)-.5)*.012))
wear=lambda s,k: ss(.30,.52,fbm(.16,.05,s,3)*.6+fbm(2.2,.8,s+5,3)*.62-k)
white=np.maximum(line(-3.75,.15,31),line(3.75,.15,32))*wear(41,.10); yellow=np.maximum(line(-.13,.11,33),line(.13,.11,34))*wear(47,.12)
# tar: wandering sealed cracks across and along, seam between lanes
tar=np.zeros((h,w),np.uint8); tn=np.zeros((h,w),np.uint8)
def crack(img,p0,ang,n,step,th,wig):
    p=np.array(p0,float); a=ang; P=[p.copy()]
    for i in range(n): a+=rng.normal(0,wig)+(ang-a)*.12; p=p+step*np.array([np.cos(a),np.sin(a)]); P.append(p.copy())
    P=np.array(P)
    for dy in (-L,0,L):
        q=np.stack([(P[:,0]+W/2)*PX,(P[:,1]+dy)*PX],1); cv2.polylines(img,[np.round(q*16).astype(np.int32)],False,255,th,cv2.LINE_AA,4)
    return P
for k in range(15): crack(tar,(-4.9,rng.uniform(0,L)),rng.normal(0,.10),66,.15,int(rng.integers(2,6)),.16)
for k in range(9): crack(tar,(rng.uniform(-4,4),rng.uniform(0,L)),np.pi/2+rng.normal(0,.05),int(rng.integers(40,130)),.12,int(rng.integers(2,5)),.13)
for k in range(150): crack(tn,(rng.uniform(-4.7,4.7),rng.uniform(0,L)),rng.uniform(0,6.3),int(rng.integers(8,40)),.05,1,.35)
tar=cv2.GaussianBlur(tar,(0,0),.9).astype(np.float32)/255*ss(.25,.45,mid+.15); tn=tn.astype(np.float32)/255*ss(.42,.6,big*.6+mid*.5)
# repairs
pat=np.zeros((h,w),np.float32); ped=np.zeros((h,w),np.float32)
for k in range(11):
    cx,cy=rng.uniform(-3.6,3.6),rng.uniform(0,L); a,b=rng.uniform(.5,1.2),rng.uniform(.8,3.8)
    if k%4==0: a,b=.45,rng.uniform(6,12)
    d=np.maximum(np.abs(X-cx+wob*1.5+(vn(.35,.35,60+k)-.5)*.04)-a,np.abs((Y-cy+L/2)%L-L/2+(vn(.35,.35,80+k)-.5)*.04)-b); pat=np.maximum(pat,ss(.012,-.012,d)*rng.uniform(.6,1)); ped=np.maximum(ped,ss(.03,.012,np.abs(d+.005)))
ped*=ss(.3,.45,mid+.12)
# water: ruts, low spots, edges
lane=np.minimum(np.abs(np.abs(X)-1.0),np.abs(np.abs(X)-2.75)); rut=np.exp(-(lane/.34)**2); edge=ss(3.9,5.0,np.abs(X)); water=np.clip(.10+.95*(big-.36)*1.9+.17*rut*ss(.35,.6,fbm(14,30,90,2))+.30*edge*fbm(5,3,95,3)+.10*(mid-.5)-.10*pat,0,1)
stre=fbm(18,.11,111,3); st2=fbm(40,.35,131,2); water=np.clip(water+.30*(stre-.5)+.22*(st2-.5),0,1)
tone=np.clip(.55*(stre-.5)+.30*(st2-.5)+.5+.55*(mid-.5)+.35*(big-.5)-.10*rut-.14*np.exp(-((np.abs(X)-1.87)/.30)**2)*fbm(6,3,99,3)+.12*(fine-.5),0,1)
u8=lambda a:(np.clip(a,0,1)*255+.5).astype(np.uint8)
np.save('road_water.npy',water.astype(np.float16)); cv2.imwrite('road_a.png',cv2.merge([u8(np.maximum(tar,np.maximum(ped,tn*.8))),u8(yellow),u8(white)])); cv2.imwrite('road_b.png',cv2.merge([u8(pat),u8(tone),u8(water)]))
v=np.hstack([cv2.resize(cv2.imread(f)[:3000],(480,1200),interpolation=cv2.INTER_AREA) for f in ('road_a.png','road_b.png')]); cv2.imwrite('/home/claude/chase/t/rm.png',v)
print('water mean',water.mean(),'puddle share',(water>.62).mean())
