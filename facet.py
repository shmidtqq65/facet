#!/usr/bin/env python3
"""FACET command line. Runs with any Python 3.9+, finds Blender for you.

  python3 facet.py doctor                                   check this machine
  python3 facet.py check   examples/chronograph/scene.py    validate the teardown (no rendering)
  python3 facet.py still   examples/chronograph/scene.py --at hero
  python3 facet.py preview examples/chronograph/scene.py    fast low-res test film
  python3 facet.py estimate examples/chronograph/scene.py --price 83
  python3 facet.py render  examples/chronograph/scene.py    full 60 s / 60 fps film
  python3 facet.py status  out/chronograph
  python3 facet.py cut     out/chronograph/chronograph_60fps.mp4 --layout 4x3
"""
import argparse, glob, json, os, platform, shutil, subprocess, sys, time

ROOT = os.path.dirname(os.path.abspath(__file__))
RUNNER = os.path.join(ROOT, 'facetkit', 'runner.py')
C = dict(o='\033[38;5;209m', g='\033[38;5;114m', d='\033[2m', b='\033[1m', r='\033[38;5;203m', x='\033[0m')
if os.name == 'nt' and not os.environ.get('WT_SESSION'):
    C = {k: '' for k in C}


def say(msg, c='x'):
    print(f"{C[c]}{msg}{C['x']}", flush=True)


def banner():
    say('✻ FACET  ·  photo in, path-traced product film out', 'o')


# ------------------------------------------------------------------ discovery
def find_blender(explicit=None):
    """Returns the command prefix that executes runner.py with Blender's Python."""
    cands = [explicit, os.environ.get('FACET_BLENDER')]
    if explicit is None and os.environ.get('FACET_BLENDER') is None:
        try:
            import importlib.util
            if importlib.util.find_spec('bpy') is not None:
                return [sys.executable, RUNNER, '--'], f'bpy module ({sys.executable})'
        except Exception:
            pass
    cands += [shutil.which('blender')]
    sysname = platform.system()
    if sysname == 'Darwin':
        cands += ['/Applications/Blender.app/Contents/MacOS/Blender', os.path.expanduser('~/Applications/Blender.app/Contents/MacOS/Blender')]
    elif sysname == 'Windows':
        cands += sorted(glob.glob(r'C:\Program Files\Blender Foundation\Blender*\blender.exe'), reverse=True)
        cands += sorted(glob.glob(os.path.expanduser(r'~\AppData\Local\Programs\Blender Foundation\Blender*\blender.exe')), reverse=True)
    else:
        cands += sorted(glob.glob(os.path.expanduser('~/blender*/blender')), reverse=True) + ['/snap/bin/blender']
    for c in cands:
        if c and os.path.exists(c):
            if c.endswith(('python', 'python3', 'python.exe')):
                return [c, RUNNER, '--'], f'bpy module ({c})'
            return [c, '-b', '--factory-startup', '--python-exit-code', '1', '-P', RUNNER, '--'], c
    return None, None


def find_ffmpeg():
    f = shutil.which('ffmpeg')
    if f:
        return f
    try:
        import imageio_ffmpeg
        return imageio_ffmpeg.get_ffmpeg_exe()
    except Exception:
        return None


def nvidia_gpus():
    smi = shutil.which('nvidia-smi')
    if not smi:
        return []
    try:
        out = subprocess.run([smi, '-L'], capture_output=True, text=True, timeout=20).stdout
        return [l.strip() for l in out.splitlines() if l.startswith('GPU')]
    except Exception:
        return []


def blender_cmd(args):
    cmd, label = find_blender(args.blender)
    if not cmd:
        say('Blender not found. Install Blender 4.2+ from https://www.blender.org/download/ '
            'or set FACET_BLENDER=/path/to/blender (see docs/INSTALL.md).', 'r')
        sys.exit(2)
    return cmd


