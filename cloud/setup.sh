#!/usr/bin/env bash
# FACET cloud setup: any Ubuntu 22.04/24.04 server with an NVIDIA GPU (driver installed).
# Usage:  bash cloud/setup.sh
set -e
cd "$(dirname "$0")/.."
SUDO=""; [ "$(id -u)" != "0" ] && SUDO="sudo"
echo "✻ FACET cloud setup"
if command -v nvidia-smi >/dev/null && nvidia-smi >/dev/null 2>&1; then nvidia-smi -L; else
  echo "!! No NVIDIA driver found. Pick a server image with CUDA / NVIDIA drivers (see docs/CLOUD.md)."; fi
export DEBIAN_FRONTEND=noninteractive
$SUDO apt-get update -qq
$SUDO apt-get install -y -qq ffmpeg tmux curl unzip libxi6 libxxf86vm1 libxfixes3 libxrender1 libgl1 libxkbcommon0 \
  libsm6 libice6 libegl1 libglib2.0-0 >/dev/null
if [ ! -x .venv/bin/python ]; then
  curl -LsSf https://astral.sh/uv/install.sh | sh >/dev/null
  export PATH="$HOME/.local/bin:$PATH"
  uv venv -q -p 3.13 .venv
  uv pip install -q -p .venv/bin/python bpy==5.3.0 pillow numpy
fi
.venv/bin/python facet.py doctor
echo
echo "Next:  bash cloud/film.sh examples/chronograph/scene.py"
