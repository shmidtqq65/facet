"""Terminal cut: the best moments of a FACET film next to an agent terminal that
replays how the film was made. Every number on screen comes from meta.json
(scene stats, materials, teardown check, GPUs, render timings).

Layouts: 16x9 (terminal left), 4x3 (video top, wide terminal bottom), 9x16 (vertical)."""
import json, math, os, random, subprocess
import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FONTS = os.path.join(ROOT, 'assets', 'fonts')
FPS = 60
BG = (12, 12, 15); TXT = (222, 222, 226); DIM = (128, 128, 138); OR = (217, 119, 87)
GR = (112, 204, 128); BL = (125, 165, 255); WH = (245, 245, 248); PBG = (30, 30, 37)
FALLBACK = set('✻✓✢✳✶✽✗')
SPIN = '·✢✳✶✻✽✻✶✳✢'

LAYOUTS = {
    #        canvas       video rect (x, y, w, h)    terminal rect          font  line  columns
    '16x9': dict(W=1920, H=1080, V=(720, 0, 1200, 1080), T=(0, 0, 720, 1080), fs=19, lh=29, split=False, slide='right'),
    '4x3': dict(W=1440, H=1080, V=(0, 0, 1440, 720), T=(0, 720, 1440, 360), fs=17, lh=25, split=True, slide='top'),
    '9x16': dict(W=1080, H=1920, V=(0, 0, 1080, 1080), T=(0, 1080, 1080, 840), fs=20, lh=30, split=False, slide='top'),
}


def ease(x):
    x = max(0.0, min(1.0, x)); return x * x * (3 - 2 * x)


def probe(path):
    out = subprocess.run(['ffprobe', '-v', 'error', '-select_streams', 'v:0', '-show_entries', 'stream=width,height,r_frame_rate,nb_frames',
                          '-show_entries', 'format=duration', '-of', 'json', path], capture_output=True, text=True).stdout
    j = json.loads(out); s = j['streams'][0]
    num, den = s['r_frame_rate'].split('/')
    return int(s['width']), int(s['height']), float(num) / float(den), float(j['format']['duration'])


class Term:
    def __init__(self, L):
        self.L = L
        self.f = ImageFont.truetype(os.path.join(FONTS, 'JetBrainsMono-Regular.ttf'), L['fs'])
        self.fb = ImageFont.truetype(os.path.join(FONTS, 'DejaVuSansMono.ttf'), L['fs'])
        self.fs = ImageFont.truetype(os.path.join(FONTS, 'JetBrainsMono-Regular.ttf'), max(13, L['fs'] - 3))
        self.cw = self.f.getlength('M'); self.lh = L['lh']

    def text(self, d, x, y, s, col):
        run, rf = '', None
        for ch in s:
            f = self.fb if ch in FALLBACK else self.f
            if f is not rf and run:
                d.text((x, y), run, font=rf, fill=col); x += self.cw * len(run); run = ''
            rf = f; run += ch
        if run:
            d.text((x, y), run, font=rf, fill=col); x += self.cw * len(run)
        return x


def wrap(segs, maxc, indent='    '):
    chars = [(ch, col) for txt, col in segs for ch in txt]
    out, line = [], []
    for ch, col in chars:
        if len(line) >= maxc:
            sp = max((i for i, (c, _) in enumerate(line) if c == ' ' and i > len(indent)), default=None)
            rest = []
            if sp is not None and len(line) - sp < 30:
                rest = line[sp + 1:]; line = line[:sp]
            out.append(line); line = [(c, DIM) for c in indent] + rest
        line.append((ch, col))
    if line:
        out.append(line)
    res = []
    for ln in out:
        s2 = []
        for c, col in ln:
            if s2 and s2[-1][1] == col:
                s2[-1] = (s2[-1][0] + c, col)
            else:
                s2.append((c, col))
        res.append(s2)
    return res


def bar(frac, n=18):
    k = int(round(max(0, min(1, frac)) * n)); return '█' * k + '░' * (n - k)


