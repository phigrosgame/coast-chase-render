import os,sys,subprocess,numpy as np,cv2
R='/home/claude/coast-chase-render'; sys.path.insert(0,R+'/src'); os.environ['NTH']='2'; import finish as F
W,H=1920,804; c=cv2.imread('/home/claude/chase/fin/card.png')[...,::-1].astype(np.float32)/255; n=144; out='seg/S18.mp4'; rng=np.random.default_rng(18)
e=subprocess.Popen(['ffmpeg','-y','-v','error','-f','rawvideo','-pix_fmt','rgb24','-s','%dx%d'%(W,H),'-r','24','-i','-','-vf','scale=out_color_matrix=bt709:out_range=tv','-c:v','libx264','-crf','19','-preset','slow','-tune','film','-profile:v','high','-pix_fmt','yuv420p','-g','48','-bf','2','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-color_range','tv',out+'.tmp.mp4'],stdin=subprocess.PIPE)
for i in range(n): g=min(1,max(0,(i-6)/14),max(0,(n-3-i)/16)); x=F.grain(c*g*g*(3-2*g),1270+i,.25); e.stdin.write(np.uint8(np.clip(x*255+rng.random((H,W,1),np.float32),0,255)).tobytes())
e.stdin.close(); assert e.wait()==0; os.replace(out+'.tmp.mp4',out); print('card',os.path.getsize(out))
