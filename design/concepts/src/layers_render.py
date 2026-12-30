import bpy, math, sys
from mathutils import Vector
A='/workspace/portfolio-src/concepts/assets/'
OUT='/workspace/portfolio-src/concepts/renders/'
args=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
mode=args[0] if args else 'desktop'
bpy.ops.wm.read_factory_settings(use_empty=True)
sc=bpy.context.scene

def img_mat(path, alpha=1.0, emit=0.9):
    m=bpy.data.materials.new('img'); m.use_nodes=True
    nt=m.node_tree; nt.nodes.clear()
    out=nt.nodes.new('ShaderNodeOutputMaterial')
    b=nt.nodes.new('ShaderNodeBsdfPrincipled')
    t=nt.nodes.new('ShaderNodeTexImage'); t.image=bpy.data.images.load(path)
    nt.links.new(t.outputs['Color'], b.inputs['Base Color'])
    nt.links.new(t.outputs['Color'], b.inputs['Emission Color'])
    b.inputs['Emission Strength'].default_value=emit
    b.inputs['Roughness'].default_value=0.25
    nt.links.new(b.outputs['BSDF'], out.inputs['Surface'])
    return m

def col_mat(name, col, rough=0.4, metal=0.0, alpha=1.0, emit=0.0):
    m=bpy.data.materials.new(name); m.use_nodes=True
    b=m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value=(*col,1)
    b.inputs['Roughness'].default_value=rough
    b.inputs['Metallic'].default_value=metal
    if alpha<1:
        b.inputs['Alpha'].default_value=alpha
        m.blend_method='BLEND' if hasattr(m,'blend_method') else None
    if emit:
        b.inputs['Emission Color'].default_value=(*col,1); b.inputs['Emission Strength'].default_value=emit
    return m

def rbox(name, dims, loc, mat, bevel=0.04):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc)
    o=bpy.context.object; o.name=name; o.scale=dims
    bpy.ops.object.transform_apply(scale=True)
    md=o.modifiers.new('b','BEVEL'); md.width=bevel; md.segments=8
    o.data.materials.append(mat)
    bpy.ops.object.shade_smooth()
    return o

def plane(name, w, h, loc, mat):
    bpy.ops.mesh.primitive_plane_add(size=1, location=loc)
    o=bpy.context.object; o.name=name; o.scale=(w,h,1)
    o.data.materials.append(mat)
    return o

root=bpy.data.objects.new('stack', None); sc.collection.objects.link(root)
W=1.0; H=2.165
glass=col_mat('glass',(0.55,0.75,0.70),0.05,0.0,alpha=0.18)
edge=col_mat('edge',(0.42,0.95,0.56),0.3,0.0,emit=1.6)
body=col_mat('body',(0.035,0.045,0.04),0.35,0.6)

# back layer: phone body
b=rbox('body',(W+0.06,H+0.06,0.07),(0,0,0),body,0.09); b.parent=root
# layer 1: screen content
s=plane('screen',W-0.04,H-0.04,(0,0,0.04),img_mat(A+'profin-60.png')); s.parent=root
# layer 2: components (transparent with drawn UI blocks) -> use wysely screen? use a component overlay
# build component blocks as thin boxes floating above
comp=bpy.data.objects.new('components', None); sc.collection.objects.link(comp); comp.parent=root
g=rbox('glass2',(W,H,0.012),(0,0,0.42),glass,0.06); g.parent=comp
blk=col_mat('blk',(0.10,0.16,0.13),0.4)
acc=col_mat('acc',(0.42,0.95,0.56),0.4,emit=0.6)
amb=col_mat('amb',(1.0,0.71,0.28),0.4,emit=0.4)
blocks=[(-0.25,0.85,0.42,0.10,blk),(0.28,0.85,0.30,0.10,blk),
        (-0.0,0.55,0.86,0.36,blk),
        (-0.22,0.22,0.42,0.16,acc),(0.24,0.22,0.40,0.16,blk),
        (-0.0,-0.05,0.86,0.22,blk),
        (-0.0,-0.36,0.86,0.22,blk),
        (-0.0,-0.66,0.86,0.20,blk),
        (-0.0,-0.95,0.86,0.14,amb)]