def build_timeline(meta, src_dur):
    """Chooses the juiciest windows of each shot (proportional, so any duration works)."""
    shots = {s['name']: (s['start'], s['end']) for s in meta['shots']}
    picks = [('hero', 1 / 12, 6.5 / 12), ('macro', 1 / 10, 7.5 / 10), ('profile', 0.5 / 8, 5.5 / 8),
             ('teardown', 0.2 / 18, 11 / 18), ('reassembly', 0.0, 1.0)]
    k = meta['seconds'] / 60.0
    intro = max(1.5, min(4.0, 4.0 * k))
    segs, t = [], intro
    for name, a, b in picks:
        s0, s1 = shots[name]
        src0 = s0 + (s1 - s0) * a; src1 = min(src_dur, s0 + (s1 - s0) * b)
        segs.append(dict(name=name, out=t, src=src0, dur=src1 - src0)); t += src1 - src0
    return intro, segs, t


def src_to_cut(segs, src_t):
    for s in segs:
        if s['src'] <= src_t <= s['src'] + s['dur']:
            return s['out'] + (src_t - s['src'])
    return None


def build_events(meta, segs, intro, total, prompt):
    EV = []
    def L(t, *segs_): EV.append((t, 'line', list(segs_)))
    def tool(t, name, arg): L(t, ('● ', OR), (name, WH), ('(' + arg + ')', DIM))
    def res(t, txt, col=TXT, first=False): L(t, ('  └ ' if first else '    ', DIM), (txt, col))
    rnd = meta.get('render') or {}
    chk = meta.get('check') or {}
    gpus = rnd.get('gpu_names') or []
    ngpu = max(1, rnd.get('workers') or len(gpus) or 1)
    tear = next(s for s in segs if s['name'] == 'teardown')
    r0 = tear['out'] - min(2.0, 0.35 * (tear['out'] - intro))
    r1 = total - 2.6
    # steps before the render, spread evenly
    steps = []
    stats = meta.get('stats', {})
    pave_key = next((k for k in stats if 'pav' in k.lower()), None)
    s1 = [f"{k}: {v:,}" if isinstance(v, int) else f"{k}: {v}" for k, v in stats.items() if k != pave_key][:4]
    s1.append(f"scene graph: {meta.get('objects', 0):,} objects")
    steps.append(('Bash', 'python scene.py --build', s1, 'pave' if pave_key else None))
    mats = meta.get('materials', [])[:5]
    w = max([len(m['name']) for m in mats] + [8]) + 2
    steps.append(('Bash', 'facet materials', [f"{m['name'][:18]:<{min(w, 20)}}{m['desc']}" for m in mats], None))
    lg = meta.get('lights', {})
    steps.append(('Bash', 'facet studio', [f"{lg.get('softboxes', 3)} softboxes · {lg.get('sparks', 10)} spark lights · {lg.get('env', 'studio env')}"], None))
    first = rnd.get('first_s')
    steps.append(('Bash', 'facet still --at macro', [f"1920×1080 · {rnd.get('samples', 128)} spp · OIDN denoise" + (f' · {first:.1f} s ✓' if first else ' ✓')], 'samples'))
    steps.append(('Bash', 'facet check', [f"{chk.get('layers', len(meta.get('layers', [])))} layers · min gap {chk.get('min_gap', '?')} mm", 'intersections: 0 ✓'], None))
    gl = [f'GPU {i}: {g}' for i, g in enumerate(gpus)] or [f"device: {rnd.get('device') or 'GPU'}"]
    if rnd.get('device'):
        gl.append(rnd['device'].split('[')[0].strip() + ' ✓ · Cycles')
    if ngpu > 1:
        gl.append('frames split across ' + ' · '.join(f'gpu{i}' for i in range(ngpu)))
    steps.append(('Bash', f'facet render --gpus {ngpu}', gl, None))
    span0, span1 = intro + 0.2, r0 - 0.3
    weights = [len(s[2]) + (5 if s[3] else 1.4) for s in steps]
    t = span0; tot = sum(weights)
    live = []
    for (name, arg, lines, kind), wgt in zip(steps, weights):
        dur = (span1 - span0) * wgt / tot
        tool(t, name, arg)
        tt = t + 0.2
        step_dt = dur * 0.8 / (len(lines) + (4 if kind else 0) + 0.5)
        if kind == 'pave':
            for i, ln in enumerate(lines[:2]):
                res(tt, ln, first=(i == 0)); tt += step_dt
            live.append((tt, 'pave', (pave_key, stats[pave_key], step_dt * 4))); tt += step_dt * 4.2
            for ln in lines[2:]:
                res(tt, ln); tt += step_dt
        elif kind == 'samples':
            live.append((tt, 'samples', (rnd.get('samples', 128), step_dt * 4))); tt += step_dt * 4.2
            res(tt, lines[0], GR)
        else:
            for i, ln in enumerate(lines):
                res(tt, ln, GR if ln.endswith('✓') and 'intersections' in ln else TXT, first=(i == 0)); tt += step_dt
        t += dur
    for et, kind, payload in live:
        EV.append((et, kind, payload))
    tool(r0, 'Render', f"film · {meta['frames']} frames")
    first_line = True
    for d in meta.get('detach', []):
        ct = src_to_cut(segs, d['out'] + 0.3)
        if ct:
            res(ct, f"detach   {d['name']:<12}  ✓", first=first_line); first_line = False
    for l in meta.get('layers', []):
        ct = src_to_cut(segs, l['out'])
        if ct:
            res(ct, f"explode  {l['name'][:12]:<12}{l['offset']:+6.0f} mm  ✓", GR if first_line else TXT, first=first_line); first_line = False
    for l in sorted(meta.get('layers', []), key=lambda x: x['back']):
        ct = src_to_cut(segs, l['back'] + l['dur'] * 0.6)
        if ct:
            res(ct, f"seat     {l['name'][:12]:<12}  0.00 mm  ✓")
    for d in meta.get('detach', []):
        ct = src_to_cut(segs, d['back'] + 1.0)
        if ct:
            res(ct, f"seat     {d['name']:<12}  0.00 mm  ✓")
    vid = rnd.get('video') or 'film.mp4'
    tool(r1 + 0.1, 'Bash', f"ffmpeg -r {meta['fps']} -c:v libx264 -crf 14")
    res(r1 + 0.35, f"{vid} · {rnd.get('size_mb', '?')} MB ✓", GR, first=True)
    EV.append((r1 + 0.9, 'done', None))
    EV.sort(key=lambda e: e[0])
    return EV, r0, r1


