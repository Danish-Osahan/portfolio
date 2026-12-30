import bpy, math, sys
from mathutils import Vector
A='/workspace/portfolio-src/concepts/assets/'
OUT='/workspace/portfolio-src/concepts/renders/'
args=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
mode=args[0] if args else 'desktop'

bpy.ops.wm.read_factory_settings(use_empty=True)
sc=bpy.context.scene

def mat_img(path, rough=0.35, emit=0.55):
    m=bpy.data.materials.new('scr'); m.use_nodes=True
    nt=m.node_tree; nt.nodes.clear()
    out=nt.nodes.new('ShaderNodeOutputMaterial')
    bsdf=nt.nodes.new('ShaderNodeBsdfPrincipled')
    tex=nt.nodes.new('ShaderNodeTexImage')
    tex.image=bpy.data.images.load(path); tex.extension='EXTEND'
    bsdf.inputs['Roughness'].default_value=rough
    bsdf.inputs['Emission Color'].default_value=(1,1,1,1)
    nt.links.new(tex.outputs['Color'], bsdf.inputs['Base Color'])
    nt.links.new(tex.outputs['Color'], bsdf.inputs['Emission Color'])
    bsdf.inputs['Emission Strength'].default_value=emit
    nt.links.new(bsdf.outputs['BSDF'], out.inputs['Surface'])
    return m

def mat_col(name, col, rough=0.5, metal=0.0):
    m=bpy.data.materials.new(name); m.use_nodes=True
    b=m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value=(*col,1)
    b.inputs['Roughness'].default_value=rough
    b.inputs['Metallic'].default_value=metal
    return m

def rbox(name, dims, loc, mat, bevel=0.06, rot=(0,0,0)):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc, rotation=rot)
    o=bpy.context.object; o.name=name; o.scale=dims
    bpy.ops.object.transform_apply(scale=True)
    md=o.modifiers.new('b','BEVEL'); md.width=bevel; md.segments=6
    o.data.materials.append(mat)
    bpy.ops.object.shade_smooth()
    return o

# palette
PAPER=(0.93,0.90,0.84)
CORAL=(0.86,0.20,0.16)
PINK=(0.95,0.62,0.66)
INK=(0.05,0.05,0.06)
MINT=(0.55,0.80,0.62)
YELLOW=(0.95,0.75,0.20)

floor=mat_col('floor', PAPER, 0.85)
bpy.ops.mesh.primitive_plane_add(size=60, location=(0,0,0))
bpy.context.object.data.materials.append(floor)

body=mat_col('body', CORAL, 0.32)
frame=mat_col('frame', (0.08,0.07,0.08), 0.4)
btn=mat_col('btn', YELLOW, 0.35)

# phone lying tilted, screen up, like a handheld console
phone=bpy.data.objects.new('phone', None); sc.collection.objects.link(phone)
W,H,D=1.0,2.08,0.11
parts=[]
parts.append(rbox('body',(W,H,D),(0,0,D/2),body,0.05))
parts.append(rbox('bezel',(W-0.07,H-0.07,0.012),(0,0,D+0.004),frame,0.02))
screens={'play':A+'snack-play.png','home':A+'snack-home.png','garage':A+'snack-garage.png'}
scr_name=args[1] if len(args)>1 else 'play'
scr=rbox('screen',(W-0.13,H-0.13,0.004),(0,0,D+0.011),mat_img(screens[scr_name]),0.01)
parts.append(scr)
# side buttons
parts.append(rbox('vol',(0.025,0.28,0.05),(-W/2-0.008,0.35,D/2),btn,0.01))
parts.append(rbox('pwr',(0.025,0.18,0.05),(W/2+0.008,0.2,D/2),btn,0.01))
for p in parts: p.parent=phone

if mode=='desktop':
    phone.rotation_euler=(math.radians(58), math.radians(0), math.radians(-24))
    phone.location=(1.05,0.05,0.62)
else:
    phone.rotation_euler=(math.radians(62), 0, math.radians(-18))
    phone.location=(0.05,-0.55,0.55)

# props: snack jam dishes as tokens, a small truck-like block
def cyl(name, r, d, loc, mat):
    bpy.ops.mesh.primitive_cylinder_add(radius=r, depth=d, location=loc, vertices=64)
    o=bpy.context.object; o.name=name; o.data.materials.append(mat)
    bpy.ops.object.shade_smooth()
    bv=o.modifiers.new('b','BEVEL'); bv.width=0.015; bv.segments=3
    return o
