def rest(objs,root):                                 # remember where every point sits on the parked car, so paint details ride along with it
    bpy.context.view_layer.update(); R=root.matrix_world.inverted()
    for o in objs:
        if o.type!='MESH': continue
        if o.data.users>1: o.data=o.data.copy()
        me=o.data; n=len(me.vertices); q=np.empty(n*3,np.float32); me.vertices.foreach_get('co',q); M=np.array(R@o.matrix_world,np.float32); q=q.reshape(-1,3)@M[:3,:3].T+M[:3,3]; a=me.attributes.new('rest','FLOAT_VECTOR','POINT'); a.data.foreach_set('vector',q.astype(np.float32).ravel())
def decals(g,oc,ox,oy,oz,sn,c):
    ax=g.m2('ABSOLUTE',sn[0]); sx=g.n('Math',operation='SIGN'); g.link(ox,sx.inputs[0])
    u=g.m2('ADD',g.m2('MULTIPLY',g.m2('MULTIPLY',oy,1/5.4),sx.outputs[0]),.5); v=g.m2('MULTIPLY',oz,1/1.35); cb=g.n('CombineXYZ'); g.link(u,cb.inputs[0]); g.link(v,cb.inputs[1]); t=g.n('TexImage',image=img(HERE+'side.png'),extension='CLIP',interpolation='Cubic'); g.link(cb.outputs[0],t.inputs[0]); f=g.m2('MULTIPLY',t.outputs['Alpha'],g.ss(ax,.45,.60)); c=g.mix(f,c,t.outputs['Color'])
    cb=g.n('CombineXYZ'); g.link(g.m2('ADD',g.m2('MULTIPLY',ox,1/2.2),.5),cb.inputs[0]); g.link(g.m2('ADD',g.m2('MULTIPLY',oy,-1/5.4),.5),cb.inputs[1]); t2=g.n('TexImage',image=img(HERE+'top.png'),extension='CLIP',interpolation='Cubic'); g.link(cb.outputs[0],t2.inputs[0]); f2=g.m2('MULTIPLY',t2.outputs['Alpha'],g.ss(sn[2],.55,.75)); c=g.mix(f2,c,t2.outputs['Color']); return c,g.m2('MAXIMUM',f,f2)
# ------------------------------------------------- cars
def carpaint(name,col,flake,root,livery=True,dirt=1.0,met=.85):
    g=N(name); oc=g.n('Attribute',attribute_name='rest').outputs['Vector']; sp=g.n('SeparateXYZ'); g.link(oc,sp.inputs[0]); ox,oy,oz=sp.outputs; nn=g.n('NewGeometry').outputs['Normal']; vt=g.n('VectorTransform',vector_type='NORMAL',convert_from='WORLD',convert_to='OBJECT'); g.link(nn,vt.inputs[0]); sn=g.n('SeparateXYZ'); g.link(vt.outputs[0],sn.inputs[0])
    lw=g.n('LayerWeight'); lw.inputs[0].default_value=.35; c=g.mix(lw.outputs['Facing'],col,tuple(x*.30 for x in col[:3])+(1,)); vo=g.n('TexVoronoi'); g.link(oc,vo.inputs['Vector']); vo.inputs['Scale'].default_value=900; fl=g.sep(vo.outputs['Color']); c=g.mix(g.ss(fl[0],.80,1.0,0,.35),c,flake); metal=met; rough=.27
    if livery: c,f=decals(g,oc,ox,oy,oz,sn.outputs,c); metal=g.m2('MULTIPLY',g.m2('SUBTRACT',1,f),met)
    wetdirt(g,oc,oz,oy,c,metal,rough,dirt); return g.m
