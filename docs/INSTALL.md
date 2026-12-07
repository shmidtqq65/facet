# Install FACET

You need three things: **Blender 4.2 or newer** (free), **ffmpeg** (free) and **Python 3.9+**.
After installing, run `python3 facet.py doctor` inside the FACET folder. Every line should be green.

---

## macOS (Apple Silicon or Intel)

1. **Blender.** Download it from https://www.blender.org/download/, open the `.dmg` and drag Blender into *Applications*.
   FACET finds it there automatically.
2. **ffmpeg.** Open *Terminal* (Cmd + Space, type "Terminal", Enter) and paste:
   ```bash
   /bin/bash -c "$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)"   # skip if you already have Homebrew
   brew install ffmpeg
   ```
3. **FACET.**
   ```bash
   cd ~/Downloads
   git clone https://github.com/shmidtqq65/facet && cd facet
   python3 -m pip install --user pillow numpy      # only needed for `facet cut`
   python3 facet.py doctor
   ```
4. Test: `python3 facet.py still examples/ring/scene.py --at hero`. The picture appears in `out/ring/`.

Apple Silicon renders on the GPU through Metal automatically. A full 60 s film takes a night on M3 Max class machines.
For faster results use [the cloud](CLOUD.md).

---

## Windows 10 / 11

1. **Blender.** Download the Windows installer from https://www.blender.org/download/ and install it with the default options.
   FACET looks in `C:\Program Files\Blender Foundation\`.
2. **Python.** Install it from https://www.python.org/downloads/ and tick **"Add python.exe to PATH"** on the first screen.
3. **ffmpeg.** Open *PowerShell* (Start, type "PowerShell") and run:
   ```powershell
   winget install --id Gyan.FFmpeg -e
   ```
   Close and reopen PowerShell afterwards.
4. **FACET.** Download the repository as a ZIP (green *Code* button, *Download ZIP*), unzip it, open PowerShell in that folder
   (Shift + right click, "Open PowerShell window here") and run:
   ```powershell
   python -m pip install pillow numpy
   python facet.py doctor
   ```
NVIDIA cards use OptiX automatically, AMD cards use HIP. Use `python` instead of `python3` in every command.

---

## Linux (Ubuntu / Debian)

```bash
sudo apt update && sudo apt install -y ffmpeg git python3-pip
# Blender: download the Linux .tar.xz from https://www.blender.org/download/ into ~/Downloads, then:
tar xf ~/Downloads/blender-*-linux-x64.tar.xz -C ~ && mv ~/blender-*-linux-x64 ~/blender
# (or headless via pip, no GUI, perfect for servers: see cloud/setup.sh)
git clone https://github.com/shmidtqq65/facet && cd facet
python3 -m pip install --user pillow numpy
python3 facet.py doctor
```
FACET finds `~/blender*/blender`, `blender` on PATH, or `/snap/bin/blender`. NVIDIA needs the proprietary driver (`nvidia-smi` must work).

---

## Point FACET to a specific Blender

```bash
python3 facet.py --blender "/path/to/blender" doctor
# or permanently
export FACET_BLENDER="/path/to/blender"
```
A Python interpreter that has the `bpy` module installed also works: `.venv/bin/python facet.py doctor`.

## Troubleshooting

| Symptom | Fix |
|---|---|
| `Blender not found` | Install Blender 4.2+, or pass `--blender /path/to/blender` |
| `ffmpeg not found` | Install ffmpeg (above). Frames are kept in `out/<name>/frames`, then run `python3 facet.py encode out/<name>` |
| Renders on CPU although you have a GPU | Update the GPU driver. NVIDIA: `nvidia-smi` must list the card |
| Render was interrupted | Run the same `render` command again: finished frames are skipped |
| `check` fails | It tells you which two layers collide. Increase the offset difference between them |
