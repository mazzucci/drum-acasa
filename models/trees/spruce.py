# Bakes eight side views of each tree with the game's sun (from the south-west, 42 degrees up). x is east, y is north.
import bpy,math,mathutils,os
R='/mnt/data/projects/drive-lab/assets/'
JOBS=[('fir_tree_01',['a','b','c']),('island_tree_01',None),('island_tree_02',None),('tree_small_02',None)]
for m,parts in JOBS:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=f'{R}src/{m}/{m}.gltf')
    sc=bpy.context.scene;sc.render.engine='CYCLES';sc.cycles.samples=40;sc.cycles.use_denoising=True;sc.cycles.device='CPU'
    sc.cycles.max_bounces=5;sc.cycles.transparent_max_bounces=24;sc.render.film_transparent=True;sc.view_settings.view_transform='Standard'
    sc.render.resolution_x=256;sc.render.resolution_y=512;sc.render.image_settings.file_format='PNG';sc.render.image_settings.color_mode='RGBA'
    w=bpy.data.worlds.new('w');sc.world=w;w.use_nodes=True;bg=w.node_tree.nodes.get('Background') or w.node_tree.nodes.new('ShaderNodeBackground')
    bg.inputs[0].default_value=(.55,.7,1,1);bg.inputs[1].default_value=.75
    out=w.node_tree.nodes.get('World Output') or w.node_tree.nodes.new('ShaderNodeOutputWorld');w.node_tree.links.new(bg.outputs[0],out.inputs[0])
    L=bpy.data.lights.new('s','SUN');L.energy=3.4;L.color=(1,.94,.84);L.angle=.02;lo=bpy.data.objects.new('s',L);sc.collection.objects.link(lo)
    az,el=math.radians(225),math.radians(42);fr=mathutils.Vector((math.sin(az)*math.cos(el),math.cos(az)*math.cos(el),math.sin(el)));lo.rotation_euler=(-fr).to_track_quat('-Z','Y').to_euler()
    cd=bpy.data.cameras.new('c');cd.type='ORTHO';cam=bpy.data.objects.new('c',cd);sc.collection.objects.link(cam);sc.camera=cam
    ob=[o for o in bpy.data.objects if o.type=='MESH']
    for p in parts or ['']:
        me=[o for o in ob if (not p or f'_{p}_LOD' in o.name)][0]
        for o in ob:o.hide_render=o is not me
        b=[me.matrix_world@mathutils.Vector(c) for c in me.bound_box];o0=me.matrix_world.translation
        H=max(v.z for v in b);r=max(max(abs(v.x-o0.x),abs(v.y-o0.y)) for v in b)*1.05
        h=max(H*1.02,4*r);print('SIZE',m+p,'height',round(H,2),'frame',round(h,2))
        cd.ortho_scale=h
        for i in range(8):
            a=i*math.pi/4;d=mathutils.Vector((math.sin(a),math.cos(a),0))
            cam.location=o0+d*50+mathutils.Vector((0,0,h/2));cam.rotation_euler=(-d).to_track_quat('-Z','Y').to_euler()
            sc.render.filepath=f'{R}imp/{m}{p}_{i}.png';bpy.ops.render.render(write_still=True)
