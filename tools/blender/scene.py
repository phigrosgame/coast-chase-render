import sys; sys.argv=[a for a in sys.argv]; exec(open('/home/claude/chase/bl/build.py').read())
import time; t0=time.time(); log=lambda *a: print('##',round(time.time()-t0,1),*a,flush=True)
SPEED=58.0; FPS=24.0; SH=float(os.environ.get('SHUTTER','.30'))                # metres per second; shutter as a share of the frame
# ------------------------------------------------- road and verges
def zroad(s,u): return -.018*abs(u)+.012*(float(n1(np.float64(u*.45+9),np.float64(s*.30+40)))-.5)
SV=[-300+.4*i for i in range(int(590/.4))]
strip('road',SV,np.linspace(-4.95,4.95,23),zroad,asphalt())
def zL(s,u): a=-u-4.95; return zroad(s,-4.95)-.02-.26*math.exp(-((a-1.25)/.55)**2)+max(0,a-1.9)*.42+.10*(float(n1(np.float64(u*1.3),np.float64(s*1.1)))-.5)*min(1,a*2)+.03*(float(n1(np.float64(u*5),np.float64(s*5)))-.5)*min(1,a*3)
def zR(s,u): a=u-4.95; return zroad(s,4.95)-.02-.02*a-max(0,a-1.7)*.62-max(0,a-3.2)*.35+.12*(float(n1(np.float64(u*1.1+20),np.float64(s*.9)))-.5)*min(1,max(0,a-.8)*2)+.03*(float(n1(np.float64(u*5),np.float64(s*5+9)))-.5)*min(1,a*3)
SG=[-300+.35*i for i in range(int(590/.35))]
shoulder=ground('shoulder','gravel_road','forest_ground_04',2.0,2.6,.30,(.47,.58),(.22,.60)); bank=ground('bank','aerial_grass_rock','gravel_road',4.0,3.0,.40,(.50,.62),(.45,.85))
strip('vergeL',SG,-np.concatenate([np.linspace(4.95,8,22),np.linspace(8.3,14,14)]),zL,shoulder); strip('vergeR',SG,np.concatenate([np.linspace(4.95,8,20),np.linspace(8.3,24,30)]),zR,bank); log('road')
# ------------------------------------------------- cliff on the land side, rocks towards the sea
c2=proto(HQ+'scan/coastal_cliff_02/coastal_cliff_02.gltf',dark=.50,rough=.62,sat=.85)[0].data; c4=proto(HQ+'scan/coastal_cliff_04/coastal_cliff_04.gltf',dark=.52,rough=.62,sat=.85)[0].data
def cliff(me,s,u,sc,z=-.6,flip=0,tilt=0): x,y,a=center(s); return inst(me,at(s,u,z),math.pi/2-a+flip,sc,tilt)
for s,u,sc,z,t,f in [(-30,-13.4,1.45,-.9,.06,0),(20,-13.2,1.25,-1.0,.05,0),(66,-14.6,1.55,-1.3,.07,0),(118,-15.0,1.75,-1.5,.05,0),(176,-16.2,2.0,-1.6,.06,0),(240,-17.5,2.3,-1.8,.05,0),(-80,-14.2,1.55,-1.2,.05,0),(-134,-15.0,1.75,-1.4,.06,0),(-196,-16.0,2.0,-1.5,.05,0),(-262,-17.2,2.2,-1.7,.05,0)]: cliff(c2,s,u,sc,z,f,t)
for s,u,sc,z in [(44,-21.5,1.25,-.9),(150,-24,1.6,-1.2),(262,-28,2.0,-1.4),(-108,-22,1.4,-1.0),(-225,-25,1.8,-1.3)]: cliff(c4,s,u,sc,z,0,.03)
for s,u,sc,z in [(-10,-19.5,1.9,6.5),(48,-21,2.1,7.5),(104,-23,2.4,9),(170,-25,2.8,11),(240,-28,3.2,12),(-64,-20.5,2.2,7.5),(-126,-23,2.5,9.5),(-190,-25,2.8,11),(-262,-28,3.2,12)]: cliff(c2,s,u,sc,z,0,.16)
hill=ground('hill','aerial_grass_rock','cliff_side',9.0,11.0,.40,(.50,.62),(.6,.9))
def zH(s,u): a=-u-21; g=lambda f,o: float(n1(np.float64(u*f+o),np.float64(s*f+o*3)))-.5; return 8+max(0,a)**.93*.62+a*.10+10*g(.022,3)*min(1,a/25)+5*g(.06,9)*min(1,a/15)+1.8*g(.19,5)+.7*g(.6,7) if a>0 else 6+a*2
strip('hill',[-330+2.5*i for i in range(300)],-np.concatenate([np.linspace(18,60,34),np.linspace(63,330,46)]),zH,hill)
bo=proto(HQ+'env/boulder_01.glb',dark=.42,rough=.6,sat=.6)[0].data; clr=proto(HQ+'env/coast_land_rocks_02.glb',dark=.42,rough=.6,sat=.6)[0].data; cr3=proto(HQ+'scan/coast_rocks_03/coast_rocks_03.gltf',dark=.55,rough=.6)[0].data
for i in range(130): s=rnd.uniform(-160,220); u=-rnd.uniform(7.0,9.3); k=rnd.uniform(.12,.55)*rnd.choice([1,1,.5]); inst(bo,at(s,u,zL(s,u)-.12*k),rnd.uniform(0,6),k,rnd.uniform(-.5,.5),rnd.uniform(-.5,.5))
for i in range(200): s=rnd.uniform(-80,120); u=rnd.choice([-1,1])*rnd.uniform(5.1,6.9); k=rnd.uniform(.02,.09); inst(bo,at(s,u,(zL if u<0 else zR)(s,u)),rnd.uniform(0,6),k,rnd.uniform(-1,1),rnd.uniform(-1,1))
for i in range(48): s=-260+i*11; inst(clr,at(s,14+rnd.uniform(-2,3),zR(s,14)-.4),rnd.uniform(0,6),rnd.uniform(.6,1.3))
for i in range(24): s=-290+i*24; inst(cr3,at(s,33+rnd.uniform(-3,3),-10.6),rnd.uniform(0,6),1.2)
log('rocks')
# ------------------------------------------------- grass and shrubs
gr=[o.data for o in proto(HQ+'scan/grass_medium_02/grass_medium_02.gltf',dark=.62,rough=.7)]
def alpha_png(m,p):
    t=m.node_tree; b=next(n for n in t.nodes if n.type=='BSDF_PRINCIPLED'); i=t.nodes.new('ShaderNodeTexImage'); i.image=bpy.data.images.load(p); t.links.new(i.outputs['Alpha'],b.inputs['Alpha'])
