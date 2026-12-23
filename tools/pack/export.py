# Blender scene -> plain arrays for my own renderer: one merged mesh per moving group, one per static prototype, plus instance matrices and material descriptions
import bpy, numpy as np, mathutils, json, os, sys, pickle, time
t0=time.time(); src=sys.argv[1]; out=sys.argv[2]; bpy.ops.wm.open_mainfile(filepath=src); S=bpy.context.scene; S.frame_set(1); D=bpy.data; hero,riv=D.objects['hero'],D.objects['rival']
for o in (hero,riv): o.animation_data_clear(); o.location=(0,0,0); o.rotation_euler=(0,0,0)
wheels={}
for o in D.objects:
    if o.type=='EMPTY' and (o.name.startswith('wheel_') or o.name.startswith('rv_Wheel')): o.animation_data_clear(); o.rotation_euler=(0,0,0); wheels[o.name]=o
bpy.context.view_layer.update(); dg=bpy.context.evaluated_depsgraph_get(); I4=mathutils.Matrix()
mats=[]; midx={}
def mat(m):
    k=m.name if m else '-'
    if k not in midx: midx[k]=len(mats); mats.append(k)
    return midx[k]
def grab(o,M):
    e=o.evaluated_get(dg); me=e.to_mesh(); me.calc_loop_triangles(); nl=len(me.loops); nt=len(me.loop_triangles)
    if nt==0: e.to_mesh_clear(); return None
    P=np.empty(len(me.vertices)*3,np.float32); me.vertices.foreach_get('co',P); P=P.reshape(-1,3); vi=np.empty(nl,np.int32); me.loops.foreach_get('vertex_index',vi); N=np.empty(nl*3,np.float32); me.corner_normals.foreach_get('vector',N); N=N.reshape(-1,3); U=np.zeros((nl,2),np.float32)
    if me.uv_layers: a=np.empty(nl*2,np.float32); (me.uv_layers.active or me.uv_layers[0]).uv.foreach_get('vector',a); U=a.reshape(-1,2)
    fa=me.attributes.get('foam')
    if fa is not None:
        try: a=np.empty(len(fa.data)*4,np.float32); fa.data.foreach_get('color',a); a=a.reshape(-1,4)[:,0]; U[:,0]=a if len(a)==nl else a[vi]
        except Exception as x: print('foam',x)
    T=np.empty(nt*3,np.int32); me.loop_triangles.foreach_get('loops',T); T=T.reshape(-1,3); mi=np.empty(nt,np.int32); me.loop_triangles.foreach_get('material_index',mi); ml=[mat(s.material) for s in e.material_slots] or [mat(None)]; mi=np.array(ml,np.int32)[np.clip(mi,0,len(ml)-1)]
    A=np.array(M,np.float32); W=P@A[:3,:3].T+A[:3,3]; B=np.linalg.inv(A[:3,:3]).T; N=N@B.T; N/=np.maximum(np.linalg.norm(N,axis=1,keepdims=True),1e-9); 
    if np.linalg.det(A[:3,:3])<0: T=T[:,::-1]
    key=np.concatenate([vi[:,None].astype(np.int64),np.round(N*400).astype(np.int64),np.round(U*8192).astype(np.int64)],1); h=key[:,0]; 
    for k in range(1,6): h=h*1000003^key[:,k]
    _,fi,inv=np.unique(h,return_index=True,return_inverse=True); e.to_mesh_clear(); return W[vi[fi]],N[fi],U[fi],inv.astype(np.int32)[T],mi
def merge(L):
    L=[x for x in L if x]; b=0; Q=[[],[],[],[],[]]
    for P,N,U,T,M in L: Q[0].append(P); Q[1].append(N); Q[2].append(U); Q[3].append(T+b); Q[4].append(M); b+=len(P)
    return [np.concatenate(q) for q in Q]
