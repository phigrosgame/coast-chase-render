# Assembles the coastal road scene from scanned rocks, photo materials and the two cars, then saves it.
import bpy, math, numpy as np, mathutils, random, os, sys
V=mathutils.Vector; HQ='/home/claude/chase/hq/'; HERE='/home/claude/chase/bl/'; rnd=random.Random(5)
bpy.ops.wm.read_factory_settings(use_empty=True); S=bpy.context.scene
R0,S0=330.0,14.0                                   # the road is straight, then bends towards the sea behind the cars
R1=270.0
def center(s):                                     # the coast curves towards the sea both ahead (s<0) and behind (s>0)
    if s>S0: a=(s-S0)/R0; return R0*(1-math.cos(a)),S0+R0*math.sin(a),a
    if s<-S0: a=(-S0-s)/R1; return R1*(1-math.cos(a)),-S0-R1*math.sin(a),-a
    return 0.0,s,0.0
def at(s,u,z=0): x,y,a=center(s); return V((x+u*math.cos(a),y-u*math.sin(a),z))
nrng=np.random.default_rng(3); NG=nrng.random((64,512))
def n1(x,y):                                        # smooth value noise for undulating ground
    xi,yi=np.floor(x).astype(int),np.floor(y).astype(int); fx,fy=x-xi,y-yi; fx=fx*fx*(3-2*fx); fy=fy*fy*(3-2*fy); g=lambda a,b:NG[a%64,b%512]
    return (g(xi,yi)*(1-fx)+g(xi+1,yi)*fx)*(1-fy)+(g(xi,yi+1)*(1-fx)+g(xi+1,yi+1)*fx)*fy
IM={}
def img(p,data=False):
    k=(p,data)
    if k not in IM:
        im=bpy.data.images.load(p,check_existing=False); im.colorspace_settings.name='Non-Color' if data else 'sRGB'; IM[k]=im
    return IM[k]
class N:                                            # tiny helper for shader graphs
    def __init__(s,name): s.m=bpy.data.materials.new(name); s.m.use_nodes=True; s.t=s.m.node_tree; s.b=next(n for n in s.t.nodes if n.type=='BSDF_PRINCIPLED'); s.out=next(n for n in s.t.nodes if n.type=='OUTPUT_MATERIAL')
    def n(s,ty,**k):
        n=s.t.nodes.new('ShaderNode'+ty)
        for a,b in k.items(): setattr(n,a,b)
        return n
    def link(s,a,b): s.t.links.new(a,b); return b.node
    def put(s,sock,v):
        if hasattr(v,'node'): s.t.links.new(v,sock)
        else: sock.default_value=v
    def m2(s,op,a,b=0,c=0,clamp=False): n=s.n('Math',operation=op,use_clamp=clamp); s.put(n.inputs[0],a); s.put(n.inputs[1],b); s.put(n.inputs[2],c); return n.outputs[0]
    def mix(s,f,a,b,ty='MIX'): n=s.n('Mix',data_type='RGBA',blend_type=ty); s.put(n.inputs[0],f); s.put(n.inputs[6],a); s.put(n.inputs[7],b); return n.outputs[2]
    def mixf(s,f,a,b): n=s.n('Mix',data_type='FLOAT'); s.put(n.inputs[0],f); s.put(n.inputs[2],a); s.put(n.inputs[3],b); return n.outputs[0]
    def ss(s,v,a,b,x=0.,y=1.): n=s.n('MapRange',interpolation_type='SMOOTHSTEP'); s.put(n.inputs[0],v); s.put(n.inputs[1],a); s.put(n.inputs[2],b); s.put(n.inputs[3],x); s.put(n.inputs[4],y); return n.outputs[0]
    def tex(s,im,uv,**k): n=s.n('TexImage',image=im,**k); s.link(uv,n.inputs[0]); return n
    def map(s,vec,sc=(1,1,1),lo=(0,0,0),ro=(0,0,0)): n=s.n('Mapping'); s.link(vec,n.inputs[0]); n.inputs['Scale'].default_value=sc; n.inputs['Location'].default_value=lo; n.inputs['Rotation'].default_value=ro; return n.outputs[0]
    def noise(s,vec,sc,det=3,rough=.55): n=s.n('TexNoise'); s.link(vec,n.inputs['Vector']); n.inputs['Scale'].default_value=sc; n.inputs['Detail'].default_value=det; n.inputs['Roughness'].default_value=rough; return n.outputs[0]
    def sep(s,c): n=s.n('SeparateColor'); s.link(c,n.inputs[0]); return n.outputs
