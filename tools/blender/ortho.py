import bpy,mathutils,math
V=mathutils.Vector; bpy.ops.wm.open_mainfile(filepath='/home/claude/chase/bl/scene.blend'); S=bpy.context.scene; h=bpy.data.objects['hero']; h.location=(0,0,500); h.rotation_euler=(0,0,0); h.animation_data_clear()
keep=set(); 
def rec(o):
    keep.add(o.name)
    for c in o.children: rec(c)
rec(h)
for o in list(bpy.data.objects):
    if o.name not in keep: bpy.data.objects.remove(o)
S.world.node_tree.nodes['Background'].inputs[1].default_value=.55; S.render.engine='CYCLES'; C=S.cycles; C.samples=24; C.use_denoising=True; S.view_settings.view_transform='Standard'
cam=bpy.data.cameras.new('c'); co=bpy.data.objects.new('c',cam); S.collection.objects.link(co); S.camera=co; cam.type='ORTHO'; S.render.use_motion_blur=False
for n,p,t,sc,w,hh in [('side',(12,0,500.62),(0,0,500.62),5.6,1400,360),('top',(0,0,512),(0,0,500),5.6,1400,620),('front',(0,-12,500.6),(0,0,500.6),2.5,900,500),('back',(0,12,500.6),(0,0,500.6),2.5,900,500)]:
    co.location=p; d=V(t)-V(p); co.rotation_euler=d.to_track_quat('-Z','Y').to_euler() if n!='top' else (0,0,math.pi/2); cam.ortho_scale=sc; S.render.resolution_x=w; S.render.resolution_y=hh; S.render.image_settings.file_format='PNG'; S.render.filepath='/home/claude/chase/t/o_%s.png'%n; bpy.ops.render.render(write_still=True)