sh=[o for o in proto(HQ+'env/wild_rooibos_bush.glb',dark=.75,rough=.7)]
for m in {m for o in sh for m in o.data.materials}:
    if 'leaves' in m.name or 'twigs' in m.name: alpha_png(m,HQ+'env/wild_rooibos_bush_rgba.png')
shm=[]
for o in sh: me=o.data; c=np.empty(len(me.vertices)*3,np.float32); me.vertices.foreach_get('co',c); c=c.reshape(-1,3); me.transform(mathutils.Matrix.Translation((-c[:,0].mean(),-c[:,1].mean(),-c[:,2].min()))); shm.append(me)
grc=[]
for me in gr: c=np.empty(len(me.vertices)*3,np.float32); me.vertices.foreach_get('co',c); c=c.reshape(-1,3); b=c[c[:,2]<c[:,2].min()+.03]; me.transform(mathutils.Matrix.Translation((-b[:,0].mean(),-b[:,1].mean(),-c[:,2].min()))); grc.append(me)
def tuft(s,u,z,k): inst(rnd.choice(grc),at(s,u,z),rnd.uniform(0,6.3),k,rnd.uniform(-.2,.2),rnd.uniform(-.2,.2))
ss_=lambda v: max(0,min(1,(v-.38)/.25))
def clump(s0,u): return float(n1(np.float64(s0*.45),np.float64(u*1.2+3)))
for i in range(8600):
    s=rnd.uniform(-110,150)*(rnd.random()**.35); u=rnd.uniform(5.25,8.6)
    if rnd.random()<ss_(clump(s,u)): tuft(s,u,zR(s,u)-.02,rnd.uniform(.7,1.7))
