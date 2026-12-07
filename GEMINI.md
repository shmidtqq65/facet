# AGENTS.md: FACET for Codex, Cursor, Copilot, Windsurf, Gemini CLI and any coding agent

This repository is **FACET**, an engine that turns a product into a path-traced 60 fps film with an exploded teardown.
When the user asks for a product film, render, teardown or "FACET video", follow `skill/facet/SKILL.md` exactly.
It is the single source of truth for the workflow.

Short version:
1. `python3 facet.py doctor` (install Blender 4.2+ / ffmpeg per `docs/INSTALL.md` if missing).
2. Write `scenes/<name>/scene.py` with `facetkit` (`docs/SCENE_API.md`). Original designs only, 1 unit = 1 mm, face +Z.
3. `facet.py check` → `facet.py still --at hero|macro|explode` (look at the images) → `facet.py preview`.
4. `facet.py estimate --price X`, then `facet.py render` locally or `bash cloud/film.sh` on a GPU server (`docs/CLOUD.md`).
5. `facet.py cut <video> --layout 4x3|16x9|9x16`.

Code map: `facet.py` CLI (no Blender import) · `facetkit/` runs inside Blender (`runner.py` entry, `film.py` director +
renderer, `gems.py`, `materials.py`, `geo.py`, `studio.py`, `product.py`) · `tools/cut.py` terminal edit · `cloud/` server scripts.
Never fabricate numbers in the terminal edit. They come from `out/<name>/meta.json`.