def run_blender(args, extra, log=None, env=None, quiet=True):
    cmd = blender_cmd(args) + extra
    if log:
        with open(log, 'w') as fh:
            p = subprocess.run(cmd, stdout=fh, stderr=subprocess.STDOUT, env=env)
        out = open(log).read()
    else:
        p = subprocess.run(cmd, capture_output=True, text=True, env=env)
        out = p.stdout + p.stderr
    if p.returncode not in (0, 3):
        tail = '\n'.join(out.strip().splitlines()[-25:])
        say(f'Blender failed (exit {p.returncode}). Last lines:\n{tail}', 'r')
        sys.exit(p.returncode or 1)
    return out


def parse_marker(out, key):
    for line in out.splitlines():
        if line.startswith('FACET ' + key + ' '):
            v = line[len('FACET ' + key + ' '):]
            if key == 'DEVICE':
                kind, _, names = v.partition(' [')
                names = names.rstrip(']').replace("'", '')
                return kind + (f' ({names})' if names else '')
            return v
    return None


def scene_name(scene):
    d = os.path.basename(os.path.dirname(os.path.abspath(scene)))
    b = os.path.splitext(os.path.basename(scene))[0]
    return d if b == 'scene' else b


# ------------------------------------------------------------------ commands
def cmd_doctor(a):
    banner()
    ok = True
    py = sys.version.split()[0]
    say(f'  python      {py}', 'g' if sys.version_info >= (3, 9) else 'r')
    cmd, label = find_blender(a.blender)
    if cmd:
        try:
            ver = subprocess.run(cmd[:1] + (['--version'] if 'bpy module' not in label else ['-c', 'import bpy;print("Blender", bpy.app.version_string)']),
                                 capture_output=True, text=True, timeout=120).stdout.strip().splitlines()[0]
        except Exception:
            ver = '?'
        say(f'  blender     {ver}  ({label})', 'g')
    else:
        ok = False
        say('  blender     NOT FOUND -> install Blender 4.2+ (docs/INSTALL.md)', 'r')
    ff = find_ffmpeg()
    say(f'  ffmpeg      {ff or "NOT FOUND -> needed to encode video (docs/INSTALL.md)"}', 'g' if ff else 'r')
    ok &= bool(ff)
    gpus = nvidia_gpus()
    if gpus:
        for g in gpus:
            say(f'  gpu         {g}', 'g')
    elif platform.system() == 'Darwin' and platform.machine() == 'arm64':
        say('  gpu         Apple Silicon (Metal)', 'g')
    else:
        say('  gpu         no NVIDIA GPU detected (AMD/Intel/CPU still work, slower)', 'd')
    for mod in ('PIL', 'numpy'):
        try:
            __import__(mod); say(f'  {mod:<11} ok (needed for `facet cut`)', 'g')
        except Exception:
            say(f'  {mod:<11} missing -> pip install pillow numpy (only for `facet cut`)', 'd')
    if cmd and a.deep:
        say('  test render ...', 'd')
        out = run_blender(a, ['--scene', os.path.join(ROOT, 'examples', 'ring', 'scene.py'), '--still', 'hero', '--res', '15',
                              '--samples', '8', '--out', os.path.join(ROOT, 'out', 'doctor.png')])
        say(f"  render      {parse_marker(out, 'DEVICE')} -> out/doctor.png", 'g')
    say('READY' if ok else 'FIX THE RED LINES ABOVE', 'g' if ok else 'r')


def cmd_check(a):
    banner()
    out = run_blender(a, ['--scene', a.scene, '--check'])
    rep = json.loads(parse_marker(out, 'CHECK'))
    for g in rep['gaps']:
        say(f"  {g['between'][0]:>12} ↔ {g['between'][1]:<12} gap {g['gap']:7.2f} mm", 'd')
    for e in rep['errors']:
        say('  ✗ ' + e, 'r')
    if rep['ok']:
        say(f"✓ teardown clean · {rep['layers']} layers · min gap {rep['min_gap']} mm · intersections 0", 'g')
    else:
        sys.exit(3)