def mesh(name,co,uv,faces,mat,smooth=True):
    me=bpy.data.meshes.new(name); me.from_pydata([tuple(c) for c in co],[],[tuple(f) for f in faces]); l=me.uv_layers.new(name='UV'); idx=np.empty(len(me.loops),np.int64); me.loops.foreach_get('vertex_index',idx); l.data.foreach_set('uv',np.asarray(uv,np.float32)[idx].ravel())
    if smooth: me.polygons.foreach_set('use_smooth',np.ones(len(me.polygons),bool))
    me.materials.append(mat); o=bpy.data.objects.new(name,me); S.collection.objects.link(o); return o
def strip(name,ss_,us,zf,mat):                       # ribbon along the road; uv in metres (across, along)
    co=[];uv=[]
    for s in ss_:
        for u in us: p=at(s,u); p.z=zf(s,u); co.append(p); uv.append((u,s))
    n=len(us); F=[(i*n+j,i*n+j+1,(i+1)*n+j+1,(i+1)*n+j) for i in range(len(ss_)-1) for j in range(n-1)]; return mesh(name,co,uv,F,mat)
# ---------------------------------------------------------------- wet asphalt
def asphalt():
    g=N('asphalt'); uvn=g.n('UVMap',uv_map='UV').outputs[0]; T='mat/asphalt_pit_lane_'; m1=g.map(uvn,(1/2.4,1/2.4,1)); m2=g.map(uvn,(1/3.3,1/3.3,1),(.37,.11,0),(0,0,1.1))
    d1=g.tex(img(HQ+T+'diff_4k.jpg'),m1).outputs[0]; d2=g.tex(img(HQ+T+'diff_4k.jpg'),m2).outputs[0]; h1=g.tex(img(HQ+T+'disp_4k.png',True),m1).outputs[0]; h2=g.tex(img(HQ+T+'disp_4k.png',True),m2).outputs[0]; r1=g.tex(img(HQ+T+'rough_4k.exr',True),m1).outputs[0]
    blend=g.ss(g.noise(uvn,.55,2),.45,.55); dif=g.mix(blend,d1,d2); hgt=g.mixf(blend,h1,h2)
    mm=g.map(uvn,(1/12,1/96,1),(.5,0,0)); A=g.sep(g.tex(img(HERE+'road_a.png',True),mm,interpolation='Cubic').outputs[0]); B=g.sep(g.tex(img(HERE+'road_b.png',True),mm,interpolation='Cubic').outputs[0]); white,yel,tar=A[0],A[1],A[2]; water,tone,patch=B[0],B[1],B[2]
    grain=g.ss(hgt,.415,.50)                                    # 0 in the gaps between the stones, 1 on their tops
    level=g.m2('ADD',g.m2('MULTIPLY',water,1.30),-.52); wetm=g.ss(g.m2('SUBTRACT',level,g.m2('MULTIPLY',grain,.45)),.0,.16)          # standing water where the level is above the stones
    hsv=g.n('HueSaturation'); g.link(dif,hsv.inputs['Color']); hsv.inputs['Saturation'].default_value=.35; val=g.m2('MULTIPLY',g.mixf(tone,.42,1.0),g.mixf(patch,1.0,.62)); g.link(val,hsv.inputs['Value'])
    col=g.mix(g.m2('MULTIPLY',white,g.mixf(grain,.45,.92)),hsv.outputs[0],(.52,.52,.49,1)); col=g.mix(g.m2('MULTIPLY',yel,g.mixf(grain,.45,.92)),col,(.60,.36,.035,1)); col=g.mix(g.m2('MULTIPLY',tar,.93),col,(.006,.006,.0065,1)); col=g.mix(wetm,col,g.mix(1.0,col,(.55,.53,.50,1),'MULTIPLY'))
    g.link(col,g.b.inputs['Base Color']); damp=g.noise(uvn,1.3,3); rb=g.m2('ADD',g.m2('MULTIPLY',r1,.30),g.mixf(damp,.10,.26)); g.link(g.mixf(g.m2('MAXIMUM',g.m2('MULTIPLY',tar,.8),wetm),rb,.17),g.b.inputs['Roughness']); g.b.inputs['IOR'].default_value=1.45
    bump=g.n('Bump'); bump.inputs['Strength'].default_value=1.0; g.link(g.m2('MULTIPLY',g.m2('SUBTRACT',1.0,g.m2('MULTIPLY',g.m2('MAXIMUM',wetm,g.m2('MULTIPLY',tar,.7)),.93)),.0125),bump.inputs['Distance']); g.link(hgt,bump.inputs['Height']); g.link(bump.outputs[0],g.b.inputs['Normal'])
    wv=g.n('Bump'); wv.inputs['Strength'].default_value=1; wv.inputs['Distance'].default_value=.0016; g.link(g.noise(uvn,9.0,3,.62),wv.inputs['Height']); g.link(g.mixf(wetm,.45,1.0),g.b.inputs['Coat Weight']); g.link(g.mixf(wetm,.17,.045),g.b.inputs['Coat Roughness']); g.b.inputs['Coat IOR'].default_value=1.33
    nm=g.n('Mix',data_type='VECTOR'); g.link(wetm,nm.inputs[0]); g.link(bump.outputs[0],nm.inputs[4]); g.link(wv.outputs[0],nm.inputs[5]); g.link(nm.outputs[1],g.b.inputs['Coat Normal']); return g.m
