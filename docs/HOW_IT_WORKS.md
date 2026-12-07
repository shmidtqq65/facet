# How FACET works

```
facet.py (any Python)                         facetkit (inside Blender)
──────────────────────                        ─────────────────────────────────────────────
doctor / check / still / preview / render  ─► runner.py ─► your scene.py: build() -> Product
estimate / status / encode / cut               │            studio.setup(radius)
                                               │            Film(product, seconds, fps)
                                               ├─ --check   validate teardown
                                               ├─ --meta    write meta.json (stats, materials, timings)
                                               ├─ --still   one frame
                                               └─ frames    render loop (resumable, per-worker frame split)
```

`facet.py` never imports Blender. It finds a Blender binary (or a Python with the `bpy` module), starts it headless with
`facetkit/runner.py`, and coordinates workers, progress, encoding and the terminal edit.

## 1. The scene

A scene file defines `SCENE = {...}` (title, prompt) and `build()` which returns a `Product`:

* **root**: an empty that every part hangs under. Units are millimetres, the product's face points to +Z.
* **layers**: what the teardown removes, listed outside-in. Positive offset lifts, negative drops.
* **detach**: parts that slide out of frame first (straps, cables, stands).
* **radius**: drives camera distances, light positions and light power, so a ring and a sneaker are framed and lit alike.

## 2. Look development

* **Gems** (`facetkit/gems.py`): round brilliant from a convex hull of real facet vertices (table 57 %, crown 16.2 %,
  pavilion 43.1 %), tapered step-cut baguettes, hex-grid pavé with merged metal beads, halos, channel rings.
* **Materials** (`facetkit/materials.py`): Principled BSDF with measured IOR + Abbe number (dispersion) for gems,
  thin-film AR coating for crystals, anisotropic brushed metals, clear-coated lacquer, procedural croc leather.
* **Studio** (`facetkit/studio.py`): a procedural equirectangular softbox environment (no external HDRI), three area lights
  and ten small point "sparks" for diamond scintillation. The camera sees a near-black backdrop, reflections see the studio.

## 3. The director (`facetkit/film.py`)

All timings are defined for 60 s and scale to any duration:

| Shot | 60 s timing | Camera |
|---|---|---|
| Hero orbit | 0-12 s | 100 mm lens, f/6.3, spherical orbit −28° → +10°, elevation 50° → 58° |
| Macro glide | 12-22 s | 100 mm, f/2.8, linear glide across the richest detail (`macro=` to aim it) |
| Profile | 22-30 s | 92 mm, f/8, low orbit, pulled back automatically for tall products |
| Teardown | 30-48 s | 64 mm, f/8 → f/11, pull-back then a slow 10° drift |
| Reassembly | 48-60 s | slerps from the teardown pose back to the hero pose, final push-in |

**Teardown choreography:** detachables leave first (1.5 s). Up-layers start 0.5 s apart, outermost first;
down-layers interleave at 1 s spacing. Each move is 2.67 s with quintic easing. Reassembly runs the exact reverse.
Because outer layers start earlier *and* travel further, their order can never invert in flight.

## 4. Validation (`facet check`)

Before any rendering, FACET:
1. checks up-layers are listed with decreasing offsets and down-layers outside-in;
2. explodes the product, measures every layer's Z-extent in product space (together with the remaining "body"),
   sorts them and requires a gap ≥ `min_gap` between each neighbouring pair.

The report (gaps, min gap, intersections = 0) is stored in `meta.json` and shown in the terminal edit.

## 5. Rendering

* Cycles, 128 samples, adaptive sampling (threshold 0.02), OpenImageDenoise, 24 transmission bounces (diamonds need them),
  reflective + refractive caustics, AgX Medium High Contrast.
* Device order: OptiX → CUDA → HIP → Metal → oneAPI → CPU.
* Multi-GPU: one worker per NVIDIA card (`CUDA_VISIBLE_DEVICES`), frames interleaved (worker *i* renders *i, i+N, i+2N...*).
* Persistent data keeps the BVH between frames, so animated frames are ~3× faster than the first one.
* Resumable: frames are written atomically (`.tmp.png` → rename), existing frames are skipped.
* Encoding: H.264 CRF 14, `yuv420p`, `+faststart`, short fade in/out.

## 6. The terminal edit (`facet cut`)

Picks the strongest window of each shot (proportional to duration), opens with the prompt being typed, then splits the
screen. The terminal replays the real pipeline from `meta.json`: scene stats, live pavé placement, materials, studio,
a test frame with a samples counter, the teardown check, GPU names, a render monitor synced to the film, explode/seat
events that fire on the exact frames the parts move, the encode and the final file size.
Layouts: `16x9` (terminal left), `4x3` (video top, two-column terminal), `9x16` (vertical, for Reels/TikTok/Shorts).
