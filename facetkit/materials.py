"""Physically based material library (Cycles / Principled BSDF).

Every function returns a bpy material. Inputs that do not exist in an older
Blender build are skipped silently, so scenes keep working on Blender 4.2+.
"""
import bpy

_CACHE = {}


def _set(node, name, value):
    if name in node.inputs:
        try:
            node.inputs[name].default_value = value
        except Exception:
            pass


def principled(name, color=(0.8, 0.8, 0.8), metal=0.0, rough=0.3, ior=1.5, trans=0.0,
               aniso=0.0, coat=0.0, coat_rough=0.03, spec=0.5, abbe=0.0, thin_film=0.0,
               emission=None, emission_strength=0.0):
    """Generic Principled material. `abbe` > 0 turns on spectral dispersion (fire)."""
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    p = m.node_tree.nodes['Principled BSDF']
    _set(p, 'Base Color', (*color, 1.0))
    _set(p, 'Metallic', metal)
    _set(p, 'Roughness', rough)
    _set(p, 'IOR', ior)
    _set(p, 'Transmission Weight', trans)
    _set(p, 'Anisotropic', aniso)
    _set(p, 'Coat Weight', coat)
    _set(p, 'Coat Roughness', coat_rough)
    _set(p, 'Specular IOR Level', spec)
    if abbe:
        _set(p, 'Transmission Dispersion Scale', 1.0)
        _set(p, 'Transmission Dispersion Abbe Number', abbe)
    if thin_film:
        _set(p, 'Thin Film Thickness', thin_film)
        _set(p, 'Thin Film IOR', 1.38)
    if emission is not None:
        _set(p, 'Emission Color', (*emission, 1.0))
        _set(p, 'Emission Strength', emission_strength)
    m['facet'] = dict(ior=ior, trans=trans, metal=metal, rough=rough, abbe=abbe, thin_film=thin_film)
    return m


def _once(key, fn):
    if key not in _CACHE or _CACHE[key].name not in bpy.data.materials:
        _CACHE[key] = fn()
    return _CACHE[key]


# ---------------------------------------------------------------- gemstones
def diamond():
    return _once('diamond', lambda: principled('diamond', (1, 1, 1), 0, 0, ior=2.417, trans=1, abbe=55))


def sapphire(color=(0.05, 0.12, 0.85)):
    return principled('sapphire', color, 0, 0, ior=1.77, trans=1, abbe=70)


def ruby():
    return principled('ruby', (0.75, 0.02, 0.06), 0, 0, ior=1.77, trans=1, abbe=70)


def emerald():
    return principled('emerald', (0.03, 0.6, 0.25), 0, 0, ior=1.58, trans=1, abbe=55)


# ---------------------------------------------------------------- metals
METALS = {
    'white_gold': (0.86, 0.87, 0.88),
    'platinum': (0.83, 0.84, 0.85),
    'steel': (0.78, 0.79, 0.80),
    'titanium': (0.62, 0.60, 0.58),
    'yellow_gold': (1.00, 0.78, 0.40),
    'rose_gold': (0.96, 0.66, 0.55),
    'black_pvd': (0.05, 0.05, 0.055),
    'copper': (0.95, 0.60, 0.45),
}


def metal(kind='white_gold', rough=0.07, aniso=0.0, name=None):
    return principled(name or f'{kind}_r{int(round(rough * 100)):02d}', METALS.get(kind, kind), 1.0, rough, aniso=aniso)


def brushed(kind='white_gold', rough=0.22):
    return metal(kind, rough, aniso=0.8, name=f'{kind}_brushed')


def blued_steel(color=(0.06, 0.14, 0.62)):
    return principled('blued_steel', color, 1.0, 0.18, coat=0.6)


# ---------------------------------------------------------------- dielectrics
def sapphire_crystal():
    """Watch / lens glass with an anti-reflective thin-film coating."""
    return principled('crystal', (1, 1, 1), 0, 0, ior=1.77, trans=1, thin_film=110)


def glass(color=(1, 1, 1), rough=0.0, ior=1.5):
    return principled('glass', color, 0, rough, ior=ior, trans=1)


def lacquer(color=(0.02, 0.06, 0.55), rough=0.12):
    return principled('lacquer', color, 0, rough, coat=1.0)


def plastic(color=(0.05, 0.05, 0.05), rough=0.35):
    return principled('plastic', color, 0, rough, coat=0.2)


def rubber(color=(0.02, 0.02, 0.02)):
    return principled('rubber', color, 0, 0.75, spec=0.2)


def ceramic(color=(0.02, 0.02, 0.025)):
    return principled('ceramic', color, 0, 0.08, coat=0.8)


def emissive(color=(1, 1, 1), strength=10.0):
    return principled('emissive', (0, 0, 0), 0, 0.5, emission=color, emission_strength=strength)


def leather_croc(dark=(0.001, 0.003, 0.035), light=(0.0022, 0.008, 0.065), scale=(0.8, 1.25, 0.8)):
    """Leather with procedural crocodile scales (Voronoi edge bump). Default: deep navy."""
    m = bpy.data.materials.new('croc_leather')
    m.use_nodes = True
    nt = m.node_tree
    p = nt.nodes['Principled BSDF']
    _set(p, 'Roughness', 0.5); _set(p, 'Coat Weight', 0.1); _set(p, 'Coat Roughness', 0.25); _set(p, 'Specular IOR Level', 0.1)
    tc = nt.nodes.new('ShaderNodeTexCoord')
    mp = nt.nodes.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = scale
    vor = nt.nodes.new('ShaderNodeTexVoronoi'); vor.feature = 'DISTANCE_TO_EDGE'
    rng = nt.nodes.new('ShaderNodeMapRange'); rng.inputs['From Max'].default_value = 0.08
    bump = nt.nodes.new('ShaderNodeBump'); bump.inputs['Strength'].default_value = 0.65; bump.inputs['Distance'].default_value = 0.25
    mix = nt.nodes.new('ShaderNodeMixRGB')
    mix.inputs['Color1'].default_value = (*dark, 1); mix.inputs['Color2'].default_value = (*light, 1)
    nt.links.new(tc.outputs['Object'], mp.inputs['Vector']); nt.links.new(mp.outputs['Vector'], vor.inputs['Vector'])
    nt.links.new(vor.outputs['Distance'], rng.inputs['Value']); nt.links.new(rng.outputs['Result'], bump.inputs['Height'])
    nt.links.new(rng.outputs['Result'], mix.inputs['Fac']); nt.links.new(mix.outputs['Color'], p.inputs['Base Color'])
    nt.links.new(bump.outputs['Normal'], p.inputs['Normal'])
    m['facet'] = dict(kind='leather_croc')
    return m


def describe(m):
    """One-line physical summary used by the terminal cut."""
    d = dict(m.get('facet', {})) if m.get('facet') is not None else {}
    if not d:
        return None
    if d.get('kind'):
        return d['kind'].replace('_', ' ')
    if d.get('trans', 0) > 0.5:
        s = f"IOR {d.get('ior', 1.5):.3f}"
        if d.get('abbe'):
            s += f" · abbe {d['abbe']:.0f} → fire"
        if d.get('thin_film'):
            s += f" · AR film {d['thin_film']:.0f} nm"
        return s
    if d.get('metal', 0) > 0.5:
        return f"metal · rough {d.get('rough', 0):.2f}"
    return f"rough {d.get('rough', 0):.2f}"
