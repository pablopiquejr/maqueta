"""Render de una escena de Maqueta con Blender y Cycles.

    blender -b -P renderizar_en_blender.py                     todas las cámaras, 4K
    blender -b -P renderizar_en_blender.py -- --camara 1       solo la primera
    blender -P renderizar_en_blender.py -- --montar            abre la escena montada, para retocarla

Más opciones: --ancho 3840  --muestras 512  --ev 0  --salida carpeta  --guardar escena.blend
"""
import argparse, json, math, os, sys
import bpy
from mathutils import Matrix, Vector

AQUI = os.path.dirname(os.path.abspath(__file__))
p = argparse.ArgumentParser(); p.add_argument('--camara', type=int, default=0); p.add_argument('--ancho', type=int, default=3840); p.add_argument('--muestras', type=int, default=512); p.add_argument('--ev', type=float, default=0.0); p.add_argument('--salida', default=os.path.join(AQUI, 'renders')); p.add_argument('--guardar', default=''); p.add_argument('--montar', action='store_true')
A = p.parse_args(sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else [])
D = json.load(open(os.path.join(AQUI, 'escena.json'), encoding='utf8'))
z = lambda v: Vector((v[0], -v[2], v[1]))  # del eje Y hacia arriba al eje Z hacia arriba

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=os.path.join(AQUI, 'escena.glb'))
S = bpy.context.scene; S.render.engine = 'CYCLES'; C = S.cycles

# Tarjeta gráfica si la hay; si no, el procesador.
pref = bpy.context.preferences.addons['cycles'].preferences
for tipo in ('OPTIX', 'CUDA', 'HIP', 'METAL', 'ONEAPI'):
    try:
        pref.compute_device_type = tipo; pref.get_devices(); dev = [d for d in pref.devices if d.type == tipo]
        if dev:
            for d in pref.devices: d.use = d.type == tipo
            C.device = 'GPU'; print('Render con', tipo, [d.name for d in dev]); break
    except Exception:
        pass

C.samples = A.muestras; C.use_adaptive_sampling = True; C.adaptive_threshold = 0.01; C.use_denoising = True; C.denoiser = 'OPENIMAGEDENOISE'
C.max_bounces = 12; C.diffuse_bounces = 8; C.glossy_bounces = 6; C.transparent_max_bounces = 16; C.sample_clamp_indirect = 8; C.blur_glossy = 0.5; C.caustics_reflective = False; C.caustics_refractive = False
S.view_settings.view_transform = 'AgX'
try: S.view_settings.look = 'AgX - Medium High Contrast'
except TypeError: pass

# Cielo: lo que ilumina es el color de esa hora; lo que se ve por la ventana, la fotografía.
W = bpy.data.worlds.new('Cielo'); S.world = W; W.use_nodes = True; n = W.node_tree.nodes; e = W.node_tree.links; n.clear()
sal = n.new('ShaderNodeOutputWorld'); mez = n.new('ShaderNodeMixShader'); luz = n.new('ShaderNodeBackground'); foto = n.new('ShaderNodeBackground'); ray = n.new('ShaderNodeLightPath')
luz.inputs[0].default_value = (*D['cielo']['color'], 1); luz.inputs[1].default_value = D['cielo']['fuerza']; foto.inputs[1].default_value = D['cielo']['fuerza'] * 0.75
img = os.path.join(AQUI, 'fuera.webp')
if os.path.exists(img):
    tx = n.new('ShaderNodeTexEnvironment'); tx.image = bpy.data.images.load(img); e.new(tx.outputs[0], foto.inputs[0])
else: foto.inputs[0].default_value = (*D['cielo']['color'], 1)
e.new(ray.outputs['Is Camera Ray'], mez.inputs[0]); e.new(luz.outputs[0], mez.inputs[1]); e.new(foto.outputs[0], mez.inputs[2]); e.new(mez.outputs[0], sal.inputs[0])

def base(x, dentro):
    """Ejes de una luz de área: mira hacia dentro y su lado ancho va a lo largo del hueco."""
    ez = -dentro; ey = ez.cross(x).normalized(); return Matrix((x, ey, ez)).transposed().to_4x4()

