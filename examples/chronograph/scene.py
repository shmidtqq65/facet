"""Diamond chronograph: white gold, 40-baguette bezel, pavé dial, blue sapphire
markers, mechanical movement, navy croc strap. Original design, no brand.
Units: mm. Dial faces +Z, crown at +X (3 o'clock), 12 o'clock at +Y."""
import math, os, random
import facetkit as fk

HERE = os.path.dirname(os.path.abspath(__file__))
TAU = math.tau

SCENE = dict(
    title='Diamond Chronograph',
    prompt=('recreate the watch from the photo as an original piece: white gold, baguette bezel, '
            'pavé dial, blue numerals. no logos. path-traced, 60 fps.'),
)


def build():
    random.seed(7)
    WG = fk.metal('white_gold', 0.07)
    WGB = fk.brushed('white_gold')
    DIA = fk.diamond()
    SAPH = fk.sapphire()
    ENAMEL = fk.lacquer((0.02, 0.06, 0.55))
    CRYSTAL = fk.sapphire_crystal()
    SILVER = fk.principled('silver_dial', (0.8, 0.81, 0.83), 1.0, 0.18, aniso=0.6)
    BLUED = fk.blued_steel()
    LEATHER = fk.leather_croc()

    W = fk.root('WATCH')
    # ---- case, lugs, caseback, bezel
    fk.revolve('case', [(15.4, -6.2), (19.6, -6.2), (20.4, -5.2), (20.9, -2.0), (20.9, 1.2), (20.2, 2.2), (15.4, 2.2)], WG, parent=W)
    lugs = []
    for sy in (1, -1):
        for sx in (1, -1):
            lugs.append(fk.box(f'lug{sx}{sy}', (3.2, 9.0, 4.6), (sx * 9.0, sy * 22.6, -2.2), WG, bevel=1.1, segments=5, parent=W))
    caseback = fk.revolve('caseback', [(0.0, -7.4), (17.5, -7.4), (19.4, -6.9), (19.6, -6.25), (0.0, -6.25)], WGB, parent=W)
    bezel = fk.revolve('bezel', [(15.6, 2.25), (20.6, 2.25), (20.8, 2.9), (20.2, 3.7), (19.9, 3.7), (19.9, 1.8),
                                 (16.4, 1.8), (16.4, 3.7), (16.0, 3.7), (15.6, 3.3)], WG, parent=W)
    baguettes = fk.ring_of_baguettes(40, 16.5, 19.8, 3.02, W, DIA)

    # ---- dial, subdials, numerals, markers
    dial = fk.cylinder('dial', 15.3, 0.5, (0, 0, -0.4), WG, segments=128, parent=W)
    SUBS = [(7.0, 0.0), (-7.0, 0.0)]
    subdials, subticks = [], []
    for k, (sx, sy) in enumerate(SUBS):
        s = fk.revolve(f'subdial{k}', [(0.0, 0.18), (3.55, 0.18), (3.65, 0.42), (3.85, 0.42), (3.85, 0.25), (0.0, 0.25)], SILVER, segments=128, parent=W)
        s.location = (sx, sy, 0.0); subdials.append(s)
        for t in range(30):
            a = TAU * t / 30; ln = 0.55 if t % 5 == 0 else 0.3
            subticks.append(fk.box(f'subtick{k}_{t}', (ln, 0.07, 0.05), (sx + (3.2 - ln / 2) * math.cos(a), sy + (3.2 - ln / 2) * math.sin(a), 0.43), WG, rot=(0, 0, a), parent=W))
    numerals = [fk.text('XII', (0, 11.4, 0.55), 2.9, ENAMEL, fk.FONT_SERIF, parent=W),
                fk.text('VI', (0, -11.4, 0.55), 2.9, ENAMEL, fk.FONT_SERIF, parent=W)]
    marker_mesh = fk.baguette(0.7, 0.7, 2.2, 0.35, 0.55, SAPH)
    markers, settings = [], []
    HOURS = [1, 2, 4, 5, 7, 8, 10, 11]
    for h in HOURS:
        a = math.pi / 2 - TAU * h / 12
        markers.append(fk.instance(marker_mesh, f'hour{h}', (12.2 * math.cos(a), 12.2 * math.sin(a), 0.62), a, parent=W))
        settings.append(fk.box(f'setting{h}', (2.5, 0.95, 0.35), (12.2 * math.cos(a), 12.2 * math.sin(a), 0.42), WG, rot=(0, 0, a), bevel=0.08, parent=W))

    # ---- pavé
    avoid = [(sx, sy, 4.1) for sx, sy in SUBS] + [(0, 11.5, 2.05), (0, -11.5, 1.75), (0, 0, 1.1)]
    for h in HOURS:
        a = math.pi / 2 - TAU * h / 12; avoid.append((12.2 * math.cos(a), 12.2 * math.sin(a), 1.45))

    def inside(x, y):
        return math.hypot(x, y) <= 14.7 and all(math.hypot(x - ax, y - ay) >= ar for ax, ay, ar in avoid)
    pave, beads = fk.pave_hex(inside, 0.92, 0.42, 0.3844, W, bead_r=0.13, bead_z=0.4, metal=WG, material=DIA, extent=17)

    # ---- hands
    def hand(name, length, width, z, rot):
        pts = [(0, -2.2), (width / 2, 0), (width * 0.38, length * 0.7), (0, length), (-width * 0.38, length * 0.7), (-width / 2, 0)]
        ob = fk.extrude_outline(name, pts, z, z + 0.12, WG, parent=W)
        fk.cylinder(name + '_hub', 0.9, 0.3, (0, 0, z + 0.05), WG, segments=48, parent=ob)
        ob.rotation_euler = (0, 0, rot)
        return ob
    h_hour = hand('hand_hour', 8.0, 1.6, 1.0, math.radians(55))
    h_min = hand('hand_min', 12.6, 1.25, 1.45, math.radians(-60))
    chrono = fk.box('chrono_sec', (0.18, 15.5, 0.08), (0, 5.2, 1.95), BLUED, parent=W)
    chrono_hub = fk.cylinder('chrono_hub', 0.55, 0.3, (0, 0, 1.95), BLUED, segments=40, parent=W)
    subhands = []
    for k, (sx, sy) in enumerate(SUBS):
        ang = math.radians(40 + 70 * k)
        sh = fk.box(f'subhand{k}', (0.16, 2.9, 0.06), (sx - 1.2 * math.sin(ang), sy + 1.2 * math.cos(ang), 0.6), BLUED, rot=(0, 0, ang), parent=W)
        subhands += [sh, fk.cylinder(f'subhub{k}', 0.35, 0.2, (sx, sy, 0.62), BLUED, segments=32, parent=W)]

    # ---- crystal, crown, pushers
    crystal = fk.revolve('crystal', [(0.0, 3.75), (15.95, 3.75), (15.95, 4.0), (15.75, 4.25), (0.0, 4.25)], CRYSTAL, parent=W)
    fk.cylinder('crown', 2.6, 3.2, (22.4, 0, -2.0), WG, segments=40, rot=(0, math.pi / 2, 0), bevel=0.25, parent=W)
    for i in range(24):
        a = TAU * i / 24
        fk.box(f'flute{i}', (3.0, 0.22, 0.22), (22.4, 2.62 * math.cos(a), -2.0 + 2.62 * math.sin(a)), WG, rot=(a, 0, 0), parent=W)
    for sgn in (1, -1):
        a = math.radians(32) * sgn
        fk.box(f'pusher{sgn}', (3.4, 2.2, 2.0), (22.0 * math.cos(a), 22.0 * math.sin(a), -2.0), WG, rot=(0, 0, a), bevel=0.55, parent=W)

    # ---- lug pavé
    small = fk.brilliant(0.48, DIA)
    for lg in lugs:
        x0, y0 = lg.location.x, lg.location.y
        for rr in range(2):
            for i in range(8):
                yy = y0 - 3.4 + i * 0.98 if y0 > 0 else y0 + 3.4 - i * 0.98
                fk.instance(small, 'lugpave', (x0 - 0.52 + rr * 1.04, yy, 0.2), random.random() * TAU, parent=W)

    # ---- strap
    straps = [_strap(+1, LEATHER, W), _strap(-1, LEATHER, W)]

    # ---- mechanical movement (CAD model built with Forma, exported as GLB)
    RUBY, GOLD = fk.ruby(), fk.metal('yellow_gold', 0.16)
    keep = {'balance', 'balance_cock', 'barrel', 'barrel_bridge', 'center', 'escape', 'fourth', 'hairspring', 'mainplate',
            'pallet', 'pallet_bridge', 'pallet_stones', 'ratchet', 'screws', 'third', 'train_bridge', 'jewels'}

    def remap(n):
        return RUBY if n.startswith('ruby') else GOLD if n.startswith('gold') else BLUED if n.startswith('blued') else WGB if n.startswith('rhodium') else WG
    movement = fk.root('MOVEMENT')
    parts = fk.import_glb(os.path.join(HERE, 'movement.glb'), keep=keep, remap=remap, parent=movement)
    _fit_movement(movement, parts, W)

    layers = [
        fk.Layer('crystal', [crystal], 62),
        fk.Layer('baguettes', baguettes, 52),
        fk.Layer('bezel', [bezel], 44),
        fk.Layer('hands', [(h_min, 37), (h_hour, 34.5), (chrono, 39.5), (chrono_hub, 39.5)] + [(o, 32) for o in subhands], 32),
        fk.Layer('markers', markers + numerals + settings, 26),
        fk.Layer('pavé', pave + [beads], 18),
        fk.Layer('dial', [dial] + subdials + subticks, 9),
        fk.Layer('caseback', [caseback], -52),
        fk.Layer('movement', [movement], -24),
    ]
    return fk.Product(
        W, radius=24, layers=layers,
        detach=[fk.Detach('strap 12h', [straps[0]], (0, 80, -12)), fk.Detach('strap 6h', [straps[1]], (0, -80, -12))],
        stats={'brilliant facets': 57, 'baguettes': 40, 'pavé stones': len(pave), 'movement parts': len(parts)},
        min_gap=1.0, center=(0, 0, 0))


