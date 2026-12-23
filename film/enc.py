# one finished shot -> grain -> its own film segment. python3 enc.py S02 [S04 ...]
import sys,os,re,glob,subprocess,numpy as np,time
R='/home/claude/coast-chase-render'; sys.path.insert(0,R+'/src'); os.environ['NTH']='2'; import finish as F
W,H=1920,804; L=[110,60,80,40,50,50,60,80,60,70,60,30,110,90,100,90,130]; ST=[sum(L[:i]) for i in range(17)]
def parts(s,n):
    P={}
    for d in('/home/claude/chase/parts',R+'/out'):
        for f in glob.glob(d+'/%s_????_????.mkv'%s): m=re.search(r'_(\d+)_(\d+)\.mkv',f); P.setdefault(int(m[1]),{})[int(m[2])]=f
    a=0; o=[]
    while a<n:
        if a not in P: return None,a
        b=min(max(P[a]),n) if a in P else None; o.append((a,b,P[a][max(P[a])])); a=b
    return o,None
def enc(s,crf=os.environ.get('CRF','19')):
    i=int(s[1:])-1; q,miss=parts(s,L[i])
    if q is None: print(s,'missing from',miss); return
    out='seg/%s.mp4'%s; e=subprocess.Popen(['ffmpeg','-y','-v','error','-f','rawvideo','-pix_fmt','rgb24','-s','%dx%d'%(W,H),'-r','24','-i','-','-vf','scale=out_color_matrix=bt709:out_range=tv','-c:v','libx264','-crf',crf,'-preset','slow','-tune',os.environ.get('TUNE','film'),'-profile:v','high','-pix_fmt','yuv420p','-g','48','-bf','2','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-color_range','tv',out+'.tmp.mp4'],stdin=subprocess.PIPE); fr=ST[i]; rng=np.random.default_rng(i); t=time.time()
    for a,b,f in q:
        k=0; p=subprocess.Popen(['ffmpeg','-v','error','-i',f,'-f','rawvideo','-pix_fmt','rgb48le','-'],stdout=subprocess.PIPE)
        while 1:
            z=p.stdout.read(W*H*6)
            if len(z)<W*H*6: break
            x=F.grain(np.frombuffer(z,np.uint16).reshape(H,W,3).astype(np.float32)/65535,fr); e.stdin.write(np.uint8(np.clip(x*255+rng.random((H,W,1),np.float32),0,255)).tobytes()); fr+=1; k+=1
        p.wait(); assert k==b-a,(s,a,b,k)
    e.stdin.close(); assert e.wait()==0; os.replace(out+'.tmp.mp4',out); print(s,L[i],'frames %.0f s %.1f MB'%(time.time()-t,os.path.getsize(out)/1e6),flush=True)
if __name__=='__main__': [enc(s) for s in sys.argv[1:]]