# ---------------------------------------------------------------- shoulder: gravel, mud and turf blended by noise
def ground(name,a,b,sa,sb,dark=.55,mixat=(.46,.60),rough=(.35,.75)):
    g=N(name); uvn=g.n('UVMap',uv_map='UV').outputs[0]; W=HQ+'git/hz/'; ma=g.map(uvn,(1/sa,1/sa,1)); mb=g.map(uvn,(1/sb,1/sb,1),(.3,.7,0),(0,0,.6)); f=g.ss(g.noise(uvn,.9,5,.65),*mixat)
    c=g.mix(f,g.tex(img(W+a+'_diff.png'),ma).outputs[0],g.tex(img(W+b+'_diff.png'),mb).outputs[0]); h=g.n('HueSaturation'); g.link(c,h.inputs['Color']); h.inputs['Value'].default_value=dark; h.inputs['Saturation'].default_value=.85; g.link(h.outputs[0],g.b.inputs['Base Color'])
    n=g.n('NormalMap'); n.inputs[0].default_value=1.3; g.link(g.mix(f,g.tex(img(W+a+'_nor.png',True),ma).outputs[0],g.tex(img(W+b+'_nor.png',True),mb).outputs[0]),n.inputs[1]); g.link(n.outputs[0],g.b.inputs['Normal']); g.link(g.ss(g.noise(uvn,.6,4),.35,.65,*rough),g.b.inputs['Roughness']); return g.m
def wet(m,dark=.6,rough=.55,sat=1.0):                # rain on imported materials: darker and shinier
    t=m.node_tree; b=next((n for n in t.nodes if n.type=='BSDF_PRINCIPLED'),None)
    for k,f in (('Base Color',dark),('Roughness',rough)):
        i=b.inputs[k]
        if i.is_linked:
            s=i.links[0].from_socket
            if k=='Base Color': n=t.nodes.new('ShaderNodeHueSaturation'); t.links.new(s,n.inputs['Color']); n.inputs['Value'].default_value=f; n.inputs['Saturation'].default_value=sat; t.links.new(n.outputs[0],i)
            else: n=t.nodes.new('ShaderNodeMath'); n.operation='MULTIPLY'; t.links.new(s,n.inputs[0]); n.inputs[1].default_value=f; t.links.new(n.outputs[0],i)
        elif k=='Roughness': i.default_value*=f
def load(p,name=None):
    a=set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=p); n=[o for o in bpy.data.objects if o not in a]; bpy.context.view_layer.update(); return n
def proto(p,**k):                                     # library object, hidden, transform applied
    n=[o for o in load(p) if o.type=='MESH']; [wet(m,**k) for m in {m for o in n for m in o.data.materials}] if k else None
    for o in n: o.data.transform(o.matrix_world); o.parent=None; o.matrix_world=mathutils.Matrix(); S.collection.objects.unlink(o) if o.name in S.collection.objects else None
    return n
def inst(me,loc,rz=0,sc=1,rx=0,ry=0,name='i'): o=bpy.data.objects.new(name,me); o.location=loc; o.rotation_euler=(rx,ry,rz); o.scale=(sc,)*3 if not hasattr(sc,'__len__') else sc; S.collection.objects.link(o); return o