def wetdirt(g,oc,oz,oy,c,metal,rough,dirt,beads=1.0,coat=1.0):
    # grime thrown up by the wheels: heavier low down and behind each wheel
    n1_=g.noise(g.map(oc,(1,.45,1.2)),5.5,6,.68); n2_=g.noise(g.map(oc,(1,.12,1)),26,3,.6); low=g.ss(oz,.50,.08); d=g.m2('MULTIPLY',g.ss(g.m2('ADD',g.m2('ADD',g.m2('MULTIPLY',n1_,.75),g.m2('MULTIPLY',n2_,.30)),g.m2('MULTIPLY',low,.42)),.72,1.02),dirt*.85); thin=g.m2('MULTIPLY',g.ss(n1_,.45,.80),.05*dirt); d=g.m2('MAXIMUM',d,thin)
    c=g.mix(d,c,(.050,.040,.031,1)); g.link(c,g.b.inputs['Base Color']); g.link(g.m2('MULTIPLY',metal,g.m2('SUBTRACT',1,d)),g.b.inputs['Metallic']); g.link(g.mixf(d,rough,.62),g.b.inputs['Roughness'])
    im=img(HERE+'beads.png',True); t=g.n('TexImage',image=im,projection='BOX',projection_blend=.25); g.link(g.map(oc,(1/.22,)*3),t.inputs[0]); t2=g.n('TexImage',image=im,projection='BOX',projection_blend=.25); g.link(g.map(oc,(1/.47,)*3,(.3,.2,.6)),t2.inputs[0]); hh=g.m2('MAXIMUM',t.outputs[0],g.m2('MULTIPLY',t2.outputs[0],1.6)); b=g.n('Bump'); b.inputs['Strength'].default_value=1; b.inputs['Distance'].default_value=.0010*beads; g.link(hh,b.inputs['Height']); op=g.n('Bump'); op.inputs['Strength'].default_value=1; op.inputs['Distance'].default_value=.00005; g.link(g.noise(oc,170,2),op.inputs['Height']); g.link(op.outputs[0],b.inputs['Normal'])
    g.link(b.outputs[0],g.b.inputs['Coat Normal']); g.link(g.m2('MULTIPLY',g.m2('SUBTRACT',1,g.m2('MULTIPLY',d,.75)),coat),g.b.inputs['Coat Weight']); g.link(g.mixf(d,.02,.30),g.b.inputs['Coat Roughness']); g.b.inputs['Coat IOR'].default_value=1.5
def grimy(m,root,dirt=1.0,beads=1.0,coat=None,rough=None,col=None,livery=False):
    # keep the imported look, add rain and grime
    t=m.node_tree; b=next(n for n in t.nodes if n.type=='BSDF_PRINCIPLED'); g=N.__new__(N); g.m=m; g.t=t; g.b=b; oc=g.n('Attribute',attribute_name='rest').outputs['Vector']; sp=g.n('SeparateXYZ'); g.link(oc,sp.inputs[0]); i=b.inputs['Base Color']; c=i.links[0].from_socket if i.is_linked else tuple(col or i.default_value); i=b.inputs['Metallic']; me=i.links[0].from_socket if i.is_linked else i.default_value; i=b.inputs['Roughness']; r=i.links[0].from_socket if i.is_linked else (rough if rough is not None else i.default_value)
    if livery:
        nn=g.n('NewGeometry').outputs['Normal']; vt=g.n('VectorTransform',vector_type='NORMAL',convert_from='WORLD',convert_to='OBJECT'); g.link(nn,vt.inputs[0]); sn=g.n('SeparateXYZ'); g.link(vt.outputs[0],sn.inputs[0]); c,f=decals(g,oc,sp.outputs[0],sp.outputs[1],sp.outputs[2],sn.outputs,c); me=g.m2('MULTIPLY',g.m2('SUBTRACT',1,f),me)
    wetdirt(g,oc,sp.outputs[2],sp.outputs[1],c,me,r,dirt,beads,coat if coat is not None else max(b.inputs['Coat Weight'].default_value,.6))
def window(name,root,tint=(.58,.62,.63,1)):
    g=N(name); oc=g.n('Attribute',attribute_name='rest').outputs['Vector']; im=img(HERE+'beads.png',True); t=g.n('TexImage',image=im,projection='BOX',projection_blend=.25); g.link(g.map(oc,(1/.22,)*3),t.inputs[0]); t2=g.n('TexImage',image=im,projection='BOX',projection_blend=.25); g.link(g.map(oc,(1/.40,)*3,(.3,.2,.6)),t2.inputs[0]); b=g.n('Bump'); b.inputs['Strength'].default_value=1; b.inputs['Distance'].default_value=.0022; g.link(g.m2('MULTIPLY',t2.outputs[0],1.0),b.inputs['Height'])
    fr=g.n('Fresnel'); fr.inputs[0].default_value=1.5; g.link(b.outputs[0],fr.inputs[1]); gl=g.n('BsdfAnisotropic'); gl.inputs['Roughness'].default_value=.015; g.link(b.outputs[0],gl.inputs['Normal']); tr=g.n('BsdfTransparent'); tr.inputs[0].default_value=tint; mx=g.n('MixShader'); g.link(fr.outputs[0],mx.inputs[0]); g.link(tr.outputs[0],mx.inputs[1]); g.link(gl.outputs[0],mx.inputs[2]); g.link(mx.outputs[0],g.out.inputs[0]); return g.m