dcols=[(0.85,0.25,0.30),(0.30,0.62,0.40),(0.25,0.45,0.80),(0.95,0.78,0.25),(0.55,0.35,0.70)]
spots_d=[(-1.55,-0.55,0),(-1.25,-0.95,0),(-1.75,-1.15,0),(2.35,0.9,0),(2.55,-1.3,0)]
for i,(x,y,_) in enumerate(spots_d):
    cyl(f'dish{i}',0.17,0.07,(x,y,0.035),mat_col(f'dc{i}',dcols[i],0.4))
    cyl(f'dish{i}b',0.17,0.07,(x,y,0.105),mat_col(f'dc{i}b',dcols[(i+2)%5],0.4))
# skewer sticks with stacked discs
def skewer(x,y,cols):
    cyl('stick',0.018,1.25,(x,y,0.625),mat_col('wood',(0.80,0.66,0.45),0.6))
    for k,c in enumerate(cols):
        cyl('d',0.15,0.13,(x,y,0.12+k*0.15),mat_col(f'sc{x}{k}',c,0.35))
skewer(-2.25,0.55,[dcols[3],dcols[1],dcols[0],dcols[2]])
skewer(2.7,-0.2,[dcols[2],dcols[0],dcols[3],dcols[1]])
# a couple of toy trucks: rounded boxes with wheels
def truck(x,y,rot,col):
    m=mat_col(f't{x}',col,0.35)
    b=rbox('truck',(0.62,0.30,0.30),(x,y,0.20),m,0.05,rot=(0,0,rot))
    cab=rbox('cab',(0.22,0.28,0.20),(x+0.36*math.cos(rot),y+0.36*math.sin(rot),0.17),mat_col('cab',PAPER,0.4),0.04,rot=(0,0,rot))
    wm=mat_col('wheel',INK,0.6)
    for sx in (-0.2,0.22):
        for sy in (-0.16,0.16):
            wx=x+sx*math.cos(rot)-sy*math.sin(rot); wy=y+sx*math.sin(rot)+sy*math.cos(rot)
            bpy.ops.mesh.primitive_cylinder_add(radius=0.07, depth=0.05, location=(wx,wy,0.07), rotation=(math.radians(90),0,rot), vertices=32)
            bpy.context.object.data.materials.append(wm)
truck(-1.9,1.25,math.radians(20),(0.90,0.30,0.32))
truck(2.2,1.55,math.radians(-30),(0.25,0.45,0.82))

# lights
def area(name, loc, energy, size, color=(1,1,1), target=(0,0,0)):
    bpy.ops.object.light_add(type='AREA', location=loc)
    L=bpy.context.object; L.name=name; L.data.energy=energy; L.data.size=size; L.data.color=color
    d=Vector(target)-Vector(loc); L.rotation_euler=d.to_track_quat('-Z','Y').to_euler()
    return L
area('key',(-3.5,-3.0,5.0),900,4.0,(1.0,0.96,0.90))
area('fill',(4.0,-1.0,3.0),250,5.0,(0.90,0.94,1.0))
world=bpy.data.worlds.new('w'); sc.world=world; world.use_nodes=True
world.node_tree.nodes['Background'].inputs['Color'].default_value=(0.95,0.92,0.86,1)
world.node_tree.nodes['Background'].inputs['Strength'].default_value=0.6

# camera
bpy.ops.object.camera_add()
cam=bpy.context.object; sc.camera=cam
if mode=='desktop':
    cam.location=(0.2,-6.2,4.6); tgt=Vector((0.25,0.1,0.45)); cam.data.lens=48
    sc.render.resolution_x=1440; sc.render.resolution_y=900
else:
    cam.location=(0.0,-5.4,4.4); tgt=Vector((0.0,-0.3,0.4)); cam.data.lens=40
    sc.render.resolution_x=780; sc.render.resolution_y=1000
d=tgt-Vector(cam.location); cam.rotation_euler=d.to_track_quat('-Z','Y').to_euler()

sc.render.engine='CYCLES'
sc.cycles.samples=96
sc.cycles.use_denoising=True
sc.view_settings.view_transform='AgX'
sc.render.filepath=OUT+f'snack-{mode}-{scr_name}.png'
bpy.ops.render.render(write_still=True)
