# strips of the tumbling car for several candidates, drawn as an outline from the side
import sys,numpy as np,cv2; from search import *; import re
C=[(0.588,[-9.741, -1.4, 4.375, -1.986, -7.148, -1.334]),(0.499,[-10.598, -3.337, 5.547, 0.904, -9.312, -0.39]),(0.528,[-12.334, -0.698, 7.632, 1.024, -6.086, -1.274]),(0.599,[-6.72, -1.257, 6.86, 0.606, -4.897, -1.638]),(0.569,[-10.728, -2.515, 6.6, 2.345, -7.221, -4.408]),(0.489,[-12.224, -1.809, 6.333, 2.206, -7.942, -1.878]),(0.466,[-12.888, -1.499, 6.52, 1.415, -8.408, -1.353])]
rows=[]
for mu,k in C:
    o=run(k,T=4.6,mu=mu); t,s,u=info(o); im=np.full((260,2300,3),245,np.uint8); f0=lambda S_,z:(int((-S_-124)*25),int(230-z*45)); cv2.line(im,f0(-124,0),f0(-216,0),(120,120,120),1)
    for q in np.arange(0,4.4,.12):
        i=int(q*400); 
        if i>=len(o): break
        w,x,y,z=o[i,3:7]; R=np.array([[1-2*(y*y+z*z),2*(x*y-w*z),2*(x*z+w*y)],[2*(x*y+w*z),1-2*(x*x+z*z),2*(y*z-w*x)],[2*(x*z-w*y),2*(y*z+w*x),1-2*(x*x+y*y)]]); W=B@R.T+o[i,:3]; q2=np.array([f0(f.su(a,b)[0],c) for a,b,c in W]); h=cv2.convexHull(q2.astype(np.int32)); top=R[2,2]; col=(int(60+150*(top<0)),60,int(60+150*(top>0))); cv2.polylines(im,[h],True,col,1,cv2.LINE_AA); n=R@np.array([0,-2.0,0])+o[i,:3]; cv2.circle(im,f0(f.su(n[0],n[1])[0],n[2]),3,(0,140,255),-1)
    j=np.argmax(s<=-205.3); cv2.putText(im,'mu %.3f k %s  hit t %.2f v %.1f u %.1f   umax %.1f'%(mu,k,t[j],np.linalg.norm(o[j,7:10]),u[j],u[:j].min()),(6,16),0,.45,(0,0,0),1,cv2.LINE_AA); rows.append(im)
cv2.imwrite('pick.png',np.vstack(rows))