for i,(x,y,w,h,m) in enumerate(blocks):
    o=rbox(f'c{i}',(w,h,0.02),(x,y,0.44),m,0.02); o.parent=comp
# layer 3: navigation / state: thin lines and nodes
nav=bpy.data.objects.new('nav', None); sc.collection.objects.link(nav); nav.parent=root
g3=rbox('glass3',(W,H,0.008),(0,0,0.86),glass,0.06); g3.parent=nav
line=col_mat('line',(0.42,0.95,0.56),0.3,emit=2.2)
node=col_mat('node',(0.95,0.95,0.9),0.3,emit=1.2)
segs=[(0,0.75,0.0,0.45),(0,0.45,-0.3,0.15),(0,0.45,0.3,0.15),(-0.3,0.15,-0.3,-0.35),(0.3,0.15,0.3,-0.2),(0.3,-0.2,0.05,-0.6),(-0.3,-0.35,0.05,-0.6),(0.05,-0.6,0.05,-0.95)]
for i,(x1,y1,x2,y2) in enumerate(segs):
    dx,dy=x2-x1,y2-y1; L=math.hypot(dx,dy); ang=math.atan2(dy,dx)
    o=rbox(f'l{i}',(L,0.012,0.008),((x1+x2)/2,(y1+y2)/2,0.872),line,0.003)
    o.rotation_euler=(0,0,ang); o.parent=nav
for i,(x,y) in enumerate([(0,0.75),(0,0.45),(-0.3,0.15),(0.3,0.15),(-0.3,-0.35),(0.3,-0.2),(0.05,-0.6),(0.05,-0.95)]):
    bpy.ops.mesh.primitive_cylinder_add(radius=0.035, depth=0.012, location=(x,y,0.875), vertices=32)
    o=bpy.context.object; o.data.materials.append(node if i%2 else line); o.parent=nav

# lay the stack back like a product on a table, tilted
if mode=='desktop':
    root.rotation_euler=(math.radians(62), math.radians(0), math.radians(-28))
    root.location=(1.15,-0.1,0.55)
else:
    root.rotation_euler=(math.radians(64), 0, math.radians(-20))
    root.location=(0.0,-0.2,0.5)

# floor
bpy.ops.mesh.primitive_plane_add(size=80, location=(0,0,-0.02))
fm=col_mat('floor',(0.027,0.043,0.035),0.55)
bpy.context.object.data.materials.append(fm)

def area(name, loc, energy, size, color=(1,1,1), target=(0,0,0)):
    bpy.ops.object.light_add(type='AREA', location=loc)
    L=bpy.context.object; L.data.energy=energy; L.data.size=size; L.data.color=color
    d=Vector(target)-Vector(loc); L.rotation_euler=d.to_track_quat('-Z','Y').to_euler()
area('key',(-3,-4,5),700,3.0,(1,0.97,0.92),(1,0,0.4))
area('rim',(3,3,3),500,2.0,(0.45,1.0,0.6),(1,0,0.4))
world=bpy.data.worlds.new('w'); sc.world=world; world.use_nodes=True
world.node_tree.nodes['Background'].inputs['Color'].default_value=(0.02,0.035,0.028,1)
world.node_tree.nodes['Background'].inputs['Strength'].default_value=0.5

bpy.ops.object.camera_add(); cam=bpy.context.object; sc.camera=cam
if mode=='desktop':
    cam.location=(0.4,-6.4,4.2); tgt=Vector((0.6,0.0,0.6)); cam.data.lens=50
    sc.render.resolution_x=1440; sc.render.resolution_y=900
else:
    cam.location=(0.0,-5.2,4.2); tgt=Vector((0.0,-0.1,0.6)); cam.data.lens=42
    sc.render.resolution_x=780; sc.render.resolution_y=900
d=tgt-Vector(cam.location); cam.rotation_euler=d.to_track_quat('-Z','Y').to_euler()
sc.render.engine='CYCLES'; sc.cycles.samples=128; sc.cycles.use_denoising=True
sc.render.film_transparent=False
sc.view_settings.view_transform='AgX'
sc.render.filepath=OUT+f'layers-{mode}.png'
bpy.ops.render.render(write_still=True)
