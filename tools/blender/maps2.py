# water beads (height), road grime and the race livery
import numpy as np, cv2, math
from PIL import Image, ImageDraw, ImageFont
rng=np.random.default_rng(4); n=1024; span=.22; px=n/span      # tile of 22 cm
def beads(cnt,rmin,rmax,pw,stretch=1.0):
    h=np.zeros((n,n),np.float32)
    for i in range(cnt):
        r=(rmin+(rmax-rmin)*rng.random()**pw)*px; x,y=rng.random(2)*n; e=1+rng.random()*.35; a=rng.random()*3.14; R=int(r*e*stretch+2)
        yy,xx=np.mgrid[-R:R+1,-R:R+1].astype(np.float32); dx=xx-(x%1); dy=yy-(y%1); u=(dx*math.cos(a)+dy*math.sin(a))/(r*e); v=(-dx*math.sin(a)+dy*math.cos(a))/(r/e)
        q=np.clip(1-(u*u+v*v),0,1)**.62*r*.62; ix=(xx.astype(int)+int(x))%n; iy=(yy.astype(int)+int(y))%n; h[iy,ix]=np.maximum(h[iy,ix],q)
    return h
h=np.maximum(beads(1500,.0005,.0013,1.5),beads(190,.0013,.0036,2.4)); h=cv2.GaussianBlur(np.tile(h,(3,3)),(0,0),.9)[n:2*n,n:2*n]; print('bead height px',h.max(),'cover',(h>.3).mean())
cv2.imwrite('beads.png',(np.clip(h/h.max(),0,1)*65535).astype(np.uint16)); open('beads.txt','w').write(repr(float(h.max()/px)))
# livery, seen from the side: 5.4 m by 1.35 m; transparent where the paint shows
F='/usr/share/fonts/'; import glob; fonts=glob.glob(F+'**/*.*tf',recursive=True); pick=lambda *k: next(f for f in fonts if all(x.lower() in f.lower() for x in k))
blk=[f for f in fonts if 'Inter' in f][:3]; print(blk[:2],len(fonts)); bold=pick('Inter','Black') if any('Black' in f and 'Inter' in f for f in fonts) else pick('Inter'); W,H=4320,1080; ppm=800
def shear(im,k): w,h=im.size; return im.transform((w+int(abs(k)*h),h),Image.AFFINE,(1,k,-k*h if k>0 else 0,0,1,0),Image.BICUBIC)
def word(t,hh,col,k=.18,f=bold,track=0):
    fo=ImageFont.truetype(f,hh)
    try: fo.set_variation_by_axes([900])
    except Exception: pass
    b=fo.getbbox(t); im=Image.new('RGBA',(b[2]+40+track*len(t),hh+int(hh*.5)),(0,0,0,0)); d=ImageDraw.Draw(im); x=10
    for ch in t: d.text((x,0),ch,font=fo,fill=col); x+=fo.getlength(ch)+track
    im=shear(im,k); return im.crop(im.getbbox())
def put(L,im,cx,cy,rot=0): im=im.rotate(rot,expand=True,resample=Image.BICUBIC) if rot else im; L.alpha_composite(im,(int(cx-im.width/2),int(cy-im.height/2)))
WHT=(236,234,228,255); BLK=(10,10,12,255); ACC=(255,196,20,255)
side=Image.new('RGBA',(W,H),(0,0,0,0)); d=ImageDraw.Draw(side)
X=lambda y:(y+2.7)*ppm; Z=lambda z:H-z*ppm                                    # y: along the car (nose at -2.6), z: height
num=word('27',330,WHT,.16); put(side,num,X(-.02),Z(.63))
put(side,word('TALVOR',118,WHT,.16,track=12),X(1.62),Z(1.055)); put(side,word('ORBYTE',62,WHT,.16,track=6),X(1.02),Z(.885)); put(side,word('NORVEK TYRES',38,WHT,.16,track=3),X(-1.40),Z(.765)); put(side,word('QUILLON OIL',84,WHT,.16,track=5),X(-.18),Z(.275)); put(side,word('HALCYN',40,WHT,.16,track=4),X(.62),Z(.735)); put(side,word('27',150,WHT,.16),X(2.12),Z(.83))
side.save('side.png')
top=Image.new('RGBA',(1760,4320),(0,0,0,0)); XT=lambda x:(x+1.1)*ppm; YT=lambda y:(y+2.7)*ppm      # seen from above, nose at the top of the picture
put(top,word('27',250,WHT,.0),XT(.50),YT(-2.18),180-14); put(top,word('TALVOR',150,WHT,.0,track=20),XT(0),YT(-1.70),180); put(top,word('27',420,WHT,.0),XT(0),YT(.10),180); put(top,word('ORBYTE',90,WHT,.0,track=8),XT(.62),YT(1.55),180); put(top,word('HALCYN',90,WHT,.0,track=8),XT(-.62),YT(1.55),180)
top.save('top.png')
cv2.imwrite('/home/claude/chase/t/liv.png',np.vstack([cv2.resize(cv2.cvtColor(np.array(Image.alpha_composite(Image.new('RGBA',side.size,(120,20,16,255)),side)),cv2.COLOR_RGBA2BGR),(1440,360))]))