def cmd_still(a):
    banner()
    out = a.out or os.path.join(ROOT, 'out', scene_name(a.scene), f'still_{a.at}.png')
    os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
    say(f'  rendering {a.at} · {a.samples} spp · {a.res}% ...', 'd')
    res = run_blender(a, ['--scene', a.scene, '--still', a.at, '--samples', str(a.samples), '--res', str(a.res),
                          '--device', a.device, '--out', os.path.abspath(out)])
    say(f"✓ {out}  ({parse_marker(res, 'STILL').split()[-1]} on {parse_marker(res, 'DEVICE')})", 'g')


def _workers(a):
    gpus = nvidia_gpus()
    if a.gpus == 'auto':
        n = max(1, len(gpus))
    else:
        n = max(1, int(a.gpus))
    if gpus:
        n = min(n, len(gpus))
    return n, gpus


def render_film(a, seconds, fps, samples, res, outdir, label):
    name = scene_name(a.scene)
    frames_dir = os.path.join(outdir, 'frames'); logs = os.path.join(outdir, 'logs')
    os.makedirs(frames_dir, exist_ok=True); os.makedirs(logs, exist_ok=True)
    meta_path = os.path.join(outdir, 'meta.json')
    say('  [1/4] building scene + validating teardown', 'd')
    out = run_blender(a, ['--scene', a.scene, '--meta', meta_path, '--seconds', str(seconds), '--fps', str(fps),
                          '--samples', str(samples), '--res', str(res), '--device', a.device], log=os.path.join(logs, 'meta.log'))
    rep = json.loads(parse_marker(out, 'CHECK'))
    if not rep['ok']:
        for e in rep['errors']:
            say('  ✗ ' + e, 'r')
        sys.exit(3)
    say(f"        ✓ {rep['layers']} layers · min gap {rep['min_gap']} mm · intersections 0", 'g')
    n, gpus = _workers(a)
    total = int(round(seconds * fps))
    say(f'  [2/4] rendering {total} frames · {samples} spp · {res}% · {n} worker(s)', 'd')
    procs = []
    t0 = time.time()
    for i in range(n):
        env = dict(os.environ)
        if gpus and n > 1:
            env['CUDA_VISIBLE_DEVICES'] = str(i)
        cmd = blender_cmd(a) + ['--scene', a.scene, '--seconds', str(seconds), '--fps', str(fps), '--samples', str(samples),
                                '--res', str(res), '--device', a.device, '--out', frames_dir, '--start', str(i), '--step', str(n),
                                '--end', str(total - 1), '--worker', str(i)]
        procs.append(subprocess.Popen(cmd, stdout=open(os.path.join(logs, f'worker{i}.log'), 'w'), stderr=subprocess.STDOUT, env=env))
    last = -1
    while any(p.poll() is None for p in procs):
        time.sleep(3)
        done = len(glob.glob(os.path.join(frames_dir, '[0-9]*.png')))
        if done != last:
            el = time.time() - t0
            eta = (total - done) * el / max(1, done) if done else 0
            bar = '█' * int(24 * done / total) + '░' * (24 - int(24 * done / total))
            print(f"\r        {bar} {done}/{total}  eta {eta / 60:5.1f} min ", end='', flush=True)
            last = done
    print()
    bad = [i for i, p in enumerate(procs) if p.returncode != 0]
    if bad:
        say(f'  worker(s) {bad} failed, see {logs}', 'r'); sys.exit(1)
    wall = time.time() - t0
    times = []
    for f in glob.glob(os.path.join(frames_dir, '_times.*.txt')):
        times += [float(l.split()[1]) for l in open(f) if l.strip()]
    dev = None
    for f in glob.glob(os.path.join(logs, 'worker*.log')):
        d = parse_marker(open(f, errors='ignore').read(), 'DEVICE')
        if d:
            dev = d.split(' (')[0]
    say('  [3/4] encoding', 'd')
    video = os.path.join(outdir, f'{name}_{fps}fps.mp4')
    encode(frames_dir, fps, seconds, video)
    meta = json.load(open(meta_path))
    meta['render'] = dict(wall_s=round(wall, 1), frames=total, workers=n, gpu_names=[g.split(':', 1)[1].split('(')[0].strip() for g in gpus[:n]] if gpus else [],
                          device=dev, avg_s=round(sum(times) / len(times), 3) if times else None,
                          first_s=round(times[0], 2) if times else None, samples=samples, res=res,
                          video=os.path.basename(video), size_mb=round(os.path.getsize(video) / 1e6, 1))
    json.dump(meta, open(meta_path, 'w'), indent=1, ensure_ascii=False)
    say(f'  [4/4] ✓ {video}  ·  {wall / 60:.1f} min wall  ·  {meta["render"]["size_mb"]} MB', 'g')
    open(os.path.join(outdir, 'READY'), 'w').write(video)
    return video


