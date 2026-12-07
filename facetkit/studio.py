"""Product studio: procedural softbox environment + key/strip lights + small hard
'spark' lights that make diamonds and polished metal sparkle. Everything scales
with the product radius, so a 20 mm ring and a 300 mm sneaker are lit the same way."""
import bpy, math
import numpy as np
from mathutils import Vector

REF_R = 24.0  # the rig was tuned on a 24 mm-radius watch


def _env_image(w=1024, h=512):
    """Equirectangular studio modelled on a classic product-photography HDRI: dark ceiling,
    one small very hot source (sparkle), one tall softbox panel, a softly lit floor."""
    u = (np.arange(w) + 0.5) / w
    v = (np.arange(h) + 0.5) / h
    U, V = np.meshgrid(u, v)
    img = np.full((h, w), 0.01, np.float32)

    def box(u0, u1, v0, v1, val, feather=0.01):
        fx = np.clip(np.minimum(U - u0, u1 - U) / feather, 0, 1)
        fy = np.clip(np.minimum(V - v0, v1 - V) / feather, 0, 1)
        return val * fx * fy
    img += box(0.0, 1.0, 0.62, 0.75, 0.37, 0.03) + box(0.0, 1.0, 0.75, 1.0, 0.6, 0.03)   # lit floor
    img += box(0.10, 0.40, 0.56, 0.66, 0.14, 0.05)                                        # floor bounce
    img += box(0.125, 0.375, 0.375, 0.625, 0.17, 0.06)                                    # dim card
    img += box(0.185, 0.215, 0.235, 0.300, 420.0, 0.004)                                  # small hot source
    img += box(0.630, 0.705, 0.370, 0.610, 12.0, 0.01)                                    # tall softbox
    img += box(0.600, 0.640, 0.240, 0.340, 0.4, 0.02)
    rgba = np.zeros((h, w, 4), np.float32)
    rgba[..., 0] = img; rgba[..., 1] = img; rgba[..., 2] = img; rgba[..., 3] = 1
    im = bpy.data.images.new('facet_studio', w, h, alpha=True, float_buffer=True)
    im.pixels.foreach_set(np.flipud(rgba).ravel())
    try:
        im.pack()
    except Exception:
        pass
    return im


def setup(radius=REF_R, env_strength=0.9, backdrop=(0.012, 0.013, 0.016), spark_energy=16000.0):
    scn = bpy.context.scene
    s = radius / REF_R
    world = bpy.data.worlds.new('facet_world'); scn.world = world; world.use_nodes = True
    wn = world.node_tree; bg = wn.nodes['Background']
    env = wn.nodes.new('ShaderNodeTexEnvironment'); env.image = _env_image()
    lp = wn.nodes.new('ShaderNodeLightPath'); mix = wn.nodes.new('ShaderNodeMixShader')
    bg2 = wn.nodes.new('ShaderNodeBackground')
    bg.inputs['Strength'].default_value = env_strength
    bg2.inputs['Color'].default_value = (*backdrop, 1); bg2.inputs['Strength'].default_value = 1.0
    wn.links.new(env.outputs['Color'], bg.inputs['Color'])
    out = wn.nodes['World Output']
    wn.links.new(bg.outputs['Background'], mix.inputs[1]); wn.links.new(bg2.outputs['Background'], mix.inputs[2])
    wn.links.new(lp.outputs['Is Camera Ray'], mix.inputs['Fac']); wn.links.new(mix.outputs['Shader'], out.inputs['Surface'])
    col = scn.collection
    lights = []

    def area(name, loc, size, energy, color, size_y):
        ld = bpy.data.lights.new(name, 'AREA'); ld.energy = energy * s * s; ld.color = color
        ld.shape = 'RECTANGLE'; ld.size = size * s; ld.size_y = size_y * s
        ob = bpy.data.objects.new(name, ld); col.objects.link(ob)
        ob.location = Vector(loc) * s
        ob.rotation_euler = (-ob.location).to_track_quat('-Z', 'Y').to_euler()
        lights.append(ob)
    area('softbox_top', (0, 30, 120), 90, 60000, (0.97, 0.98, 1.0), 40)
    area('strip_left', (-110, 20, 40), 12, 18000, (0.98, 0.99, 1.0), 110)
    area('strip_right', (110, -10, 30), 10, 14000, (0.93, 0.96, 1.0), 110)
    sparks = [(-60, 80, 90), (70, 60, 100), (20, -90, 110), (-80, -40, 70), (40, 100, 60),
              (-30, -110, 80), (100, 20, 90), (-100, 60, 110), (60, -70, 70), (0, 40, 140)]
    for i, p in enumerate(sparks):
        ld = bpy.data.lights.new(f'spark{i}', 'POINT'); ld.energy = spark_energy * s * s; ld.shadow_soft_size = 0.35 * s
        ob = bpy.data.objects.new(f'spark{i}', ld); col.objects.link(ob); ob.location = Vector(p) * s
        lights.append(ob)
    return dict(softboxes=3, sparks=len(sparks), env='procedural studio')