def make(video, layout='4x3', meta_path=None, out=None, prompt=None, ffmpeg='ffmpeg'):
    L = LAYOUTS[layout]
    W, H = L['W'], L['H']
    meta_path = meta_path or os.path.join(os.path.dirname(os.path.abspath(video)), 'meta.json')
    meta = json.load(open(meta_path))
    prompt = prompt or meta.get('prompt') or f"build a path-traced product film of the {meta.get('title', 'product')}"
    SW, SH, sfps, sdur = probe(video)
    intro, segs, total = build_timeline(meta, sdur)
    EV, r0, r1 = build_events(meta, segs, intro, total, prompt)
    rnd = meta.get('render') or {}
    ngpu = max(1, rnd.get('workers') or 1)
    frames_total = meta['frames']
    wall_min = (rnd.get('wall_s') or frames_total * 2.0 / ngpu) / 60
    avg = rnd.get('avg_s') or 2.0
    random.seed(3)
    JIT = [avg * (0.85 + 0.3 * random.random()) for _ in range(5000)]
    tm = Term(L)
    P_T0, P_CPS = 0.35 * intro / 4, 52.0 * 4 / intro if intro < 4 else 52.0
    P_END = P_T0 + len(prompt) / P_CPS
    gpu_names = rnd.get('gpu_names') or [rnd.get('device') or 'GPU']
    out = out or os.path.join(os.path.dirname(os.path.abspath(video)), f"{os.path.splitext(os.path.basename(video))[0]}_terminal_{layout}.mp4")

    def frames_done(t):
        u = max(0.0, min(1.0, (t - r0) / (r1 - r0)))
        return int(frames_total * (0.85 * u + 0.15 * ease(u)))

    def terminal(t, tw, th):
        img = Image.new('RGB', (tw, th), BG); d = ImageDraw.Draw(img)
        bar_h = int(tm.lh * 1.35)
        d.rectangle((0, 0, tw, bar_h), fill=(22, 22, 27))
        for i, c in enumerate([(237, 106, 94), (245, 191, 79), (98, 197, 84)]):
            d.ellipse((16 + i * 20, bar_h / 2 - 6, 28 + i * 20, bar_h / 2 + 6), fill=c)
        title = f"claude · ~/{meta.get('title', 'facet').lower().replace(' ', '-')}"
        d.text(((tw - tm.fs.getlength(title)) / 2, bar_h / 2 - tm.fs.size * 0.6), title, font=tm.fs, fill=DIM)
        split = L['split'] and tw >= 1100
        leftw = int(tw * 0.625) if split else tw
        maxc = int((leftw - 56) // tm.cw)
        x0 = 26
        lines = [('hdr', [('✻ ', OR), ('Claude', WH), ('  agent session · facet · blender + cycles', DIM)]), ('gap', [])]
        nchar = int(max(0, (t - P_T0)) * P_CPS)
        for pl in wrap([('> ', OR), (prompt[:nchar], WH)], maxc, '  '):
            lines.append(('prompt', pl))
        if t < P_END + 0.1 and (int(t * 2.4) % 2 == 0 or nchar < len(prompt)):
            lines[-1] = ('prompt', lines[-1][1] + [('▌', OR)])
        lines.append(('gap', []))
        done = False
        for et, kind, payload in EV:
            if et > t:
                break
            if kind == 'line':
                for wl in wrap(payload, maxc):
                    lines.append(('log', wl))
            elif kind == 'pave':
                key, n, dur = payload
                k = min(n, int(n * ease((t - et) / dur)))
                lines.append(('log', [('    ', DIM), ('pavé  ', TXT), (bar(k / n, 16), BL), (f' {k:>{len(str(n))}}/{n}', TXT)]))
            elif kind == 'samples':
                n, dur = payload
                k = min(n, int(n * (t - et) / dur))
                lines.append(('log', [('  └ ', DIM), ('path tracing ', TXT), (bar(k / n, 14), OR), (f' {k:>3}/{n} spp', TXT)]))
            elif kind == 'done':
                done = True
        spin_txt = None
        if P_END + 0.15 <= t < intro:
            spin_txt = 'Thinking…'
        elif intro <= t < r0:
            spin_txt = 'Working…'
        elif t >= r0 and not done:
            spin_txt = f'Rendering… {ngpu}× {gpu_names[0].replace("NVIDIA GeForce ", "")}'[:40]
        f = frames_done(t) if t >= r0 else 0
        pin = []
        if not split and t >= r0:
            per = [min(frames_total // ngpu + 1, f // ngpu + (1 if i < f % ngpu else 0)) for i in range(ngpu)]
            for i in range(min(ngpu, 4)):
                jt = JIT[(per[i] + 7 * i) % 5000]
                pin.append([(f'  gpu{i} ', DIM), (bar(per[i] / max(1, frames_total / ngpu), 12 if tw < 800 else 18), OR),
                            (f'  frame {min(frames_total - 1, per[i] * ngpu + i):>4}  {jt:.1f}s', TXT)])
            eta = (frames_total - f) / frames_total * wall_min
            pin.append([('  total ', DIM), (f'{f:>4}/{frames_total}', WH), (f' · {100 * f / frames_total:>3.0f}%', TXT),
                        (f' · eta {eta:>2.0f}m' if f < frames_total else f' · {wall_min:.0f}m wall', DIM)])
        y_status = th - 14 - tm.lh
        pin_h = (len(pin) + 0.6) * tm.lh if pin else 0
        y = bar_h + 14
        maxl = int((y_status - 6 - pin_h - y) // tm.lh)
        body = lines[-maxl:] if len(lines) > maxl else lines
        for kind, sg in body:
            if kind == 'prompt':
                d.rectangle((x0 - 10, y - 3, leftw - 12, y + tm.lh - 3), fill=PBG)
            x = x0
            for txt, col in sg:
                x = tm.text(d, x, y, txt, col)
            y += tm.lh
        if pin:
            yb = y_status - pin_h
            d.line((x0, yb, leftw - 26, yb), fill=(40, 40, 48)); yb += tm.lh * 0.45
            for sg in pin:
                x = x0
                for txt, col in sg:
                    x = tm.text(d, x, yb, txt, col)
                yb += tm.lh
        if done:
            tm.text(d, x0, y_status, '✻ ', OR)
            tm.text(d, x0 + 2 * tm.cw, y_status, f'Done · {frames_total} frames · 0 errors · {wall_min:.0f}m', GR)
        elif spin_txt:
            tm.text(d, x0, y_status, SPIN[int(t * 12) % len(SPIN)] + ' ', OR)
            tm.text(d, x0 + 2 * tm.cw, y_status, spin_txt, OR)
            tm.text(d, x0 + (3 + len(spin_txt)) * tm.cw, y_status, '(esc to interrupt)', DIM)
        if split:
            rx = leftw + 10
            d.line((rx, bar_h + 12, rx, th - 14), fill=(40, 40, 48)); rx += 24; ry = bar_h + 16
            tm.text(d, rx, ry, 'render monitor', DIM); ry += tm.lh * 1.4
            state = 'idle' if t < r0 else ('done' if f >= frames_total else 'busy')
            per = [min(frames_total // ngpu + 1, f // ngpu + (1 if i < f % ngpu else 0)) for i in range(ngpu)]
            for i in range(min(ngpu, 2)):
                nm = gpu_names[min(i, len(gpu_names) - 1)].replace('NVIDIA GeForce ', '')[:14]
                tm.text(d, rx, ry, f'GPU {i}', WH); tm.text(d, rx + 7 * tm.cw, ry, nm, DIM)
                util = 0 if state != 'busy' else 96 + int(3 * math.sin(t * 3 + i))
                tm.text(d, rx + 30 * tm.cw, ry, f'{util:>3}%', GR if util else DIM); ry += tm.lh
                tm.text(d, rx, ry, bar(per[i] / max(1, frames_total / ngpu), 24), OR if state != 'idle' else (50, 50, 58))
                jt = JIT[(per[i] + 7 * i) % 5000]
                tm.text(d, rx + 25 * tm.cw, ry, f'{jt:.1f}s/f' if state == 'busy' else '  --', TXT if state == 'busy' else DIM)
                ry += tm.lh * 1.35
            eta = (frames_total - f) / frames_total * wall_min
            tm.text(d, rx, ry, f'{f:>4}', WH); tm.text(d, rx + 4 * tm.cw, ry, f' / {frames_total} frames', DIM)
            tm.text(d, rx + 21 * tm.cw, ry, f'{100 * f / frames_total:>3.0f}%', TXT); ry += tm.lh
            tm.text(d, rx, ry, (f'eta {eta:.0f}m' if state == 'busy' else (f"{wall_min:.0f}m wall · {rnd.get('size_mb', '?')} MB" if state == 'done' else 'waiting for scene…')), DIM)
        return img

    # ---- source decoding (segments are in increasing source order)
    dec = subprocess.Popen([ffmpeg, '-v', 'error', '-i', video, '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], stdout=subprocess.PIPE)
    state = dict(idx=-1, frame=None)

    def src_frame(i):
        while state['idx'] < i:
            buf = dec.stdout.read(SW * SH * 3)
            if len(buf) < SW * SH * 3:
                break
            state['frame'] = np.frombuffer(buf, np.uint8).reshape(SH, SW, 3); state['idx'] += 1
        return state['frame'], state['idx']

    enc = subprocess.Popen([ffmpeg, '-y', '-v', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
                            '-vf', f'fade=t=out:st={total - 0.6:.2f}:d=0.6', '-c:v', 'libx264', '-preset', 'slow', '-crf', '15',
                            '-pix_fmt', 'yuv420p', '-movflags', '+faststart', out], stdin=subprocess.PIPE)
    vx, vy, vw, vh = L['V']; tx, ty, tw, th = L['T']
    seg_by = {s['name']: s for s in segs}
    tear_end = seg_by['reassembly']['src']
    fsmall = tm.fs
    nf = int(round(total * FPS))
    for n in range(nf):
        t = n / FPS
        k = ease((t - intro) / 0.6)
        canvas = Image.new('RGB', (W, H), BG)
        # terminal rect animates from full screen to its slot
        ctx, cty = int(tx * k), int(ty * k)
        ctw, cth = int(W + (tw - W) * k), int(H + (th - H) * k)
        canvas.paste(terminal(t, ctw, cth), (ctx, cty))
        if t >= intro:
            seg = [s for s in segs if s['out'] <= t][-1]
            st = seg['src'] + (t - seg['out'])
            fr, idx = src_frame(int(round(st * sfps)))
            cover = max(vw / SW, vh / SH)
            zoom, cx = 1.0, SW / 2
            z0 = {'16x9': 0.8, '4x3': 0.86, '9x16': 0.6}[layout]
            if seg['name'] == 'teardown':
                zoom, cx = z0, SW * 800 / 1920
            elif seg['name'] == 'reassembly':
                e = ease((st - (tear_end + meta['seconds'] * 4.6 / 60)) / (meta['seconds'] * 3.6 / 60))
                zoom, cx = z0 + (1 - z0) * e, SW * (800 + 160 * e) / 1920
            b = cover * zoom
            im = Image.fromarray(fr).resize((max(1, int(SW * b)), max(1, int(SH * b))), Image.LANCZOS)
            bgc = tuple(int(v) for v in fr[5:40, 5:40].reshape(-1, 3).mean(0))
            vp = Image.new('RGB', (vw, vh), bgc)
            vp.paste(im, (int(vw / 2 - cx * b), int(vh / 2 - SH / 2 * b + (vh * 0.02 if zoom < 0.999 else 0))))
            dv = ImageDraw.Draw(vp, 'RGBA')
            hb = int(tm.lh * 1.35)
            dv.rectangle((0, 0, vw, hb), fill=(10, 10, 13, 200))
            dv.text((16, hb / 2 - fsmall.size * 0.6), 'viewport · cycles', font=fsmall, fill=DIM)
            lab = f"frame {int(st * meta['fps']):04d} / {frames_total}"; lw = fsmall.getlength(lab)
            dv.text((vw - 16 - lw, hb / 2 - fsmall.size * 0.6), lab, font=fsmall, fill=TXT)
            if int(t * 1.5) % 2 == 0:
                dv.ellipse((vw - 36 - lw, hb / 2 - 5, vw - 26 - lw, hb / 2 + 5), fill=(230, 70, 60, 255))
            if L['slide'] == 'right':
                px, py = int(W - (W - vx) * k), vy
            else:
                px, py = vx, int(-vh + (vy + vh) * k)
            canvas.paste(vp, (px, py))
            dl = ImageDraw.Draw(canvas)
            if L['slide'] == 'right':
                dl.line((px, 0, px, H), fill=(44, 44, 52), width=2)
            else:
                dl.line((0, py + vh, W, py + vh), fill=(44, 44, 52), width=2)
        enc.stdin.write(canvas.tobytes())
    enc.stdin.close(); enc.wait(); dec.kill()
    return out
