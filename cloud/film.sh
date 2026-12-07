#!/usr/bin/env bash
# Start a full render in the background (survives closing the terminal / browser tab).
# Usage:  bash cloud/film.sh path/to/scene.py [extra facet.py render options]
set -e
cd "$(dirname "$0")/.."
SCENE="${1:?usage: bash cloud/film.sh path/to/scene.py [options]}"; shift || true
NAME=$(basename "$(dirname "$SCENE")"); [ "$(basename "$SCENE")" != "scene.py" ] && NAME=$(basename "$SCENE" .py)
mkdir -p out
tmux kill-session -t facet 2>/dev/null || true
tmux new-session -d -s facet ".venv/bin/python facet.py render '$SCENE' $* 2>&1 | tee out/$NAME.log"
echo "✻ Rendering in the background (tmux session 'facet')."
echo "  progress:   .venv/bin/python facet.py status out/$NAME"
echo "  live view:  tmux attach -t facet      (leave with Ctrl+B, then D)"