def glow(name,col,st): g=N(name); g.b.inputs['Base Color'].default_value=(.02,.02,.02,1); g.b.inputs['Emission Color'].default_value=col; g.b.inputs['Emission Strength'].default_value=st; g.b.inputs['Roughness'].default_value=.1; return g.m
def spot(root,loc,d,power,size,blend,col=(1,.96,.90),r=.05):
    l=bpy.data.lights.new('s','SPOT'); l.energy=power; l.spot_size=size; l.spot_blend=blend; l.color=col; l.shadow_soft_size=r; o=bpy.data.objects.new('s',l); S.collection.objects.link(o); o.parent=root; o.location=loc; o.rotation_euler=V(d).to_track_quat('-Z','Y').to_euler(); return o
def spin(o,ang,steer=0):
    o.rotation_mode='XYZ'; e0=0.0
    for f,k in ((0,-1),(2,1)): o.rotation_euler=(e0+k*ang,0,steer); o.keyframe_insert('rotation_euler',frame=f)
    lin(o); o.cycles.use_motion_blur=True; o.cycles.motion_steps=4
def lin(o):
    for fc in fcurves(o):
        for k in fc.keyframe_points: k.interpolation='LINEAR'
def fcurves(o):
    a=o.animation_data.action
    try: return list(a.fcurves)
    except Exception: pass
    r=[]
    for la in a.layers:
        for st in la.strips:
            for cb in st.channelbags: r+=list(cb.fcurves)
    return r
def drive(o,p,d,rot,speed):                          # straight motion through the exposure
    st=speed/FPS
    for f,k in ((0,-1),(2,1)): o.location=p+V(d)*st*k; o.keyframe_insert('location',frame=f)
    o.rotation_euler=rot; lin(o)
# ---- hero
hero=bpy.data.objects.new('hero',None); S.collection.objects.link(hero); P=load(HQ+'a/strix_gt7_hero.dec.glb')
for o in list(P):
    if o.name.startswith('badge'): bpy.data.objects.remove(o); P.remove(o)
for o in P:
    if o.parent is None: o.parent=hero
M={m.name.split('.')[0]:m for o in P if o.type=='MESH' for m in o.data.materials}
RED=(.33,.012,.010,1)
pm_=carpaint('hero_paint',tuple(float(x) for x in os.environ.get('HCOL','.42,.018,.012').split(','))+(1,),(.9,.30,.20,1),hero); sm_=carpaint('hero_second',(.010,.011,.013,1),(.12,.12,.13,1),hero,True,.6,.35)
gm=window('hero_glass',hero)
swap={'paint':pm_,'CarPaintSecondary':sm_,'glass':gm,'headlight_lens':glow('beam',(1,.95,.88,1),520),'taillight':glow('tail',(1,.018,.008,1),26),'ReverseLight':glow('rev',(1,.6,.3,1),1.2)}
for o in P:
    if o.type!='MESH': continue
    for i,m in enumerate(o.data.materials):
        k=m.name.split('.')[0]
        if k in swap: o.data.materials[i]=swap[k]
for k,kw in {'CarbonFibre':dict(dirt=.7,coat=1.,livery=True),'CarbonFibreChassis':dict(dirt=1.3,coat=.5),'TireTread':dict(dirt=.5,coat=.35,beads=0),'RimMain':dict(dirt=.8,coat=.3,rough=.22),'RimSecondary':dict(dirt=.8,coat=.3,rough=.25),'RimAccent':dict(dirt=.6,coat=.6,rough=.28,col=(.05,.05,.055,1)),'BlackPlastic':dict(dirt=1.2,coat=.4,rough=.5)}.items():
    if k in M: grimy(M[k],hero,**kw)