for i in range(7000):
    s=rnd.uniform(-110,150)*(rnd.random()**.35); u=-rnd.uniform(5.3,9.4)
    if rnd.random()<ss_(clump(s+50,u)): tuft(s,u,zL(s,u)-.02,rnd.uniform(.7,1.6))
for i in range(560):
    sd=rnd.random()<.55; s=rnd.uniform(-170,170); u=rnd.uniform(7.0,12) if sd else -rnd.uniform(7.2,9.6)
    if clump(s,u)>.45: inst(rnd.choice(shm),at(s,u,(zR if sd else zL)(s,u)-.03),rnd.uniform(0,6.3),rnd.uniform(1.2,2.6))
for i in range(4600):
    s=rnd.uniform(-300,330); u=-(19+rnd.random()**1.6*210); g=clump(s*.16,u*.05)
    if g>.40 and rnd.random()<(g-.30)*2.6: inst(rnd.choice(shm[:3]),at(s,u,zH(s,u)-.25),rnd.uniform(0,6.3),rnd.uniform(2.5,6.5)*(1+max(0,-u-60)/160),rnd.uniform(-.15,.15),rnd.uniform(-.15,.15))
for i in range(760):
    s=rnd.uniform(-240,220); u=-rnd.uniform(15.5,21); inst(rnd.choice(shm),at(s,u,zH(s,-21.5)+rnd.uniform(-1.5,.8)),rnd.uniform(0,6.3),rnd.uniform(1.5,3.6))
log('plants')
# ------------------------------------------------- guard rail, delineators, poles and wires
gd=proto(HQ+'env/guardrail_cc0.glb',dark=.62,rough=.55)
for i in range(-24,24):
    s=i*12.0; x,y,a=center(s)
    for o in gd: inst(o.data,at(s,5.95,zR(s,5.95)-.02),-math.pi/2-a)