def encode(frames_dir, fps, seconds, video):
    ff = find_ffmpeg()
    if not ff:
        say('ffmpeg not found: frames are in ' + frames_dir + ' (install ffmpeg, then run facet.py encode)', 'r'); sys.exit(2)
    fi, fo = min(0.8, seconds * 0.05), min(1.0, seconds * 0.06)
    subprocess.run([ff, '-y', '-v', 'error', '-framerate', str(fps), '-i', os.path.join(frames_dir, '%05d.png'),
                    '-vf', f'fade=t=in:st=0:d={fi},fade=t=out:st={seconds - fo}:d={fo},format=yuv420p',
                    '-c:v', 'libx264', '-preset', 'slow', '-crf', '14', '-movflags', '+faststart', video], check=True)


def cmd_render(a):
    banner()
    outdir = a.out or os.path.join(ROOT, 'out', scene_name(a.scene))
    render_film(a, a.seconds, a.fps, a.samples, a.res, outdir, 'film')


def cmd_preview(a):
    banner()
    outdir = a.out or os.path.join(ROOT, 'out', scene_name(a.scene) + '_preview')
    render_film(a, a.seconds, a.fps, a.samples, a.res, outdir, 'preview')


def cmd_encode(a):
    meta = json.load(open(os.path.join(a.outdir, 'meta.json')))
    video = os.path.join(a.outdir, f"{os.path.basename(os.path.normpath(a.outdir))}_{meta['fps']}fps.mp4")
    encode(os.path.join(a.outdir, 'frames'), meta['fps'], meta['seconds'], video)
    say('✓ ' + video, 'g')


def cmd_estimate(a):
    banner()
    tmp = os.path.join(ROOT, 'out', '_estimate'); os.makedirs(tmp, exist_ok=True)
    times = []
    for at in ('macro', 'explode'):
        out = run_blender(a, ['--scene', a.scene, '--still', at, '--samples', str(a.samples), '--res', str(a.res),
                              '--device', a.device, '--out', os.path.join(tmp, f'{at}.png')])
        times.append(float(parse_marker(out, 'STILL').split()[-1].rstrip('s')))
        dev = parse_marker(out, 'DEVICE')
    # the first frame includes BVH build; animated frames reuse it (persistent data) -> ~0.35x
    per = sum(times) / len(times) * 0.35
    frames = int(a.seconds * a.fps)
    gpu_h = per * frames / 3600
    say(f'  device {dev} · test frames {", ".join(f"{t:.1f}s" for t in times)} · est. {per:.1f}s/frame in sequence', 'd')
    say(f'  {frames} frames ≈ {gpu_h:.1f} device-hours', 'b')
    for n in (1, 2, 4, 8):
        cost = f' · ≈ {gpu_h * a.price:,.0f} {a.currency}' if a.price else ''
        say(f'    {n} GPU: {gpu_h / n:5.1f} h wall{cost}')


