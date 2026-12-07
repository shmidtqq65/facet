"""The film engine: five-shot product film + clean exploded teardown.

Timeline (scaled to any duration, numbers below are for 60 s):
  0-12 s   hero orbit        slow orbit around the assembled product
  12-22 s  macro glide       shallow depth-of-field drift across the richest detail
  22-30 s  profile           low side orbit (crown, buttons, ports, edges)
  30-48 s  teardown          detachables slide out, layers lift/drop one by one
  48-60 s  reassembly        layers return in reverse, camera lands on the hero pose
"""
import bpy, math, os, time, json
from mathutils import Vector, Matrix, Euler
from . import geo, materials

D2R = math.radians
REF_R = 24.0


def ease(t):
    t = max(0.0, min(1.0, t)); return t * t * t * (t * (t * 6 - 15) + 10)


def sm(t):
    t = max(0.0, min(1.0, t)); return t * t * (3 - 2 * t)


def lerp(a, b, t):
    return a + (b - a) * t


def q(e):
    return Euler(tuple(D2R(x) for x in e)).to_quaternion()


def sph(d, el, az):
    el, az = D2R(el), D2R(az)
    return Vector((d * math.cos(el) * math.sin(az), -d * math.cos(el) * math.cos(az), d * math.sin(el)))


def orbit(v, ang):
    return Matrix.Rotation(D2R(ang), 3, 'Z') @ Vector(v)


DEFAULT_POSES = dict(hero=(-8, 14, -6), macro=(-18, 10, 0), side=(0, 22, -18), explode=(34, -58, 0))


