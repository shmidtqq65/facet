# Render in the cloud

A 60 s / 60 fps film is 3,600 path-traced frames. On rented NVIDIA GPUs it is a coffee break and a few dollars.
FACET needs nothing special: **any Ubuntu 22.04/24.04 server with an NVIDIA GPU and its driver.**

**Real numbers from the example film:** 2× RTX 4090, 128 samples, 1080p. 3,600 frames in **56 minutes**. The full session
including setup cost about 400 ₽ (≈ $5).

## The universal recipe (any provider)

```bash
# 1. on the server
git clone https://github.com/<you>/facet && cd facet      # or upload the ZIP
bash cloud/setup.sh                                        # 5-10 min: ffmpeg, Blender (bpy), checks the GPU
.venv/bin/python facet.py estimate examples/chronograph/scene.py --price 0.35   # optional: time + cost
bash cloud/film.sh examples/chronograph/scene.py           # starts in the background

# 2. any time later
.venv/bin/python facet.py status out/chronograph           # frames done, minutes left

# 3. when it says VIDEO READY, download out/chronograph/chronograph_60fps.mp4
#    then DELETE the server in the provider's panel (stopped servers usually still bill)
```

`cloud/film.sh` runs inside `tmux`, so you can close the terminal or the browser tab. To watch live: `tmux attach -t facet`
(leave with Ctrl+B then D). If the server reboots, run the same command again: finished frames are kept and skipped.

**Picking a size:** price per GPU-hour is roughly the same whether you rent 1, 2 or 4 cards, so more cards means the same bill
and a shorter wait. 2-4× RTX 4090 is the sweet spot. Avoid H100/H200: great for AI, poor value for path tracing.

---

## immers.cloud (pay in rubles, Mir cards)

1. *Мое облако* → *Создать*. Configuration **RTX4090** → `rtx4090-2.16.64.240` (2 GPUs, ≈ 170 ₽/h) or a 4-GPU option.
2. Image: *Маркетплейс* → **CUDA** → *Ubuntu 24.04 CUDA*. Billing: *Посекундная оплата*.
3. Key pair: add your own public key (`cat ~/.ssh/id_ed25519.pub`), or skip SSH entirely and use **JupyterLab** (step 5).
4. Create and wait until the status is `ACTIVE`.
5. **No SSH needed:** in the server card click **JupyterLab**. Upload the FACET ZIP into `/tmp` (upload button),
   open *Terminal* and run:
   ```bash
   cd ~ && cp /tmp/facet*.zip . && python3 -m zipfile -e facet*.zip . && cd facet* && bash cloud/setup.sh && bash cloud/film.sh examples/chronograph/scene.py
   ```
6. Download the video from JupyterLab (right click → *Download*), then **delete** the server (trash icon in the list).

## Vast.ai (pay with crypto or card, cheapest)

1. Top up credits (BitPay / Crypto.com / card). Search **RTX 4090**, 2-4 GPUs, image `nvidia/cuda:12.x-runtime-ubuntu22.04` or the PyTorch template.
2. *Rent* → *Open* the Jupyter terminal (or SSH) → run the universal recipe.
3. Download via Jupyter, then *Destroy* the instance.

## RunPod (polished UI, card or crypto)

1. *Pods* → *Deploy* → RTX 4090 (Community Cloud is cheaper) → template *RunPod PyTorch* (Ubuntu + CUDA).
2. *Connect* → *Jupyter Lab* → *Terminal* → universal recipe.
3. Download the video, then *Terminate* the pod.

## Any VPS with SSH

```bash
scp facet.zip user@SERVER:~                     # from your computer
ssh user@SERVER
python3 -m zipfile -e facet.zip . && cd facet && bash cloud/setup.sh && bash cloud/film.sh examples/ring/scene.py
# later, from your computer:
scp user@SERVER:~/facet/out/ring/ring_60fps.mp4 .
```

## Cost cheat sheet

Use `facet.py estimate SCENE --price <price per GPU-hour>` for your exact scene. Ballpark for the chronograph on RTX 4090:

| GPUs | Wall time | Device-hours |
|---|---|---|
| 1 | ~2 h | ~2 |
| 2 | ~1 h | ~2 |
| 4 | ~30 min | ~2 |
