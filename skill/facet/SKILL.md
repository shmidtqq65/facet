---
name: facet
description: Make a path-traced, 60 fps cinematic product film (orbit, macro, profile, exploded teardown, reassembly) from a photo or description of a product, with Blender Cycles via the FACET engine, plus an optional split-screen "agent terminal" edit. Use for jewellery, watches, gadgets, packaging and any object that should look photoreal and come apart cleanly.
---

# FACET: product film skill

You turn a product (photo or description) into code, validate it, render it with real light, and cut a social edit.
The engine lives next to this file: `facet.py` (CLI), `facetkit/` (Blender library), `tools/cut.py`, `examples/`, `docs/`.
If you are not inside the FACET repo, copy this skill folder to the working directory first and run everything from there.

## Workflow (do these in order)

1. **Environment.** `python3 facet.py doctor`. If Blender is missing:
   - user's computer: send them `docs/INSTALL.md` steps (Blender 4.2+ and ffmpeg), or
   - sandbox/server: `pip install uv && uv venv -p 3.13 .venv && uv pip install -p .venv/bin/python bpy==5.3.0 pillow numpy`,
     then use `.venv/bin/python facet.py ...` for every command.
2. **Design brief.** From the photo/description list: materials, stone types and counts, main parts, what comes apart.
   Keep it ORIGINAL: no brand names, logos, signature trademarked shapes. Say so in one line if the user asked for a brand.
3. **Write `scenes/<name>/scene.py`** with `import facetkit as fk`, `SCENE = dict(title=..., prompt=<user's words>)` and
   `build() -> fk.Product`. Start from `examples/ring/scene.py` (simple) or `examples/chronograph/scene.py` (complex).
   Rules: 1 unit = 1 mm, real dimensions, face +Z, side detail +X, everything parented to one `fk.root()`,
   layers listed outside-in (positive offsets decreasing, then negative offsets from most negative), offsets big enough
   that exploded parts clear each other (aim for 6-12 mm between neighbours). Put real counts into `stats`.
   API reference: `docs/SCENE_API.md`.
4. **Validate.** `python3 facet.py check scenes/<name>/scene.py`. Fix every red line (it names the two colliding layers).
5. **Look-dev stills.** `still --at hero`, `--at macro`, `--at explode` (use `--res 50 --samples 32` on CPU).
   Look at every image yourself. Fix framing with `radius`, the macro aim with `macro=dict(cam0,tgt0,cam1,tgt1)`,
   poses with `poses=`. Show the user the hero and explode stills before the long render.
6. **Motion test.** `python3 facet.py preview scenes/<name>/scene.py` (12 s, low-res). Watch a contact sheet:
   `ffmpeg -i out/<name>_preview/<name>_24fps.mp4 -vf fps=1,scale=320:-1,tile=4x3 sheet.png`.
7. **Final render.** Run `estimate --price <per GPU-hour>` first and tell the user the time and cost.
   - NVIDIA / Apple Silicon machine: `python3 facet.py render scenes/<name>/scene.py`
   - No GPU: guide them through `docs/CLOUD.md` (`bash cloud/setup.sh && bash cloud/film.sh scenes/<name>/scene.py`).
     Remind them to delete the server after downloading.
8. **Social edit.** `python3 facet.py cut out/<name>/<name>_60fps.mp4 --layout 4x3` (`16x9` for YouTube/X wide,
   `9x16` for Reels/TikTok/Shorts). Everything in the terminal comes from `out/<name>/meta.json`. Do not edit
   the numbers by hand.

## Quality bar

- Gems: always `fk.brilliant` / `fk.baguette` real geometry with `fk.diamond()` (IOR 2.417 + dispersion). Never fake with textures.
- Pavé: `fk.pave_hex(inside, pitch≈2.2×r, r, z, parent, metal=...)` keeps beads between stones.
- Metals: polished `rough 0.05-0.08`, brushed via `fk.brushed()`. Glass over dials: `fk.sapphire_crystal()`.
- Teardown should tell a story: protective layers first (crystal, cap), precious parts next, structure last.
- Default output: 1920×1080, 60 s, 60 fps, 128 spp, one MP4 file.

## Troubleshooting

- Product cut off in a shot: raise `radius` or set `center=`.
- Macro aims at empty space: set `macro=` (world mm, macro pose applied). Test with `still --at macro`.
- Render interrupted: rerun the same command, finished frames are skipped.
- `check` passes but parts touch visually: increase `min_gap` and offsets, check `still --at explode`.