yb=N('board'); tcb=yb.n('TexCoord').outputs['Generated']; sb=yb.n('SeparateXYZ'); yb.link(tcb,sb.inputs[0]); q=yb.m2('ADD',yb.m2('MULTIPLY',sb.outputs[0],1.6),yb.m2('ABSOLUTE',yb.m2('SUBTRACT',sb.outputs[2],.5))); yb.link(yb.mix(yb.ss(yb.m2('FRACT',q),.49,.51),(.55,.36,.02,1),(.012,.012,.012,1)),yb.b.inputs['Base Color']); yb.b.inputs['Roughness'].default_value=.35; yb.b.inputs['Coat Weight'].default_value=.6
stl=N('steelpost'); stl.b.inputs['Base Color'].default_value=(.30,.31,.32,1); stl.b.inputs['Metallic'].default_value=.9; stl.b.inputs['Roughness'].default_value=.42
def box(sc,mat): bpy.ops.mesh.primitive_cube_add(size=1); o=bpy.context.object; o.scale=sc; bpy.ops.object.transform_apply(scale=True); o.data.materials.append(mat); me=o.data; bpy.data.objects.remove(o); return me
bd=box((.75,.02,.90),yb.m); ps=box((.05,.05,2.2),stl.m); wp=N('post'); wp.b.inputs['Base Color'].default_value=(.62,.62,.60,1); wp.b.inputs['Roughness'].default_value=.4; dl=box((.11,.04,1.0),wp.m); bk=N('band'); bk.b.inputs['Base Color'].default_value=(.01,.01,.01,1); db=box((.114,.044,.20),bk.m)
for i in list(range(6))+list(range(-12,-4)): s=34+i*15; x,y,a=center(s); inst(ps,at(s,-6.2,.9),-a); inst(bd,at(s-.05,-6.2,1.65),-a)
for i in range(-20,16): s=6+i*12; x,y,a=center(s); inst(dl,at(s,-5.55,.38),-a,1,.03,rnd.uniform(-.05,.05)); inst(db,at(s,-5.55,.72),-a,1,.03)
refl=N('reflector'); refl.b.inputs['Base Color'].default_value=(.9,.30,.02,1); refl.b.inputs['Roughness'].default_value=.12; refl.b.inputs['Coat Weight'].default_value=1; refl.b.inputs['Emission Color'].default_value=(1,.35,.03,1); refl.b.inputs['Emission Strength'].default_value=.6
bpy.ops.mesh.primitive_cube_add(size=1); rb=bpy.context.object; rb.scale=(.015,.075,.05); bpy.ops.object.transform_apply(scale=True); rb.data.materials.append(refl.m); rbm=rb.data; bpy.data.objects.remove(rb)
for i in range(-60,60): s=i*4.0; x,y,a=center(s); inst(rbm,at(s+1.02,5.80,zR(s,5.95)+.66),-a+math.pi/2)
P=load(HQ+'env/poles/modular_electricity_poles.gltf'); keep=[o for o in P if o.type=='MESH' and o.name.startswith('preset_02')]
[wet(m,.55,.7) for m in {m for o in keep for m in o.data.materials}]
pm=[]
for o in keep: me=o.data.copy(); me.transform(mathutils.Matrix.Translation((4.5,0,0))@o.matrix_world); pm.append(me)
for o in P: bpy.data.objects.remove(o)
wire=N('wire'); wire.b.inputs['Base Color'].default_value=(.01,.01,.011,1); wire.b.inputs['Roughness'].default_value=.45; tips={}
for i in range(-9,8):
    s=16+i*34; x,y,a=center(s); b=at(s,7.6,zR(s,7.6)-.3); M=mathutils.Matrix.Translation(b)@mathutils.Matrix.Rotation(math.pi/2*0-a,4,'Z')@mathutils.Matrix.Scale(1.45,4)
    for me in pm: o=bpy.data.objects.new('pole',me); o.matrix_world=M; S.collection.objects.link(o)
    tips[i]=[M@V((dx,-.05,5.90)) for dx in (-.52,-.18,.18,.52)]+[M@V((dx,-.05,4.80)) for dx in (-.28,.28)]
for i in range(-9,7):
    for p,q in zip(tips[i],tips[i+1]):
        cu=bpy.data.curves.new('w','CURVE'); cu.dimensions='3D'; cu.bevel_depth=.009; sp=cu.splines.new('POLY'); sp.points.add(24)
        for k in range(25): f=k/24; r=p.lerp(q,f); r.z-=4*.55*f*(1-f); sp.points[k].co=(*r,1)
        cu.materials.append(wire.m); o=bpy.data.objects.new('w',cu); S.collection.objects.link(o)
log('rail and poles')
# ------------------------------------------------- roadworks on the sea-side lane, with a small depot further on
bar=proto(HQ+'scan/concrete_road_barrier_02/concrete_road_barrier_02.gltf',dark=.62,rough=.62)[0].data
def barrier(s,u,turn=0,z=0): x,y,a=center(s); return inst(bar,at(s,u,zroad(s,u)+z),math.pi/2-a+turn)
for i in range(13):
    o=barrier(-131.2-i*1.66,1.15+.05*rnd.uniform(-1,1)+max(0,i-9)*.12,rnd.uniform(-.03,.03))
    if i<4: o.name='dyn_bar%d'%i
