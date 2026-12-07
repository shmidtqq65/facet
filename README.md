<p align="center">
  <img src="docs/media/hero.jpg" width="100%" alt="FACET: diamond chronograph rendered with path tracing">
</p>

<h1 align="center">✻ FACET</h1>
<p align="center"><b>Photo in. Path-traced product film out.</b><br>
An agent-native engine that turns a product into a 60-second, 60 fps cinematic film:<br>
hero orbit, macro glide, profile, a clean exploded teardown and reassembly. Rendered with real light.</p>

<p align="center">
  <a href="#60-second-start">Quick start</a> ·
  <a href="docs/INSTALL.md">Mac / Windows / Linux</a> ·
  <a href="docs/CLOUD.md">Cloud GPUs</a> ·
  <a href="skill/facet/SKILL.md">Claude Skill</a> ·
  <a href="AGENTS.md">Codex · Cursor · Gemini</a> ·
  <a href="README.ru.md">Русский</a>
</p>

---

## What it does

You describe a product, or show a photo of one, to Claude or any other coding agent. The agent writes one Python file that
**builds the product as real geometry**: every diamond cut facet by facet, every part a separate object. FACET takes it from there:

| | |
|---|---|
| **Physically based look** | Cycles path tracing, diamond IOR 2.417 with spectral dispersion (fire), anti-reflective sapphire, anisotropic brushed metals, leather with procedural croc scales |
| **A director built in** | Five shots, timed to the frame: orbit → macro glide with shallow focus → profile → teardown → reassembly |
| **Teardowns that never cheat** | Layers lift and drop one by one. `facet check` proves no part passes through another before you spend a cent on rendering |
| **Renders anywhere** | Apple Silicon (Metal), NVIDIA (OptiX/CUDA), AMD (HIP), Intel (oneAPI), CPU. Multi-GPU split, resume after interruption |
| **Cloud in one command** | Any Ubuntu GPU server: `bash cloud/setup.sh && bash cloud/film.sh scene.py`. Our 3,600-frame film took 56 min on 2× RTX 4090 |
| **The viral cut** | `facet cut` makes a split-screen edit, film plus an agent terminal replaying the build, in 16:9, 4:3 or 9:16. Every number on screen is real |

<p align="center">
  <img src="docs/media/macro.jpg" width="49%"> <img src="docs/media/explode.jpg" width="49%">
  <img src="docs/media/ring_hero.png" width="49%"> <img src="docs/media/ring_explode.png" width="49%">
</p>

<p align="center"><img src="docs/media/terminal_cut.gif" width="80%" alt="facet cut --layout 4x3"><br>
<sub><code>facet cut --layout 4x3</code>: the film plus a terminal that replays the real build</sub></p>

## 60-second start

```bash
git clone https://github.com/<you>/facet && cd facet
python3 facet.py doctor                                   # finds Blender, ffmpeg, your GPU
python3 facet.py check   examples/ring/scene.py           # validates the teardown (seconds)
python3 facet.py still   examples/ring/scene.py --at macro
python3 facet.py preview examples/ring/scene.py           # 12 s low-res test film
python3 facet.py render  examples/ring/scene.py           # the real thing: 60 s · 60 fps · 1080p
python3 facet.py cut     out/ring/ring_60fps.mp4 --layout 4x3
```

Needs **Blender 4.2+** (free) and **ffmpeg**. Step-by-step for every OS: [docs/INSTALL.md](docs/INSTALL.md).

## How it works

```
 prompt / photo ──► agent writes scene.py ──► facet check ──► stills ──► preview ──► render ──► cut
                     (facetkit: gems,         (layer order,   (look     (motion    (local or   (terminal
                      metals, geometry)        clearance)      dev)      test)      cloud GPU)  edit)
```

A scene is just a `build()` function that returns a `Product`:

```python
import facetkit as fk

def build():
    root = fk.root('RING')
    band = fk.revolve('shank', [(8.6, -1), (10.5, 0), (8.6, 1)], fk.metal('rose_gold'), parent=root)
    stone = fk.instance(fk.brilliant(3.0), 'centre_stone', (0, 0, 14.3), parent=root)
    claws = [...]
    return fk.Product(root, radius=14, layers=[
        fk.Layer('centre stone', [stone], 34),     # lifts 34 mm, first out, last back in
        fk.Layer('claws', claws, 26),
    ])
```

Everything else (studio lights, cameras, timing, focus pulls, teardown order, render farm logic, encoding) is FACET's job.
Deep dive: [docs/HOW_IT_WORKS.md](docs/HOW_IT_WORKS.md) · full API: [docs/SCENE_API.md](docs/SCENE_API.md).

## Use it from your agent

| Agent | How |
|---|---|
| **Claude** (Claude.ai, Claude Code, desktop) | Install the skill from [`skill/facet`](skill/facet/SKILL.md) (or `dist/facet.skill`). Then: *"make a FACET film of this watch"* |
| **Codex, Cursor, Copilot, Windsurf, Gemini CLI** | Open the repo. They read [`AGENTS.md`](AGENTS.md) / [`GEMINI.md`](GEMINI.md) and follow the same workflow |
| **No agent** | Copy `examples/ring/scene.py`, edit, run the commands above |

## Commands

| Command | What it does |
|---|---|
| `doctor [--deep]` | Checks Python, Blender, ffmpeg, GPUs; `--deep` also renders a test frame |
| `check SCENE` | Validates the teardown: layer order, clearance between every neighbouring pair |
| `still SCENE --at hero\|macro\|profile\|explode\|end\|<sec>` | One full-quality frame |
| `preview SCENE` | 12 s · 24 fps · 30 % · 12 spp: checks motion in minutes |
| `estimate SCENE --price 0.35` | Renders two test frames, prints hours and cost for 1/2/4/8 GPUs |
| `render SCENE [--gpus auto] [--seconds 60 --fps 60 --samples 128]` | Full film, all GPUs, resumable, encoded to H.264 |
| `status OUTDIR` | Progress and time left (great on a server) |
| `cut VIDEO --layout 16x9\|4x3\|9x16` | Split-screen terminal edit built from the film's real metadata |

## Run it anywhere

| Machine | Backend | Typical 60 s film |
|---|---|---|
| RTX 4090 ×2 (cloud) | OptiX | ~1 h |
| RTX 4090 / 3090 (desktop) | OptiX | ~2 h |
| Apple M3 Max / M4 Pro | Metal | overnight |
| Any CPU | CPU | days. Use `preview`, `still` or [the cloud](docs/CLOUD.md) |

## FAQ

**Can it copy a famous watch or logo?** No. FACET is for original designs. Ask your agent for "an original piece in the spirit of" a style, without brand names or logos.

**Do I need to know Blender?** No. You never open it. Blender runs headless as the render engine.

**How real is the physics?** Cycles is a production path tracer. Gems use measured refractive indices and Abbe numbers. Metals are energy-conserving GGX with anisotropy. Denoising uses OpenImageDenoise.

**What does the terminal edit show?** A replay of the real pipeline: scene stats, materials, check results, GPU names and timings come from `meta.json`, which the render writes.

## License

MIT for the code. Fonts: JetBrains Mono (OFL), DejaVu (free license). Example models are original designs.