def cmd_status(a):
    meta_p = os.path.join(a.outdir, 'meta.json')
    total = json.load(open(meta_p))['frames'] if os.path.exists(meta_p) else 0
    done = len(glob.glob(os.path.join(a.outdir, 'frames', '[0-9]*.png')))
    if os.path.exists(os.path.join(a.outdir, 'READY')):
        say('✓ VIDEO READY: ' + open(os.path.join(a.outdir, 'READY')).read().strip(), 'g'); return
    times = []
    for f in glob.glob(os.path.join(a.outdir, 'frames', '_times.*.txt')):
        times += [float(l.split()[1]) for l in open(f) if l.strip()]
    n = len(glob.glob(os.path.join(a.outdir, 'frames', '_times.*.txt'))) or 1
    say(f'  frames {done}/{total}')
    if times and total:
        avg = sum(times[-200:]) / len(times[-200:])
        say(f'  ≈ {(total - done) * avg / n / 60:.0f} min left ({avg:.1f}s/frame × {n} worker(s))')


def cmd_cut(a):
    sys.path.insert(0, os.path.join(ROOT, 'tools'))
    try:
        import cut
    except ImportError as e:
        say(f'{e}. Run: pip install pillow numpy', 'r'); sys.exit(2)
    out = cut.make(a.video, a.layout, meta_path=a.meta, out=a.out, prompt=a.prompt, ffmpeg=find_ffmpeg())
    say('✓ ' + out, 'g')


def main():
    ap = argparse.ArgumentParser(prog='facet', description='FACET: path-traced product films from code')
    ap.add_argument('--blender', default=None, help='path to Blender (or a python that has bpy)')
    sp = ap.add_subparsers(dest='cmd', required=True)
    d = sp.add_parser('doctor'); d.add_argument('--deep', action='store_true', help='also run a tiny test render'); d.set_defaults(f=cmd_doctor)
    c = sp.add_parser('check'); c.add_argument('scene'); c.set_defaults(f=cmd_check)
    s = sp.add_parser('still'); s.add_argument('scene'); s.add_argument('--at', default='hero', help='hero|macro|profile|explode|end|<seconds>')
    s.add_argument('--samples', type=int, default=128); s.add_argument('--res', type=int, default=100)
    s.add_argument('--device', default='auto'); s.add_argument('-o', '--out'); s.set_defaults(f=cmd_still)
    for name, fn, sec, fps, spp, res in (('render', cmd_render, 60, 60, 128, 100), ('preview', cmd_preview, 12, 24, 12, 30)):
        r = sp.add_parser(name); r.add_argument('scene')
        r.add_argument('--seconds', type=float, default=sec); r.add_argument('--fps', type=int, default=fps)
        r.add_argument('--samples', type=int, default=spp); r.add_argument('--res', type=int, default=res)
        r.add_argument('--gpus', default='auto'); r.add_argument('--device', default='auto'); r.add_argument('-o', '--out')
        r.set_defaults(f=fn)
    e = sp.add_parser('estimate'); e.add_argument('scene'); e.add_argument('--price', type=float, default=0, help='price per GPU-hour')
    e.add_argument('--currency', default='$'); e.add_argument('--seconds', type=float, default=60); e.add_argument('--fps', type=int, default=60)
    e.add_argument('--samples', type=int, default=128); e.add_argument('--res', type=int, default=100); e.add_argument('--device', default='auto')
    e.set_defaults(f=cmd_estimate)
    st = sp.add_parser('status'); st.add_argument('outdir'); st.set_defaults(f=cmd_status)
    en = sp.add_parser('encode'); en.add_argument('outdir'); en.set_defaults(f=cmd_encode)
    ct = sp.add_parser('cut'); ct.add_argument('video'); ct.add_argument('--layout', default='4x3', choices=['16x9', '4x3', '9x16'])
    ct.add_argument('--meta', default=None); ct.add_argument('--prompt', default=None); ct.add_argument('-o', '--out')
    ct.set_defaults(f=cmd_cut)
    a = ap.parse_args()
    a.f(a)


if __name__ == '__main__':
    main()
