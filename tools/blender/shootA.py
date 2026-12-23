import bpy, math, mathutils, os, sys, json, time
V=mathutils.Vector; t0=time.time(); bpy.ops.wm.open_mainfile(filepath='/home/claude/chase/bl/sceneA.blend'); S=bpy.context.scene
A=dict(out='/home/claude/chase/t/s0',w=960,h=402,spp=24,cam=(2.7,-7.6,.62),tgt=(-.35,0,.78),lens=36,fs=4.0,foc=6.6,hero=(-.75,0,0),hyaw=0,hroll=1.2,hpitch=-.4,riv=(1.75,10.5,0),ryaw=0,sun=28,exp=1.0,speed=58.,sh=.30,cs=None,shake=0,png=1,roll=0)
A.update(json.loads(sys.argv[1]) if len(sys.argv)>1 else {}); FPS=24.
def fcs(o):
    a=o.animation_data.action; r=[]
    for la in a.layers:
        for st in la.strips:
            for cb in st.channelbags: r+=list(cb.fcurves)
    return r
def drive(o,p,d,rot,speed):
    st=speed/FPS
    for f,k in ((0,-1),(2,1)): o.location=V(p)+V(d)*st*k; o.keyframe_insert('location',frame=f)
    o.rotation_euler=rot
    for fc in fcs(o):
        for k in fc.keyframe_points: k.interpolation='LINEAR'
R=math.radians; hero=bpy.data.objects['hero']; riv=bpy.data.objects['rival']
drive(hero,(A['hero'][0],A['hero'][1],-.018*abs(A['hero'][0])),(0,-1,0),(R(A['hpitch']),R(A['hroll']),R(A['hyaw'])),A['speed']); drive(riv,(A['riv'][0],A['riv'][1],-.018*abs(A['riv'][0])),(0,-1,0),(0,R(-1),R(A['ryaw'])),A['speed']*1.02)
cam=bpy.data.cameras.new('cam'); co=bpy.data.objects.new('cam',cam); S.collection.objects.link(co); S.camera=co; cam.lens=A['lens']; cam.sensor_width=36; cam.clip_end=20000; cam.clip_start=.02; cam.dof.use_dof=True; cam.dof.aperture_fstop=A['fs']; cam.dof.focus_distance=A['foc']; cam.dof.aperture_ratio=1.35; cam.dof.aperture_blades=0
q=(V(A['tgt'])-V(A['cam'])).to_track_quat('-Z','Y')@mathutils.Quaternion((0,0,1),R(A['roll'])); co.rotation_mode='XYZ'; drive(co,A['cam'],(0,-1,0),q.to_euler(),A['speed'] if A['cs'] is None else A['cs'])
nt=S.world.node_tree; mp=nt.nodes['skymap']; mp.inputs['Rotation'].default_value[2]=0
# the picture's own glow sits at 37.6 degrees right of its middle; turn it to the wanted bearing (0 = straight behind the cars, + = towards the sea)
mp.inputs['Rotation'].default_value[2]=R(A.get('rot',A['sun']-127.6)); nt.nodes['Background'].inputs[1].default_value=A['exp']
r=S.render; r.engine='CYCLES'; C=S.cycles; C.device='CPU'; C.samples=A['spp']; C.use_adaptive_sampling=False; C.use_denoising=True; C.denoiser='OPENIMAGEDENOISE'; C.max_bounces=7; C.diffuse_bounces=2; C.glossy_bounces=4; C.transmission_bounces=4; C.transparent_max_bounces=10; C.sample_clamp_indirect=6; C.sample_clamp_direct=0; C.blur_glossy=.5; C.caustics_reflective=False; C.caustics_refractive=False
r.resolution_x=A['w']; r.resolution_y=A['h']; r.resolution_percentage=100; r.use_border=bool(A.get('crop')); r.use_crop_to_border=bool(A.get('crop'))
if A.get('crop'): r.border_min_x,r.border_min_y,r.border_max_x,r.border_max_y=A['crop']
r.use_motion_blur=bool(A.get('mb',1)); r.motion_blur_shutter=A['sh']; S.frame_set(1); r.film_transparent=False
vl=S.view_layers[0]; vl.use_pass_z=True; vl.use_pass_mist=False; r.image_settings.media_type='MULTI_LAYER_IMAGE'; r.image_settings.file_format='OPEN_EXR_MULTILAYER'
if A.get('zonly'): C.samples=1; C.max_bounces=0; C.transparent_max_bounces=4; C.use_denoising=False; cam.dof.use_dof=False; r.use_motion_blur=False; r.resolution_x*=2; r.resolution_y*=2
r.image_settings.color_depth='32' if A.get('zonly') else '16'; r.filepath=A['out']+('_z.exr' if A.get('zonly') else '.exr'); r.use_persistent_data=False; print('## setup',round(time.time()-t0,1)); 
dg=bpy.context.evaluated_depsgraph_get(); M=co.matrix_world; json.dump(dict(cam=[list(M.translation),list(M.col[0][:3]),list(M.col[1][:3]),[-v for v in M.col[2][:3]]],tan=A['h']/A['w']*36/A['lens']/2,w=A['w'],h=A['h'],hero=list(hero.matrix_world.translation),riv=list(riv.matrix_world.translation),hyaw=A['hyaw'],ryaw=A['ryaw'],sun=A['sun'],speed=A['speed'],sh=A['sh'],foc=A['foc']),open(A['out']+'.json','w')) if not A.get('zonly') else None
t1=time.time(); bpy.ops.render.render(write_still=True); print('## render',round(time.time()-t1,1))