barrier(-129.7,2.0,.62).name='dyn_barA'; barrier(-129.3,3.4,1.25).name='dyn_barB'
org=N('cone_orange'); org.b.inputs['Base Color'].default_value=(.75,.13,.02,1); org.b.inputs['Roughness'].default_value=.45; wht=N('cone_white'); wht.b.inputs['Base Color'].default_value=(.75,.75,.72,1); wht.b.inputs['Roughness'].default_value=.3; rubb=N('cone_base'); rubb.b.inputs['Base Color'].default_value=(.015,.015,.015,1); rubb.b.inputs['Roughness'].default_value=.7
def cone():
    k=28; pr=[(.0,.72,0),(.028,.72,0),(.034,.705,0),(.060,.50,0),(.0605,.50,1),(.083,.36,1),(.0835,.36,0),(.108,.20,0),(.1085,.20,1),(.124,.11,1),(.1245,.11,0),(.140,.035,0),(.19,.032,2),(.19,.0,2)]; co=[];fa=[];mi=[]
    for r_,z_,m_ in pr:
        for i in range(k): a=2*math.pi*i/k; f=1 if m_<2 else 1.0/max(abs(math.cos(a)),abs(math.sin(a)))*.92; co.append((r_*f*math.cos(a),r_*f*math.sin(a),z_))
    for j in range(len(pr)-1):
        for i in range(k): fa.append((j*k+i,(j+1)*k+i,(j+1)*k+(i+1)%k,j*k+(i+1)%k)); mi.append(max(pr[j][2],pr[j+1][2]) if pr[j][2]!=pr[j+1][2] else pr[j][2])
    me=bpy.data.meshes.new('cone'); me.from_pydata(co,[],fa); [me.materials.append(m) for m in(org.m,wht.m,rubb.m)]; me.polygons.foreach_set('material_index',mi); me.polygons.foreach_set('use_smooth',np.ones(len(fa),bool)); return me
cm=cone()
for i in range(11): s=-70-i*5.6; u=4.6-i*.33; inst(cm,at(s,u,zroad(s,u)),rnd.uniform(0,6),1,rnd.uniform(-.02,.02))
for i in range(9): s=-153-i*3.2; u=1.3+i*.36; inst(cm,at(s,u,zroad(s,u)),rnd.uniform(0,6))
def many(p,**k):
    L=[o for o in load(p) if o.type=='MESH']; [wet(m,**k) for m in {m for o in L for m in o.data.materials}]; bpy.context.view_layer.update(); r=[(o.data.copy(),o.matrix_world.copy()) for o in L]; [bpy.data.objects.remove(o) for o in L]; return r
def put(P_,s,u,z,rz,sc=1,name='prop'):
    x,y,a=center(s); M_=mathutils.Matrix.Translation(at(s,u,z))@mathutils.Matrix.Rotation(rz-a,4,'Z')@mathutils.Matrix.Scale(sc,4)
    for me,m in P_: o=bpy.data.objects.new(name,me); o.matrix_world=M_@m; S.collection.objects.link(o)