for i, v in enumerate(D['ventanas']):  # portales: le dicen a Cycles por dónde entra la luz
    l = bpy.data.lights.new(f'Portal {i + 1}', 'AREA'); l.shape = 'RECTANGLE'; l.size = v['ancho']; l.size_y = v['alto']; l.cycles.is_portal = True
    o = bpy.data.objects.new(l.name, l); o.matrix_world = Matrix.Translation(z(v['centro'])) @ base(z(v['aLoLargo']).normalized(), z(v['haciaDentro']).normalized()); S.collection.objects.link(o)
for i, v in enumerate(D['lamparas']):
    l = bpy.data.lights.new(f'Foco {i + 1}', 'AREA'); l.shape = 'DISK'; l.size = v['radio'] * 2; l.energy = 4; l.color = (1, 0.72, 0.44); l.spread = math.radians(150)
    o = bpy.data.objects.new(l.name, l); o.location = z(v['centro']); S.collection.objects.link(o)
if D['sol']:
    l = bpy.data.lights.new('Sol', 'SUN'); l.energy = D['sol']['fuerza']; l.color = D['sol']['color']; l.angle = math.radians(0.53)
    o = bpy.data.objects.new('Sol', l); o.rotation_mode = 'QUATERNION'; o.rotation_quaternion = z(D['sol']['direccion']).to_track_quat('Z', 'Y'); S.collection.objects.link(o)

for m in bpy.data.materials:  # el cristal deja pasar la luz sin ruido
    if m.name.startswith('cristal') and m.use_nodes:
        t = m.node_tree; t.nodes.clear(); o = t.nodes.new('ShaderNodeOutputMaterial'); mx = t.nodes.new('ShaderNodeMixShader'); tr = t.nodes.new('ShaderNodeBsdfTransparent'); gl = t.nodes.new('ShaderNodeBsdfGlossy'); fr = t.nodes.new('ShaderNodeFresnel'); fr.inputs[0].default_value = 1.15; gl.inputs['Roughness'].default_value = 0.0
        t.links.new(fr.outputs[0], mx.inputs[0]); t.links.new(tr.outputs[0], mx.inputs[1]); t.links.new(gl.outputs[0], mx.inputs[2]); t.links.new(mx.outputs[0], o.inputs[0])

cams = [bpy.data.objects.get(c['objeto']) for c in D['camaras']]; cams = [(c, D['camaras'][i]['nombre']) for i, c in enumerate(cams) if c]
S.camera = cams[max(0, A.camara - 1)][0]; S.render.resolution_x = A.ancho; S.render.resolution_y = round(A.ancho * 9 / 16); S.render.resolution_percentage = 100
if A.guardar: bpy.ops.file.pack_all(); bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(A.guardar))

def medir():
    """Una foto pequeña para saber cuánta luz hay y abrir el diafragma como lo haría una cámara."""
    import numpy as np
    f = os.path.join(A.salida, '_medida.exr'); r = S.render; a = (r.resolution_percentage, C.samples, r.image_settings.file_format, S.view_settings.exposure); r.resolution_percentage = max(2, round(24000 / r.resolution_x)); C.samples = 48; r.image_settings.file_format = 'OPEN_EXR'; r.filepath = f; bpy.ops.render.render(write_still=True)
    i = bpy.data.images.load(f); q = np.array(i.pixels[:]).reshape(-1, 4)[:, :3]; bpy.data.images.remove(i); os.remove(f); r.resolution_percentage, C.samples, r.image_settings.file_format, S.view_settings.exposure = a
    l = np.sort(q @ np.array([0.2126, 0.7152, 0.0722])); m = l[int(len(l) * 0.12):int(len(l) * 0.82)]; g = min(0.36 / max(float(np.exp(np.log(m + 1e-4).mean())), 1e-4), 4.5 / max(float(l[int(len(l) * 0.86)]), 1e-4)); return math.log2(g)

if not A.montar:
    os.makedirs(A.salida, exist_ok=True)
    for i, (c, nombre) in enumerate(cams):
        if A.camara and i != A.camara - 1: continue
        S.camera = c; S.view_settings.exposure = medir() + A.ev; S.render.image_settings.file_format = 'PNG'; S.render.image_settings.color_depth = '16'; S.render.filepath = os.path.join(A.salida, f'{i + 1:02d} {nombre}.png'); bpy.ops.render.render(write_still=True); print('LISTO', S.render.filepath)
