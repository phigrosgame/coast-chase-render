# python3 src/run.py S03 [first last] [w=1920 h=804 spp=0 step=1 out=out crf=9 pre=0]   renders frames first..last-1 of a shot and packs them into one 10-bit file
import sys, os, subprocess, threading, time, pickle, platform, numpy as np
H_=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,H_); R=os.path.dirname(H_)
a=[x for x in sys.argv[1:] if '=' not in x]; k=dict(x.split('=',1) for x in sys.argv[1:] if '=' in x); W,H=int(k.get('w',1920)),int(k.get('h',804)); step=int(k.get('step',1)); out=k.get('out',R+'/out'); pre=int(k.get('pre',0)); NT=int(os.environ.get('NTH',os.cpu_count() or 2)); os.environ['NTH']=str(NT)
import unpack; unpack.main()
import cv2, chase
from film import Out
import finish as F
def ff():
    from shutil import which
    if which('ffmpeg'): return which('ffmpeg')
    import imageio_ffmpeg; return imageio_ffmpeg.get_ffmpeg_exe()
def shot(name,f0,f1):
    if name in('S16','S17'): os.environ.setdefault('FIREQ','1')      # far away: the coarser flames are enough, and they stay stable for the long runs
    S=getattr(chase,name)(); f0=int(f0); f1=min(int(f1),S.n) if f1 else S.n; fr=list(range(f0,f1,step)); T=R+'/work/%s_%d_%d_%d'%(name,f0,f1,W); os.makedirs(T,exist_ok=True); os.makedirs(out,exist_ok=True); fin='%s/%s_%04d_%04d%s'%(out,name,f0,f1,'.mp4' if pre else '.mkv')
    if os.path.exists(fin) and 'force' not in k: print('already there:',fin,flush=True); return fin
    o=Out(R+'/data/scene.idx'); t=time.time(); D=[S.build(o,f) for f in fr]; o.save(T+'/f.frames'); print('%s: %d frames planned in %.1f s'%(name,len(fr),time.time()-t),flush=True)
    spp=int(k.get('spp',0)) or S.spp; env=dict(os.environ,SPP=str(spp),NTH=str(NT)); 
    for q in os.listdir(T):
        if q.endswith('.rgbd') and 'keep' not in k: os.remove(T+'/'+q)
    p=subprocess.Popen([R+('/bin-arm64' if platform.machine() in('aarch64','arm64') else '/bin')+'/ct2',R+'/work/s1.scene',T+'/f.frames',T,str(W),str(H),'0',str(len(fr)),'1'],env=env,stderr=open(T+'/ct2.log','w'))
    vf='x265' if not pre else 'x264'; cmd=[ff(),'-y','-loglevel','error','-f','rawvideo','-pix_fmt','rgb48le','-s','%dx%d'%(W,H),'-r','24','-i','-']+(['-c:v','libx264','-crf','19','-preset','veryfast','-pix_fmt','yuv420p'] if pre else ['-c:v','libx265','-crf',k.get('crf','9'),'-preset','medium','-x265-params','log-level=error:pools=%d'%NT,'-pix_fmt','yuv444p10le'])+[fin+'.part'+fin[-4:]]; e=subprocess.Popen(cmd,stdin=subprocess.PIPE); fire=S.fire(R) if hasattr(S,'fire') else None; t=time.time()
    for i,f in enumerate(fr):
        fn=T+'/%05d.rgbd'%i
        while not os.path.exists(fn):
            if p.poll() is not None and not os.path.exists(fn): print(open(T+'/ct2.log').read()[-2000:]); raise SystemExit('renderer stopped at frame %d'%f)
            time.sleep(.05)
        J,g=D[i]; img,z=F.rgbd(fn,W,H,J['tan']); x=F.finish(img,z,J,g,fire)
        if pre: x=F.grain(x,f)
        if pre>1: q=np.uint8(np.clip(x*255,0,255)).copy(); cv2.putText(q,'%s %d'%(name,f),(8,H-10),0,.5,(255,255,255),1,cv2.LINE_AA); x=q.astype(np.float32)/255
        e.stdin.write(np.uint16(np.clip(x*65535+.5,0,65535)).tobytes()); 
        if 'png' in k: cv2.imwrite('%s/%s_%04d.png'%(out,name,f),np.uint8(np.clip(F.grain(x,f)*255+.5,0,255))[...,::-1])
        if 'keep' not in k: os.remove(fn)
        if not pre or i%24==0: print('%s frame %d done, %.1f s each'%(name,f,(time.time()-t)/(i+1)),flush=True)
    e.stdin.close(); 
    if e.wait() or p.wait(): raise SystemExit('failed')
    os.replace(fin+'.part'+fin[-4:],fin); print('finished %s, %.1f MB, %.1f s a frame'%(fin,os.path.getsize(fin)/1e6,(time.time()-t)/len(fr)),flush=True); return fin
if __name__=='__main__':
    if len(a)>1 and a[1].isdigit(): shot(a[0],a[1],a[2] if len(a)>2 else None)
    else: [shot(n,0,None) for n in a]