gen=many(HQ+'scan/portable_generator/portable_generator.gltf',dark=.7,rough=.7); flo=many(HQ+'scan/flood_lights/flood_lights.gltf',dark=.7,rough=.7); dr1=many(HQ+'scan/Barrel_01/Barrel_01.gltf',dark=.65,rough=.6); dr3=many(HQ+'scan/barrel_03/barrel_03.gltf',dark=.65,rough=.6); ty=many(HQ+'scan/old_tyre/old_tyre.gltf',dark=.6,rough=.7)
put(gen,-203,-5.7,zL(-203,-5.7),1.2,1.7); put(flo,-200.5,-6.4,zL(-200.5,-6.2),1.9); put(flo,-212,-6.2,zL(-212,-6.2),1.2)
for i,(ds,du) in enumerate([(0,0),(.66,.1),(.3,.62),(1.32,-.05),(.98,.60),(1.95,.12),(1.65,.70),(2.6,.05)]): put(dr1 if i%3 else dr3,-206-ds,-6.0-du,zL(-206-ds,-6.0-du),rnd.uniform(0,6),1,'dyn_drum%d'%i)
for i in range(4): put(ty,-210.5+rnd.uniform(-.1,.1),-5.9,zL(-210.5,-5.9)+.08+i*.17,rnd.uniform(0,6))
barrier(-198.5,-5.35,.05); barrier(-215,-5.35,-.05)
log('roadworks')
# ------------------------------------------------- sea
sea=N('sea'); sea.b.inputs['Base Color'].default_value=(.010,.026,.030,1); sea.b.inputs['Roughness'].default_value=.06; sea.b.inputs['IOR'].default_value=1.33
geo=sea.n('NewGeometry').outputs['Position']; bm=sea.n('Bump'); bm.inputs['Distance'].default_value=.10; bm.inputs['Strength'].default_value=.55; sea.link(sea.noise(geo,1.1,6,.62),bm.inputs['Height']); sea.link(bm.outputs[0],sea.b.inputs['Normal'])
bpy.ops.mesh.primitive_plane_add(size=1); o=bpy.context.object; m=o.modifiers.new('o','OCEAN'); m.geometry_mode='GENERATE'; m.spatial_size=140; m.size=1; m.resolution=11; m.repeat_x=9; m.repeat_y=9; m.wave_scale=1.15; m.choppiness=1.25; m.wind_velocity=11; m.wave_scale_min=.05; m.wave_alignment=.35; m.wave_direction=2.2; m.time=3.7; m.use_foam=True; m.foam_coverage=.12; m.foam_layer_name='foam'; m.random_seed=3; o.data.materials.append(sea.m); o.location=(60,-60,-10.2)
at_=sea.n('Attribute',attribute_name='foam'); fo=sea.ss(at_.outputs['Fac'],.15,.55); sea.link(sea.mix(fo,(.010,.026,.030,1),(.55,.58,.58,1)),sea.b.inputs['Base Color']); sea.link(sea.mixf(fo,.06,.65),sea.b.inputs['Roughness'])
bpy.ops.mesh.primitive_plane_add(size=16000,location=(0,0,-10.9)); bpy.context.object.data.materials.append(sea.m)
far=c4.copy(); fm=far.materials[0].copy(); far.materials.clear(); far.materials.append(fm)
for x,y,sc,rz in [(520,1500,9,.2),(980,1900,12,-.1),(1500,2300,14,.3)]: inst(far,V((x,y,-14)),rz,(sc,sc,sc*1.15))
log('sea')
# ------------------------------------------------- sky
W=bpy.data.worlds.new('w'); S.world=W; W.use_nodes=True; nt=W.node_tree; bg=nt.nodes['Background']; e=nt.nodes.new('ShaderNodeTexEnvironment'); e.image=bpy.data.images.load(HQ+'sky/'+os.environ.get('SKY','belfast_sunset')+'.hdr'); mp=nt.nodes.new('ShaderNodeMapping'); tc=nt.nodes.new('ShaderNodeTexCoord'); nt.links.new(tc.outputs['Generated'],mp.inputs[0]); nt.links.new(mp.outputs[0],e.inputs[0]); nt.links.new(e.outputs[0],bg.inputs[0])
W['map']=1; mp.name='skymap'; bg.inputs[1].default_value=1.0
exec(open('/home/claude/chase/bl/cars.py').read()); log('cars')
bpy.ops.wm.save_as_mainfile(filepath='/home/claude/chase/bl/scene.blend',compress=False); log('saved',len(bpy.data.objects))