rest(P,hero)
WH={o.name.split('.')[0]:o for o in P if o.type=='EMPTY' and o.name.startswith('wheel_')}; print('## wheels',{k:tuple(round(x,2) for x in o.matrix_world.translation) for k,o in WH.items()},[tuple(o.rotation_euler) if o.rotation_mode=='XYZ' else tuple(o.rotation_quaternion) for o in WH.values()])
ang=SPEED/.345/FPS; steer=float(os.environ.get('STEER','.10'))
for k,o in WH.items(): spin(o,ang,steer if k in('wheel_FL','wheel_FR') else 0)
# driver: helmet, visor, shoulders
hm=N('helmet'); hm.b.inputs['Base Color'].default_value=(.75,.74,.70,1); hm.b.inputs['Coat Weight'].default_value=1; vs=N('visor'); vs.b.inputs['Base Color'].default_value=(.01,.01,.012,1); vs.b.inputs['Roughness'].default_value=.05; su=N('suit'); su.b.inputs['Base Color'].default_value=(.02,.02,.025,1); su.b.inputs['Roughness'].default_value=.8
def ball(loc,sc,mat,par):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=48,ring_count=24,radius=1); o=bpy.context.object; o.scale=sc; o.location=loc; o.parent=par; o.data.materials.append(mat); o.data.polygons.foreach_set('use_smooth',np.ones(len(o.data.polygons),bool)); return o
ball((.36,.20,.93),(.125,.150,.135),hm.m,hero); ball((.36,.145,.935),(.108,.118,.055),vs.m,hero); ball((.36,.26,.62),(.235,.14,.22),su.m,hero)
for sx in(-1,1): spot(hero,(sx*.735,-2.12,.555),(0,-1,-.055),900,1.1,.9)
# ---- pursuer: black, with narrow light bars
riv=bpy.data.objects.new('rival',None); S.collection.objects.link(riv); Q=load('/home/claude/chase/dl/CarConcept.glb'); Rw=.384
for o in list(Q):
    if o.name.startswith('License') or 'Emblem' in o.name: bpy.data.objects.remove(o); Q.remove(o)
for o in Q:
    if o.parent is None: o.parent=riv
wh={o.name:o for o in Q if o.name in('WheelFrontL','WheelFrontR','WheelRearL','WheelRearR')}
for k,o in wh.items(): print('## rival wheel',k,o.type,[round(v,3) for v in o.matrix_world.translation],[round(v,2) for v in o.matrix_world.to_euler()],o.parent.name)
bpy.context.view_layer.update(); RM={m.name:m for o in Q if o.type=='MESH' for m in o.data.materials}
for m in RM.values():
    b=next((n for n in m.node_tree.nodes if n.type=='BSDF_PRINCIPLED'),None)
    if b and m.name not in('Headlight','Brakelight'):
        for l in list(b.inputs['Emission Color'].links): m.node_tree.links.remove(l)
        b.inputs['Emission Strength'].default_value=0
bp=carpaint('rival_paint',(.012,.013,.016,1),(.16,.17,.19,1),riv,False,.9,.55); rg=window('rival_glass',riv,(.16,.17,.18,1)); rh=glow('rival_head',(.86,.93,1,1),190); rt=glow('rival_tail',(1,.02,.01,1),20); ts=N('sidewall'); ts.b.inputs['Base Color'].default_value=(.010,.010,.011,1); ts.b.inputs['Roughness'].default_value=.5
sw={'Paint 1 Carmine':bp,'Glass':rg,'Headlight':rh,'Brakelight':rt,'Tireside':ts.m}
for o in Q:
    if o.type!='MESH': continue
    for i,m in enumerate(o.data.materials):
        if m.name in sw: o.data.materials[i]=sw[m.name]
for k,kw in {'Paint 2 Carmine':dict(dirt=1.2,coat=.4,rough=.42),'Tiretread':dict(dirt=.5,coat=.3,beads=0),'Rim1':dict(dirt=.7,coat=.4),'Rim2':dict(dirt=.7,coat=.3,rough=.2,col=(.10,.10,.11,1))}.items():
    if k in RM: grimy(RM[k],riv,**kw)
for k,o in wh.items():
    l=o.matrix_world.translation.copy(); e=bpy.data.objects.new('rv_'+k,None); S.collection.objects.link(e); e.parent=riv; e.location=l; sgn=1 if l.x>0 else -1; ch=[c for c in Q if c.parent==o]; rot0=o.matrix_world.to_euler()
    for c in ([o] if o.type=='MESH' else [])+ch:
        mw=o.matrix_world.inverted()@c.matrix_world; c.parent=e; c.matrix_parent_inverse=mathutils.Matrix(); c.matrix_basis=mathutils.Matrix.Rotation(0,4,'Z')@(mathutils.Matrix.Rotation(math.pi if (abs(rot0.z)>2) else 0,4,'Z'))@mw
    spin(e,SPEED/Rw/FPS,0); riv['zc']=min(riv.get('zc',9.),l.z)
rest(Q,riv); print('## rival ground',riv['zc']-Rw)
for o in Q:
    if o.parent==riv: o.location.z-=(riv['zc']-Rw)
for o in S.collection.objects:
    if o.name.startswith('rv_Wheel'): o.location.z-=(riv['zc']-Rw)
for sx in(-1,1): spot(riv,(sx*.62,-2.22,.66),(0,-1,-.045),1100,1.0,.9,(.86,.93,1))