meshes={}; inst=[]; groups={}
PART=[('rv_hood',('BodyHood',)),('rv_doorL',('BodyDoorL','InteriorDoorL')),('rv_doorR',('BodyDoorR','InteriorDoorR'))]
def under(o):
    g=under0(o)
    if g=='rival' and o.type=='MESH':
        ms=[s.material.name for s in o.material_slots if s.material]
        if any(m.startswith('rival_glass') for m in ms): return 'rv_glass'
        if any(m.startswith('rival_head') for m in ms): return 'rv_lamps'
        if any(m.startswith(('rival_tail','rival_bar')) for m in ms): return 'rv_tail'
        for k,pre in PART:
            if o.name.startswith(pre): return k
    return g
def under0(o):
    p=o
    while p is not None:
        if p.name in wheels: return p.name
        if p==hero: return 'hero'
        if p==riv: return 'rival'
        p=p.parent
    return None
gl={}; dyn=[]
for o in S.objects:
    if o.type not in ('MESH','CURVE') or o.hide_render: continue
    g=under(o)
    if g: gl.setdefault(g,[]).append(o); continue
    k=o.data.name if (not o.modifiers and o.type=='MESH') else o.name+'#'
    if k not in meshes: meshes[k]=grab(o,I4)
    if meshes[k] is None: continue
    if o.name.startswith('dyn_'): dyn.append((o.name,k,np.array(o.matrix_world,np.float32)[:3]))
    else: inst.append((k,np.array(o.matrix_world,np.float32)[:3]))
for g,L in gl.items():
    root=wheels[g] if g in wheels else (hero if g=='hero' else riv); R=root.matrix_world.inverted(); meshes['@'+g]=merge([grab(o,R@o.matrix_world) for o in L]); groups[g]=dict(offset=list((hero if g.startswith('wheel_') else riv).matrix_world.inverted()@root.matrix_world.translation) if g in wheels else [0,0,0])
os.makedirs(out+'/img',exist_ok=True); info={}
def imgsave(im):
    fn=out+'/img/'+im.name.replace('/','_').replace(' ','_')+'.png'
    if not os.path.exists(fn):
        w,h=im.size
        if im.filepath and os.path.exists(bpy.path.abspath(im.filepath)) and not im.packed_file: return bpy.path.abspath(im.filepath)
        try: open(fn,'wb').write(im.packed_file.data) if im.packed_file else im.save_render(fn)
        except Exception as x: print('img',im.name,x)
    return fn
def src_img(s,depth=0):
    n=s.node
    if n.type=='TEX_IMAGE': return dict(img=imgsave(n.image),out=s.name,chan=None)
    if n.type in('SEPARATE_COLOR','SEPRGB'): r=src_img(n.inputs[0].links[0].from_socket); r['chan']=s.name; return r
    for i in n.inputs:
        if i.is_linked and depth<6:
            r=src_img(i.links[0].from_socket,depth+1)
            if r: return r
    return None
for k in mats:
    m=D.materials.get(k)
    if not m: continue
    b=next((n for n in m.node_tree.nodes if n.type=='BSDF_PRINCIPLED'),None); d={}
    if b:
        for i in b.inputs:
            if i.name in('Base Color','Roughness','Metallic','Coat Weight','Coat Roughness','Emission Color','Emission Strength','Alpha','Normal','IOR'):
                if i.is_linked:
                    try: d[i.name]=src_img(i.links[0].from_socket)
                    except Exception as x: d[i.name]=None
                elif hasattr(i,'default_value'): v=i.default_value; d[i.name]=list(v) if hasattr(v,'__len__') else v
    info[k]=d
pickle.dump(dict(meshes=meshes,inst=inst,dyn=dyn,groups=groups,mats=mats,info=info),open(out+'/scene.pkl','wb'),protocol=4)
nt=sum(len(m[3]) for m in meshes.values() if m); print('## export %.1f s: %d meshes %.2fM tris, %d instances, %d materials'%(time.time()-t0,len(meshes),nt/1e6,len(inst),len(mats))); print(groups); print('##dyn',[(a,b) for a,b,c in dyn])
for k in mats[60:]: print('##',k,{a:(b if not isinstance(b,dict) else os.path.basename(b['img'])+':'+str(b['chan'])) for a,b in info.get(k,{}).items() if a not in('IOR',)})
