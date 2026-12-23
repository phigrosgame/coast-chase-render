import sys,numpy as np,pickle; sys.path.insert(0,'/home/claude/coast-chase-render/src')
# outline points of the crushed car, taken from the renderer's own geometry
b=np.memmap('/home/claude/chase/r2/s1.scene',np.uint8,'r'); S=pickle.load(open('/home/claude/chase/r2/ex1/scene.pkl','rb')); P=np.concatenate([np.asarray(S['meshes'][k][0]) for k in('@rival','@rv_hood','@rv_doorL','@rv_doorR')]).astype(float)
y=P[:,1]; t=np.clip(y+2.42,0,2.1); P[:,1]=y+.80*(1-t/2.1)**2                         # front pushed in
z=P[:,2]; k=(z>.75); P[k,2]-=.16*np.clip((z[k]-.75)/.4,0,1)                             # roof pressed down
W=[]
import film
o=film.Out('/home/claude/coast-chase-render/data/scene.idx')
for w in('rv_WheelFrontR','rv_WheelRearL','rv_WheelRearR'):
    c=np.array(o.i['groups'][w]['offset']); c=c+[0,.42 if 'Front' in w else 0,.04]
    for a in np.linspace(0,2*np.pi,12,endpoint=False):
        for dx in(-.12,.12): W.append(c+[dx,.365*np.cos(a),.365*np.sin(a)])
Q=np.concatenate([P,np.array(W)]); n=130; i=np.arange(n)+.5; ph=np.arccos(1-2*i/n); th=np.pi*(1+5**.5)*i; d=np.stack([np.cos(th)*np.sin(ph),np.sin(th)*np.sin(ph),np.cos(ph)],1); s=np.unique(np.argmax(Q@d.T,0)); H=Q[s]; keep=[0]
for j in range(1,len(H)):
    if min(np.linalg.norm(H[j]-H[q]) for q in keep)>.12: keep.append(j)
H=H[keep]; print(len(H),H.min(0).round(2),H.max(0).round(2)); np.save('hull.npy',H)