# ---- rear dress of the black car: light bar, twin exhausts, diffuser fins, plate, louvres
from mathutils.bvhtree import BVHTree
_dg=bpy.context.evaluated_depsgraph_get(); _vs=[];_fs=[]
for o in Q:
    if o.type=='MESH' and any(k in o.name for k in('BodyRearPanels','BodyPanelsColor2','BodyTaillightsPanels','BodyRearwindow')):
        M_=riv.matrix_world.inverted()@o.matrix_world; b=len(_vs); _vs+=[M_@v.co for v in o.data.vertices]; _fs+=[tuple(b+i for i in p.vertices) for p in o.data.polygons]
_bv=BVHTree.FromPolygons(_vs,_fs)
def back(x,z): h=_bv.ray_cast(V((x,6,z)),V((0,-1,0))); return (h[0],h[1]) if h[0] is not None else (V((x,1.9,z)),V((0,1,0)))
def part(name,co,fa,mat,smooth=False): me=bpy.data.meshes.new(name); me.from_pydata([tuple(c) for c in co],[],fa); me.materials.append(mat); me.polygons.foreach_set('use_smooth',np.full(len(me.polygons),smooth)); o=bpy.data.objects.new(name,me); S.collection.objects.link(o); o.parent=riv; return o
rbar=glow('rival_bar',(1,.02,.01,1),14); blk=N('trim_black'); blk.b.inputs['Base Color'].default_value=(.006,.006,.007,1); blk.b.inputs['Roughness'].default_value=.35; chm=N('trim_steel'); chm.b.inputs['Base Color'].default_value=(.55,.54,.52,1); chm.b.inputs['Metallic'].default_value=1; chm.b.inputs['Roughness'].default_value=.18; pl=N('plate'); pl.b.inputs['Base Color'].default_value=(.70,.70,.66,1)
co=[];fa=[]
for i in range(41):
    x=-.40+.80*i/40; z=.905-.02*(x/.4)**2
    for dz in(-.0055,.0055): p,n_=back(x,z+dz); co.append(p+n_*.006)
for i in range(40): fa.append((2*i,2*i+2,2*i+3,2*i+1))
part('BodyRearLightbar',co,fa,rbar.m if hasattr(rbar,'m') else rbar)
def tube(cx,cz,r0,r1,y0,y1,mat,name,cap=None):
    co=[];fa=[];k=28; prof=[(r0*.80,y1-.10),(r0*.86,y1-.002),(r0*.93,y1),(r0,y1-.004),(r1,y0)]
    for r_,y_ in prof:
        for i in range(k): a=2*math.pi*i/k; co.append((cx+r_*math.cos(a),y_,cz+r_*math.sin(a)))
    for j in range(len(prof)-1):
        for i in range(k): fa.append((j*k+i,j*k+(i+1)%k,(j+1)*k+(i+1)%k,(j+1)*k+i))
    part(name,co,fa,mat,True); part(name+'c',[(cx+r0*.80*math.cos(2*math.pi*i/k),y1-.10,cz+r0*.80*math.sin(2*math.pi*i/k)) for i in range(k)],[tuple(range(k))],blk.m)
for sx in(-1,1):
    for j,x in enumerate((.36,.48)): tube(sx*x,.315,.050,.047,1.70,1.965,chm.m,'BodyRearPipe%d%d'%(sx,j))
for i in range(7):
    x=(i-3)*.165; t=.006; y0,y1=1.55,1.955; z0,z1=.105,.245; co=[(x+dx,y,z) for dx in(-t,t) for y,z in((y0,z0+.05),(y1,z0),(y1,z1),(y0,z1))]; part('BodyRearFin%d'%i,co,[(0,1,2,3),(7,6,5,4),(0,4,5,1),(1,5,6,2),(2,6,7,3)],blk.m)
def slab(x0,x1,z0,z1,lift,mat,name,nx=12,nz=3):
    co=[];fa=[]
    for j in range(nz+1):
        for i in range(nx+1): p,n_=back(x0+(x1-x0)*i/nx,z0+(z1-z0)*j/nz); co.append(p+n_*lift)
    for j in range(nz):
        for i in range(nx): a=j*(nx+1)+i; fa.append((a,a+1,a+nx+2,a+nx+1))
    return part(name,co,fa,mat,True)
slab(-.21,.21,.44,.565,.004,blk.m,'BodyRearRecess'); slab(-.175,.175,.452,.553,.009,pl.m,'BodyRearPlate')
for k in range(4): slab(-.30,.30,.60+k*.030,.612+k*.030,.005,blk.m,'BodyRearSlat%d'%k,16,1)
for sx in(-1,1): slab(sx*.74-.11,sx*.74+.11,.56,.70,.004,blk.m,'BodyRearVent%d'%sx,8,4)