def _strap(sign, mat, parent):
    import bmesh
    bm = bmesh.new(); rows = []
    n = 40
    for i in range(n + 1):
        t = i / n; ang = t * math.radians(78); R = 26.0
        y = 21.0 + R * math.sin(ang); z = -1.2 - R * (1 - math.cos(ang))
        w = 19.2 - 3.0 * t; th = 3.2 - 0.9 * t
        rows.append([bm.verts.new((xx, sign * y, z + dd * math.cos(ang))) for xx, dd in [(-w / 2, 0), (w / 2, 0), (w / 2, -th), (-w / 2, -th)]])
    for i in range(n):
        A, B = rows[i], rows[i + 1]
        for j in range(4):
            k = (j + 1) % 4
            bm.faces.new((A[j], A[k], B[k], B[j]) if sign > 0 else (A[j], B[j], B[k], A[k]))
    bm.faces.new(rows[0] if sign < 0 else rows[0][::-1]); bm.faces.new(rows[-1][::-1] if sign < 0 else rows[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    ob = fk.from_bmesh('strap' + ('12' if sign > 0 else '6'), bm, mat, smooth=True, parent=parent)
    md = ob.modifiers.new('bevel', 'BEVEL'); md.width = 0.6; md.segments = 4; md.limit_method = 'ANGLE'
    md2 = ob.modifiers.new('sub', 'SUBSURF'); md2.levels = 1; md2.render_levels = 2
    return ob


def _fit_movement(mv, parts, watch):
    """Movement plate faces the dial, sits just under it, squashed to fit the case height."""
    import bpy
    from mathutils import Vector
    def zc(name):
        o = [p for p in parts if p.name.startswith(name)][0]
        return sum((o.matrix_world @ Vector(c)).z for c in o.bound_box) / 8
    if zc('mainplate') > zc('train_bridge'):
        mv.rotation_euler = (math.pi, 0, 0)
    bpy.context.view_layer.update()
    bb = fk.local_bbox(parts, mv)
    h = bb[1].z - bb[0].z
    mv.scale = (1, 1, min(1.0, 5.2 / h))
    mv.parent = watch
    mv.location = (0, 0, 0)
    bpy.context.view_layer.update()
    top = fk.local_bbox(parts, watch)[1].z
    mv.location = (0, 0, -0.95 - top)
