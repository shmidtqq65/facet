"""Geometry helpers. Convention: 1 Blender unit = 1 millimetre, the product's
"face" points to +Z, its most interesting side detail points to +X."""
import bpy, bmesh, math
from mathutils import Vector, Matrix

TAU = math.tau


def _col():
    return bpy.context.scene.collection


def root(name='PRODUCT'):
    """Empty that holds the whole product. Everything you build should be parented to it."""
    ob = bpy.data.objects.new(name, None)
    _col().objects.link(ob)
    return ob


def from_bmesh(name, bm, material, smooth=False, parent=None, sharp_angle=None):
    if sharp_angle is not None:
        for e in bm.edges:
            if len(e.link_faces) == 2 and e.calc_face_angle(0) > math.radians(sharp_angle):
                e.smooth = False
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me); bm.free()
    ob = bpy.data.objects.new(name, me)
    _col().objects.link(ob)
    if material is not None:
        me.materials.append(material)
    if smooth:
        for f in me.polygons:
            f.use_smooth = True
    if parent:
        ob.parent = parent
    return ob


def revolve(name, profile, material, segments=192, parent=None, sharp_angle=28):
    """Lathe a closed (r, z) profile around the Z axis. Angle-based sharp edges keep
    hard corners crisp while curved flanks stay smooth (no 'lens' artefacts on glass)."""
    bm = bmesh.new(); rings = []
    for i in range(segments):
        a = TAU * i / segments; ca, sa = math.cos(a), math.sin(a)
        rings.append([bm.verts.new((r * ca, r * sa, z)) for r, z in profile])
    n = len(profile)
    for i in range(segments):
        A, B = rings[i], rings[(i + 1) % segments]
        for j in range(n):
            k = (j + 1) % n
            try:
                bm.faces.new((A[j], B[j], B[k], A[k]))
            except ValueError:
                pass
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return from_bmesh(name, bm, material, smooth=True, parent=parent, sharp_angle=sharp_angle)


def box(name, size, loc, material, rot=(0, 0, 0), bevel=0.0, segments=3, parent=None):
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        v.co = Vector((v.co.x * size[0], v.co.y * size[1], v.co.z * size[2]))
    ob = from_bmesh(name, bm, material, parent=parent)
    ob.location = loc; ob.rotation_euler = rot
    if bevel:
        md = ob.modifiers.new('bevel', 'BEVEL'); md.width = bevel; md.segments = segments; md.limit_method = 'ANGLE'
    return ob


def cylinder(name, r, h, loc, material, segments=64, rot=(0, 0, 0), bevel=0.0, parent=None):
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=segments, radius1=r, radius2=r, depth=h)
    ob = from_bmesh(name, bm, material, smooth=True, parent=parent, sharp_angle=40)
    ob.location = loc; ob.rotation_euler = rot
    if bevel:
        md = ob.modifiers.new('bevel', 'BEVEL'); md.width = bevel; md.segments = 3; md.limit_method = 'ANGLE'
    return ob


def sphere(name, r, loc, material, subdiv=3, parent=None):
    bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=subdiv, radius=r)
    ob = from_bmesh(name, bm, material, smooth=True, parent=parent)
    ob.location = loc
    return ob


def extrude_outline(name, pts, z0, z1, material, parent=None, bevel=0.0):
    """Extrude a closed 2D outline [(x, y), ...] between z0 and z1."""
    bm = bmesh.new()
    bot = [bm.verts.new((x, y, z0)) for x, y in pts]
    top = [bm.verts.new((x, y, z1)) for x, y in pts]
    bm.faces.new(bot[::-1]); bm.faces.new(top)
    n = len(pts)
    for i in range(n):
        bm.faces.new((bot[i], bot[(i + 1) % n], top[(i + 1) % n], top[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    ob = from_bmesh(name, bm, material, parent=parent)
    if bevel:
        md = ob.modifiers.new('bevel', 'BEVEL'); md.width = bevel; md.segments = 3; md.limit_method = 'ANGLE'
    return ob


def instance(mesh, name, loc, rotz=0.0, material=None, parent=None, scale=1.0, rot=None):
    """Linked duplicate of a mesh (cheap: hundreds of stones share one mesh)."""
    ob = bpy.data.objects.new(name, mesh)
    _col().objects.link(ob)
    ob.location = loc
    ob.rotation_euler = rot if rot is not None else (0, 0, rotz)
    ob.scale = (scale,) * 3
    if material is not None:
        ob.material_slots[0].link = 'OBJECT'
        ob.material_slots[0].material = material
    if parent:
        ob.parent = parent
    return ob


def text(body, loc, size, material, font_path=None, extrude=0.12, parent=None, rot=(0, 0, 0)):
    cu = bpy.data.curves.new(body, 'FONT'); cu.body = body
    if font_path:
        try:
            cu.font = bpy.data.fonts.load(font_path)
        except Exception:
            pass
    cu.size = size; cu.extrude = extrude; cu.align_x = 'CENTER'; cu.align_y = 'CENTER'; cu.bevel_depth = 0.02
    ob = bpy.data.objects.new(body, cu); _col().objects.link(ob)
    ob.location = loc; ob.rotation_euler = rot
    cu.materials.append(material)
    if parent:
        ob.parent = parent
    return ob


def import_glb(path, keep=None, remap=None, parent=None):
    """Import a glTF/GLB (e.g. a CAD movement exported by Forma). `keep`: set of node
    names to keep, `remap`: function(old_material_name) -> new material."""
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=path)
    new = [o for o in bpy.data.objects if o not in before]
    out = []
    for o in new:
        if o.type != 'MESH':
            continue
        if keep and o.name.split('.')[0] not in keep:
            bpy.data.objects.remove(o); continue
        out.append(o)
        if remap:
            for sl in o.material_slots:
                nm = sl.material.name if sl.material else ''
                new_m = remap(nm)
                if new_m is not None:
                    sl.material = new_m
    for o in list(bpy.data.objects):
        if o in new and o.type == 'EMPTY' and o.name in bpy.data.objects and not o.children:
            bpy.data.objects.remove(o)
    if parent:
        names = {o.name for o in out}
        for o in out:
            if o.parent is None or o.parent.name not in names:
                mw = o.matrix_world.copy(); o.parent = parent; o.matrix_world = mw
    return out


def local_bbox(objs, ref):
    """Axis-aligned bounds of objects expressed in `ref` local space."""
    inv = ref.matrix_world.inverted()
    pts = []
    for o in objs:
        if o.type in ('MESH', 'CURVE', 'FONT'):
            pts += [inv @ o.matrix_world @ Vector(c) for c in o.bound_box]
        for ch in o.children_recursive:
            if ch.type in ('MESH', 'CURVE', 'FONT'):
                pts += [inv @ ch.matrix_world @ Vector(c) for c in ch.bound_box]
    if not pts:
        return None
    mn = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts)))
    mx = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
    return mn, mx
