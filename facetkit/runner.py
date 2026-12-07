"""Runs inside Blender (or a Python with the `bpy` module). Usually started by facet.py.

blender -b -P facetkit/runner.py -- --scene examples/chronograph/scene.py --still hero --out hero.png
"""
import sys, os, json, argparse, importlib.util, random

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))

import bpy  # noqa: E402
from facetkit import studio  # noqa: E402
from facetkit.film import Film  # noqa: E402


def main():
    argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]
    ap = argparse.ArgumentParser()
    ap.add_argument('--scene', required=True)
    ap.add_argument('--seconds', type=float, default=60)
    ap.add_argument('--fps', type=int, default=60)
    ap.add_argument('--samples', type=int, default=128)
    ap.add_argument('--res', type=int, default=100)
    ap.add_argument('--width', type=int, default=1920)
    ap.add_argument('--height', type=int, default=1080)
    ap.add_argument('--device', default='auto')
    ap.add_argument('--out', default='out/frames')
    ap.add_argument('--start', type=int, default=0)
    ap.add_argument('--end', type=int, default=None)
    ap.add_argument('--step', type=int, default=1)
    ap.add_argument('--worker', default='0')
    ap.add_argument('--still', default=None, help='hero|macro|profile|explode|end or seconds')
    ap.add_argument('--check', action='store_true')
    ap.add_argument('--meta', default=None, help='write film metadata json here')
    ap.add_argument('--save-blend', default=None)
    a = ap.parse_args(argv)

    random.seed(7)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    spec = importlib.util.spec_from_file_location('facet_scene', os.path.abspath(a.scene))
    mod = importlib.util.module_from_spec(spec)
    sys.modules['facet_scene'] = mod
    spec.loader.exec_module(mod)
    product = mod.build()
    info = getattr(mod, 'SCENE', {})
    light = studio.setup(product.radius, **info.get('studio', {}))
    film = Film(product, a.seconds, a.fps)

    if a.check or a.meta:
        rep = film.check()
        print('FACET CHECK ' + json.dumps(rep), flush=True)
        if a.meta:
            film.configure(a.samples, a.res, 'CPU' if a.check else a.device, a.width, a.height)
            m = film.meta(info.get('title', ''), info.get('prompt', ''), rep)
            m['lights'] = light
            os.makedirs(os.path.dirname(os.path.abspath(a.meta)), exist_ok=True)
            json.dump(m, open(a.meta, 'w'), indent=1, ensure_ascii=False)
            print('FACET META ' + a.meta, flush=True)
        if a.check and not rep['ok']:
            sys.exit(3)
        if not (a.still or a.end is not None or a.start):
            return
    film.configure(a.samples, a.res, a.device, a.width, a.height)
    if a.save_blend:
        bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(a.save_blend))
    if a.still:
        film.render_still(film.time_of(a.still), os.path.abspath(a.out))
    else:
        film.render_frames(os.path.abspath(a.out), a.start, a.end, a.step, a.worker)
    print('FACET DONE', flush=True)


main()