class Film:
    def __init__(self, product, seconds=60.0, fps=60):
        self.p = product
        self.seconds = float(seconds)
        self.fps = int(fps)
        self.k = self.seconds / 60.0
        self.nframes = int(round(self.seconds * self.fps))
        R = product.radius
        self.s = R / REF_R
        poses = dict(DEFAULT_POSES); poses.update(product.poses or {})
        self.Q = {k_: q(v) for k_, v in poses.items()}
        self._schedule()
        self._prepare_motion()
        self._center()
        self._camera()

    # ------------------------------------------------------------ schedule
    def T(self, sec60):
        return sec60 * self.k

    def _schedule(self):
        up = [L for L in self.p.layers if L.offset > 0]
        down = [L for L in self.p.layers if L.offset < 0]
        st, dur = self.T(0.5), self.T(2.667)
        base, rbase = self.T(31.667), self.T(48.333)
        self.sched = []
        for i, L in enumerate(up):
            self.sched.append(dict(layer=L, out=base + i * st, back=rbase + (len(up) - 1 - i) * st, dur=dur))
        for i, L in enumerate(down):
            self.sched.append(dict(layer=L, out=base + st + i * 2 * st, back=rbase + 3 * st + (len(down) - 1 - i) * 2 * st, dur=dur))
        self.det_out, self.det_out_dur = self.T(30.083), self.T(1.5)
        self.det_back, self.det_back_dur = self.T(53.833), self.T(1.667)
        self.shots = [dict(name='hero', start=0.0, end=self.T(12)), dict(name='macro', start=self.T(12), end=self.T(22)),
                      dict(name='profile', start=self.T(22), end=self.T(30)), dict(name='teardown', start=self.T(30), end=self.T(48)),
                      dict(name='reassembly', start=self.T(48), end=self.seconds)]
        offs = [L.offset for L in self.p.layers] or [0.0]
        self.spread = max(offs + [0]) - min(offs + [0])
        self.mid = (max(offs + [0]) + min(offs + [0])) / 2

    def _prepare_motion(self):
        root = self.p.root
        root.rotation_mode = 'QUATERNION'; root.rotation_quaternion = (1, 0, 0, 0)
        bpy.context.view_layer.update()
        rz = root.matrix_world.to_3x3()

        def dir_in_parent(o, v):
            par = o.parent.matrix_world.to_3x3() if o.parent else Matrix.Identity(3)
            return par.inverted() @ (rz @ Vector(v))
        self.moves = []
        for sc in self.sched:
            for o, d in sc['layer'].items:
                self.moves.append((o, o.location.copy(), dir_in_parent(o, (0, 0, 1)) * d, sc))
        self.dets = []
        for dt in self.p.detach:
            for o in dt.objects:
                self.dets.append((o, o.location.copy(), dir_in_parent(o, dt.move)))

    def _center(self):
        det = {o for d in self.p.detach for o in d.objects}
        objs = [o for o in self.p.root.children if o not in det]
        bb = geo.local_bbox(objs, self.p.root)
        self.c = (bb[0] + bb[1]) / 2 if bb else Vector((0, 0, 0))
        half_z = (bb[1].z - bb[0].z) / 2 if bb else self.p.radius
        # tall products (rings, bottles) need the profile camera further back
        self.s_side = max(self.p.radius, 1.45 * half_z) / REF_R
        if self.p.center is not None:
            self.c = Vector(self.p.center)

    def C(self, quat):
        return quat.to_matrix() @ self.c

    def _camera(self):
        scn = bpy.context.scene
        cd = bpy.data.cameras.new('facet_cam'); cam = bpy.data.objects.new('facet_cam', cd)
        scn.collection.objects.link(cam); scn.camera = cam
        cd.sensor_width = 36; cd.clip_start = 0.5 * self.s; cd.clip_end = 6000 * self.s; cd.dof.use_dof = True
        tgt = bpy.data.objects.new('facet_target', None); scn.collection.objects.link(tgt)
        tr = cam.constraints.new('TRACK_TO'); tr.target = tgt; tr.track_axis = 'TRACK_NEGATIVE_Z'; tr.up_axis = 'UP_Y'
        cd.dof.focus_object = tgt
        self.cam, self.cd, self.tgt = cam, cd, tgt
        s = self.s
        m = self.p.macro or dict(cam0=(30, -37, 34), tgt0=(15, 5, 2), cam1=(0, -44, 33), tgt1=(-8, 8, 2))
        sc = 1.0 if self.p.macro else s
        self.macro = {k_: Vector(v) * sc for k_, v in m.items()}
        self.tgE = self.Q['explode'].to_matrix() @ (self.c + Vector((0, 0, self.mid)))
        ke = (self.spread + 2.6 * self.p.radius) / 176.4
        self.EX0 = self.tgE + Vector((6, -150, 24)) * max(ke, self.p.radius / REF_R)
        self.EX1 = self.tgE + Vector((10, -320, 50)) * ke
        self.HERO_CAM = sph(225 * s, 59, 4)

    # ------------------------------------------------------------ state at time t
    def apply(self, t):
        T, s = self.T, self.s
        reasm = t >= T(48)
        for o, base, dv, sc in self.moves:
            k = (1 - ease((t - sc['back']) / sc['dur'])) if reasm else ease((t - sc['out']) / sc['dur'])
            o.location = base + dv * k
        kd = (1 - ease((t - self.det_back) / self.det_back_dur)) if reasm else ease((t - self.det_out) / self.det_out_dur)
        for o, base, dv in self.dets:
            o.location = base + dv * kd
            o.hide_render = kd > 0.999
            for ch in o.children_recursive:
                ch.hide_render = kd > 0.999
        root, cam, cd, tgt, Q = self.p.root, self.cam, self.cd, self.tgt, self.Q
        if t < T(12):
            u = sm(t / T(12))
            root.rotation_quaternion = Q['hero']
            c = self.C(Q['hero'])
            cam.location = c + sph(lerp(240, 222, u) * s, lerp(50, 58, u), lerp(-28, 10, u))
            tgt.location = c; cd.lens = 100; cd.dof.aperture_fstop = 6.3
        elif t < T(22):
            u = sm((t - T(12)) / T(10))
            root.rotation_quaternion = Q['macro']
            cam.location = self.macro['cam0'].lerp(self.macro['cam1'], u)
            tgt.location = self.macro['tgt0'].lerp(self.macro['tgt1'], u)
            cd.lens = 100; cd.dof.aperture_fstop = 2.8
        elif t < T(30):
            u = sm((t - T(22)) / T(8))
            root.rotation_quaternion = Q['side']
            c = self.C(Q['side'])
            cam.location = c + orbit(Vector((175, -85, 26)) * self.s_side, lerp(0, 38, u)); tgt.location = c + Vector((0, 0, -2.5 * s))
            cd.lens = 92; cd.dof.aperture_fstop = 8
        elif t < T(48):
            root.rotation_quaternion = Q['explode']
            u = sm((t - T(30)) / T(10.333)); w = sm((t - T(40.333)) / T(7.667))
            p = self.EX0.lerp(self.EX1, u) - self.tgE
            cam.location = self.tgE + orbit(p, -10 * w); tgt.location = self.tgE
            cd.lens = 64; cd.dof.aperture_fstop = lerp(8, 11, u)
        else:
            a = sm((t - T(53.333)) / T(4.667)); b = sm((t - T(58)) / T(1.983))
            root.rotation_quaternion = Q['explode'].slerp(Q['hero'], a)
            p_ex = self.tgE + orbit(self.EX1 - self.tgE, -10)
            c = self.C(Q['explode'].slerp(Q['hero'], a))
            cam.location = p_ex.lerp(c + self.HERO_CAM * lerp(1.0, 0.93, b), a)
            tgt.location = self.tgE.lerp(c, a)
            cd.lens = lerp(64, 100, a); cd.dof.aperture_fstop = lerp(11, 6.3, a)
        bpy.context.view_layer.update()

    def time_of(self, what):
        """Named moments for stills."""
        names = dict(hero=self.T(6), macro=self.T(17), profile=self.T(26), side=self.T(26),
                     explode=self.T(44), teardown=self.T(44), end=self.seconds - 1.0 / self.fps)
        return names[what] if what in names else float(what)

    # ------------------------------------------------------------ validation
    def check(self):
        """Proves the teardown is clean: layer order is consistent and, fully exploded,
        neighbouring layers are separated by at least min_gap along Z."""
        errors, warnings = [], []
        up = [L for L in self.p.layers if L.offset > 0]
        down = [L for L in self.p.layers if L.offset < 0]
        for a, b in zip(up, up[1:]):
            if not a.offset > b.offset:
                errors.append(f"up-layers must be listed with decreasing offset: '{a.name}' {a.offset} then '{b.name}' {b.offset}")
        for a, b in zip(down, down[1:]):
            if not a.offset < b.offset:
                errors.append(f"down-layers must be listed outside-in (most negative first): '{a.name}' {a.offset} then '{b.name}' {b.offset}")
        if len(self.p.layers) > 14:
            errors.append('more than 14 layers do not fit the teardown window; merge some')
        root = self.p.root
        in_layer = {o for L in self.p.layers for o in L.objects}
        detached = {o for d in self.p.detach for o in d.objects}
        for o in list(in_layer):
            for ch in o.children_recursive:
                in_layer.add(ch)
        body = [o for o in root.children_recursive if o not in in_layer and o not in detached
                and not any(a in in_layer or a in detached for a in _ancestors(o))]
        self.apply(self.T(44))
        root.rotation_quaternion = (1, 0, 0, 0); bpy.context.view_layer.update()
        boxes = []
        for L in self.p.layers:
            bb = geo.local_bbox(L.objects, root)
            if bb:
                boxes.append((L.name, bb[0].z, bb[1].z))
        bb = geo.local_bbox(body, root)
        if bb:
            boxes.append(('body', bb[0].z, bb[1].z))
        boxes.sort(key=lambda x: x[1])
        gaps = []
        for (n1, lo1, hi1), (n2, lo2, hi2) in zip(boxes, boxes[1:]):
            g = lo2 - hi1
            gaps.append(dict(between=[n1, n2], gap=round(g, 3)))
            if g < self.p.min_gap:
                errors.append(f"exploded '{n1}' and '{n2}' overlap or touch along Z (gap {g:.2f} mm < {self.p.min_gap} mm): increase the offset difference")
        self.apply(0.0)
        min_gap = min([g['gap'] for g in gaps], default=None)
        return dict(ok=not errors, errors=errors, warnings=warnings, gaps=gaps, min_gap=min_gap,
                    layers=len(self.p.layers), intersections=len([g for g in gaps if g['gap'] < self.p.min_gap]))

    # ------------------------------------------------------------ rendering
    def configure(self, samples=128, res=100, device='auto', width=1920, height=1080):
        scn = bpy.context.scene
        r = scn.render; r.engine = 'CYCLES'; r.resolution_x = width; r.resolution_y = height; r.resolution_percentage = res
        r.use_persistent_data = True; r.film_transparent = False
        r.image_settings.file_format = 'PNG'
        c = scn.cycles; c.samples = samples; c.use_denoising = True
        try:
            c.denoiser = 'OPENIMAGEDENOISE'
        except Exception:
            pass
        c.max_bounces = 24; c.transmission_bounces = 24; c.glossy_bounces = 8; c.diffuse_bounces = 2; c.transparent_max_bounces = 8
        c.caustics_reflective = True; c.caustics_refractive = True; c.blur_glossy = 0.6
        c.use_adaptive_sampling = True; c.adaptive_threshold = 0.02
        vs = scn.view_settings
        try:
            vs.view_transform = 'AgX'; vs.look = 'AgX - Medium High Contrast'
        except Exception:
            try:
                vs.view_transform = 'Filmic'; vs.look = 'Medium High Contrast'
            except Exception:
                pass
        self.device = 'CPU'
        self.device_names = []
        if device.upper() != 'CPU':
            pr = bpy.context.preferences.addons['cycles'].preferences
            for kind in ('OPTIX', 'CUDA', 'HIP', 'METAL', 'ONEAPI'):
                try:
                    pr.compute_device_type = kind
                    pr.get_devices()
                    devs = [d for d in pr.devices if d.type == kind]
                except Exception:
                    devs = []
                if devs:
                    for d in pr.devices:
                        d.use = (d.type == kind)
                    self.device = kind; self.device_names = [d.name for d in devs]
                    break
            c.device = 'GPU' if self.device != 'CPU' else 'CPU'
            try:
                c.denoising_use_gpu = self.device != 'CPU'
            except Exception:
                pass
            if self.device == 'CPU' and device.upper() == 'GPU':
                print('FACET WARNING: no GPU backend found, rendering on CPU', flush=True)
        else:
            c.device = 'CPU'
        print(f'FACET DEVICE {self.device} {self.device_names}', flush=True)
        return self.device

    def render_still(self, t, path):
        self.apply(t)
        bpy.context.scene.render.filepath = path
        t0 = time.time(); bpy.ops.render.render(write_still=True)
        print(f'FACET STILL {path} {time.time() - t0:.1f}s', flush=True)

    def render_frames(self, outdir, start=0, end=None, step=1, worker='0'):
        os.makedirs(outdir, exist_ok=True)
        end = self.nframes - 1 if end is None else min(end, self.nframes - 1)
        log = open(os.path.join(outdir, f'_times.{worker}.txt'), 'a')
        scn = bpy.context.scene
        for f in range(start, end + 1, step):
            out = os.path.join(outdir, f'{f:05d}.png')
            if os.path.exists(out) and os.path.getsize(out) > 1000:
                continue
            self.apply(f / self.fps)
            scn.render.filepath = out + '.tmp.png'
            t0 = time.time(); bpy.ops.render.render(write_still=True); dt = time.time() - t0
            os.replace(out + '.tmp.png', out)
            log.write(f'{f} {dt:.3f}\n'); log.flush()
            print(f'FACET FRAME {f} {dt:.2f}s', flush=True)
        log.close()

    # ------------------------------------------------------------ metadata for the cut
    def meta(self, title='', prompt='', check=None):
        root = self.p.root
        objs = list(root.children_recursive)
        dia = materials.diamond()
        n_dia = sum(1 for o in objs if o.type == 'MESH' and any(sl.material == dia for sl in o.material_slots))
        mats = []
        seen = set()
        for o in objs:
            for sl in getattr(o, 'material_slots', []):
                m = sl.material
                if m and m.name not in seen:
                    seen.add(m.name)
                    dsc = materials.describe(m)
                    if dsc:
                        mats.append(dict(name=m.name.split('.')[0], desc=dsc))
        stats = dict(self.p.stats)
        stats.setdefault('diamonds', n_dia)
        return dict(
            title=title, prompt=prompt, seconds=self.seconds, fps=self.fps, frames=self.nframes,
            radius_mm=self.p.radius, objects=len(objs), materials=mats, stats=stats,
            shots=self.shots,
            layers=[dict(name=sc['layer'].name, offset=sc['layer'].offset, out=round(sc['out'], 3),
                         back=round(sc['back'], 3), dur=round(sc['dur'], 3)) for sc in self.sched],
            detach=[dict(name=d.name, out=round(self.det_out, 3), back=round(self.det_back, 3)) for d in self.p.detach],
            check=check, device=getattr(self, 'device', None), device_names=getattr(self, 'device_names', []))


def _ancestors(o):
    p = o.parent
    while p is not None:
        yield p
        p = p.parent
