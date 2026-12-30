
# ================= DEEP SPACE relight (v5) =================
SPACE = True
OUT = '/workspace/portfolio-src/concepts-v5-space/'

def _set_emit(name, strength, col=None):
    m = bpy.data.materials.get(name)
    if not m: return
    b = m.node_tree.nodes.get('Principled BSDF')
    if not b: return
    b.inputs['Emission Strength'].default_value = strength
    c = col if col else b.inputs['Base Color'].default_value[:3]
    b.inputs['Emission Color'].default_value = (*c, 1)

# windows and signs glow warm, as if the city lights are on at the night side of space
_set_emit('glass', 2.2, hx('#FFD08A'))
_set_emit('lamp_glow', 7.0, hx('#FFD79A'))
_set_emit('gold', 1.2)
_set_emit('gold2', 0.9)
_set_emit('cross', 2.6)
_set_emit('signbg', 1.4)
_set_emit('signbg2', 0.8)
_set_emit('tag', 1.2)
_set_emit('truckglass', 1.6, hx('#FFD08A'))
_set_emit('cloud', 0.0)
cm = bpy.data.materials.get('cloud')
if cm:
    cm.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (*hx('#E9E4F2'), 1)

# lights: remove old suns, add warm key, cool rim, soft cool fill
for o in list(bpy.data.objects):
    if o.type == 'LIGHT' and o.name in ('key', 'fill'):
        bpy.data.objects.remove(o, do_unlink=True)
def sun2(name, direction_from, energy, color, angle):
    bpy.ops.object.light_add(type='SUN')
    L = bpy.context.object; L.name = name
    d = Vector(direction_from).normalized()
    L.rotation_euler = (-d).to_track_quat('-Z', 'Y').to_euler()
    L.data.energy = energy; L.data.color = color; L.data.angle = math.radians(angle)
    return L
# direction_from = where the light comes FROM
sun2('sun_key', (-0.75, -0.55, 0.55), 4.2, (1.0, 0.80, 0.58), 3.0)
sun2('rim_cool', (0.85, 0.55, 0.25), 5.5, (0.42, 0.62, 1.0), 2.0)
sun2('fill_cool', (0.2, -1.0, -0.3), 0.35, (0.55, 0.62, 1.0), 40)
bg.inputs['Color'].default_value = (*hx('#1A1F4A'), 1); bg.inputs['Strength'].default_value = 0.35

# atmosphere shell: fresnel rim, additive-ish
atm = bpy.data.materials.new('atmosphere'); atm.use_nodes = True
nt_ = atm.node_tree
for n in list(nt_.nodes): nt_.nodes.remove(n)
out_ = nt_.nodes.new('ShaderNodeOutputMaterial')
lw = nt_.nodes.new('ShaderNodeLayerWeight'); lw.inputs['Blend'].default_value = 0.32
ramp = nt_.nodes.new('ShaderNodeValToRGB')
ramp.color_ramp.elements[0].position = 0.55; ramp.color_ramp.elements[0].color = (0, 0, 0, 1)
ramp.color_ramp.elements[1].position = 1.0; ramp.color_ramp.elements[1].color = (1, 1, 1, 1)
em = nt_.nodes.new('ShaderNodeEmission'); em.inputs['Color'].default_value = (*hx('#6FA8FF'), 1); em.inputs['Strength'].default_value = 3.2
tr = nt_.nodes.new('ShaderNodeBsdfTransparent')
mx = nt_.nodes.new('ShaderNodeMixShader')
nt_.links.new(lw.outputs['Facing'], ramp.inputs['Fac'])
nt_.links.new(ramp.outputs['Color'], mx.inputs['Fac'])
nt_.links.new(tr.outputs['BSDF'], mx.inputs[1])
nt_.links.new(em.outputs['Emission'], mx.inputs[2])
nt_.links.new(mx.outputs['Shader'], out_.inputs['Surface'])
atm.surface_render_method = 'BLENDED'
bpy.ops.mesh.primitive_uv_sphere_add(segments=96, ring_count=48, radius=R * 1.045)
a_ = bpy.context.object; a_.name = 'atmosphere'; a_.data.materials.append(atm)
for p in a_.data.polygons: p.use_smooth = True
a_.visible_shadow = False

# outer halo shell, very soft
halo = atm.copy(); halo.name = 'halo'
halo.node_tree.nodes['Emission'].inputs['Strength'].default_value = 0.9
halo.node_tree.nodes['Layer Weight'].inputs['Blend'].default_value = 0.15
bpy.ops.mesh.primitive_uv_sphere_add(segments=96, ring_count=48, radius=R * 1.16)
h_ = bpy.context.object; h_.name = 'halo'; h_.data.materials.append(halo)
for p in h_.data.polygons: p.use_smooth = True
h_.visible_shadow = False
