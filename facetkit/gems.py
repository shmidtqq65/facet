"""Procedural gemstone cuts and settings."""
import bpy, bmesh, math, random
from mathutils import Vector
from . import geo, materials

TAU = math.tau


def _hull_mesh(name, pts, material):
    bm = bmesh.new()
    vs = [bm.verts.new(p) for p in pts]
    bmesh.ops.convex_hull(bm, input=vs)
    bmesh.ops.dissolve_limit(bm, angle_limit=0.002, verts=bm.verts, edges=bm.edges)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    if material is not None:
        me.materials.append(material)
    return me


def brilliant(r, material=None):
    """Round brilliant (57-facet style), girdle radius r, table facing +Z.
    Proportions: table 57 %, crown 16.2 %, pavilion 43.1 % of diameter."""
    d = 2 * r; hc, gt, pd = 0.162 * d, 0.02 * d, 0.431 * d
    pts = []
    for i in range(8):
        a = TAU * i / 8 + TAU / 16; pts.append((0.57 * r * math.cos(a), 0.57 * r * math.sin(a), hc))
    for i in range(8):
        a = TAU * i / 8; pts.append((0.79 * r * math.cos(a), 0.79 * r * math.sin(a), hc * 0.52))
    for i in range(16):
        a = TAU * i / 16
        pts += [(r * math.cos(a), r * math.sin(a), gt), (r * math.cos(a), r * math.sin(a), -gt)]
    for i in range(8):
        a = TAU * i / 8 + TAU / 16; pts.append((0.5 * r * math.cos(a), 0.5 * r * math.sin(a), -pd * 0.5))
    pts.append((0, 0, -pd))
    return _hull_mesh('brilliant', pts, material or materials.diamond())


def baguette(w_in, w_out, length, crown=0.55, depth=1.05, material=None):
    """Tapered baguette (step cut). Length runs along +X, table faces +Z."""
    def ring(sx, sy, z):
        return [(-length / 2 * sx, -w_in / 2 * sy, z), (length / 2 * sx, -w_out / 2 * sy, z),
                (length / 2 * sx, w_out / 2 * sy, z), (-length / 2 * sx, w_in / 2 * sy, z)]
    pts = ring(0.78, 0.62, crown) + ring(0.93, 0.86, crown * 0.55) + ring(1, 1, 0.02) + ring(1, 1, -0.02) \
        + ring(0.8, 0.55, -depth * 0.5) + ring(0.55, 0.12, -depth)
    return _hull_mesh('baguette', pts, material or materials.diamond())


def stone_depth(r):
    return 0.431 * 2 * r


def ring_of_baguettes(n, r_in, r_out, z, parent, material=None, gap=0.12, crown=0.55, depth=1.05):
    """Channel-set ring of n tapered baguettes between radii r_in..r_out (a bezel)."""
    L = r_out - r_in - 0.08; rm = (r_in + r_out) / 2
    me = baguette(TAU * r_in / n - gap, TAU * r_out / n - gap, L, crown, depth, material)
    out = []
    for i in range(n):
        a = TAU * i / n
        out.append(geo.instance(me, f'baguette{i:02d}', (rm * math.cos(a), rm * math.sin(a), z), a, parent=parent))
    return out


def ring_of_brilliants(n, radius, r_stone, z, parent, material=None, rot_offset=0.0):
    me = brilliant(r_stone, material)
    out = []
    for i in range(n):
        a = TAU * i / n + rot_offset
        out.append(geo.instance(me, f'halo{i:02d}', (radius * math.cos(a), radius * math.sin(a), z), random.random() * TAU, parent=parent))
    return out


def pave_hex(inside, pitch, r_stone, z_girdle, parent, bead_r=None, bead_z=None, metal=None, material=None, extent=40, seed=7):
    """Hex-grid pavé. `inside(x, y)` -> True where a stone may sit.
    Returns (stones, beads_object). Beads are the tiny metal prongs between stones,
    merged into one mesh so thousands cost nothing."""
    random.seed(seed)
    me = brilliant(r_stone, material)
    stones = []
    n = int(extent / pitch) + 2
    for row in range(-n, n + 1):
        y = row * pitch * math.sqrt(3) / 2
        for c in range(-n, n + 1):
            x = c * pitch + (row % 2) * pitch / 2
            if inside(x, y):
                stones.append(geo.instance(me, f'pave{len(stones):04d}', (x, y, z_girdle), random.random() * TAU, parent=parent))
    beads = None
    if metal is not None:
        bead_r = bead_r or pitch * 0.14
        bead_z = bead_z if bead_z is not None else z_girdle + 0.02
        bm = bmesh.new()
        for o in stones:
            x, y = o.location.x, o.location.y
            for ang in (math.radians(30), math.radians(90)):
                bx = x + pitch / math.sqrt(3) * math.cos(ang); by = y + pitch / math.sqrt(3) * math.sin(ang)
                if inside(bx, by):
                    res = bmesh.ops.create_icosphere(bm, subdivisions=2, radius=bead_r)
                    for v in res['verts']:
                        v.co += Vector((bx, by, bead_z))
        beads = geo.from_bmesh('pave_beads', bm, metal, smooth=True, parent=parent)
    return stones, beads
