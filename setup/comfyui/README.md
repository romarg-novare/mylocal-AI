# Image generation: ComfyUI + SDXL-Turbo (CPU)

Open WebUI's **Image** button sends the prompt to ComfyUI on the same VM, which renders it with
SDXL-Turbo and returns the picture into the chat.

| | |
|---|---|
| ComfyUI | v0.45.0, Docker image `mylocal/comfyui:v0.45.0-cpu`, PyTorch 2.15 CPU, 9 threads |
| Listens on | `127.0.0.1:8188` only (not exposed; Open WebUI reaches it on localhost) |
| Model | `sd_xl_turbo_1.0_fp16.safetensors` (6.9 GB) in `/opt/comfyui/models/checkpoints` |
| Defaults | 512×512, 2 steps, CFG 1.0, euler_ancestral + SDTurboScheduler |
| License | SDXL-Turbo: Stability AI non-commercial research community license |

## Speed on 10 Xeon cores (512×512)

| Steps | Time per image |
|---|---|
| 1 | ~9 s |
| **2 (default)** | **~13 s** |
| 4 | ~23 s |
| First image after start | ~2 min (loads 9.8 GB into RAM) |

Image and chat generation share the CPU; generating while chatting slows both.

## Install

```sh
mkdir -p /opt/comfyui/models/checkpoints /opt/comfyui/{output,input,user}
curl -fL -o /opt/comfyui/models/checkpoints/sd_xl_turbo_1.0_fp16.safetensors \
  https://huggingface.co/stabilityai/sdxl-turbo/resolve/main/sd_xl_turbo_1.0_fp16.safetensors
cp setup/comfyui/Dockerfile /opt/comfyui/ && cd /opt/comfyui
docker build -t mylocal/comfyui:v0.45.0-cpu .
chown -R 1000:1000 /opt/comfyui/output /opt/comfyui/input /opt/comfyui/user
docker run -d --name comfyui --restart unless-stopped --network host \
  -v /opt/comfyui/models:/app/models -v /opt/comfyui/output:/app/output \
  -v /opt/comfyui/input:/app/input -v /opt/comfyui/user:/app/user \
  mylocal/comfyui:v0.45.0-cpu
```

## Connect Open WebUI

```sh
docker cp setup/comfyui/owui-image-settings.py open-webui:/tmp/i.py
docker exec open-webui python3 /tmp/i.py
docker cp setup/comfyui/owui-image-connection.py open-webui:/tmp/c.py
docker exec -w /app/backend -e PYTHONPATH=/app/backend open-webui python3 /tmp/c.py
docker restart open-webui
```

Both scripts are needed. Open WebUI 0.13 reads image engines from the `images.connections` list;
the older `image_generation.*` keys alone are ignored after the first start, which shows up as
"An error occurred while generating an image" with nothing reaching ComfyUI.

This sets the ComfyUI engine, the SDXL-Turbo workflow and node mapping, 512×512 / 2 steps,
turns off LLM prompt rewriting (saves ~15 s), and sets function calling to **legacy**.

Why legacy: in Open WebUI 0.13's default (native) mode the Image button only works if the model calls
the built-in `generate_image` tool, and built-in tools are off here because they add ~7,400 tokens to
every prompt. In legacy mode the Image button sends the prompt straight to ComfyUI.

## Automatic cleanup of /opt/comfyui/output

ComfyUI keeps a copy of every image it renders (~350-400 KB each). Open WebUI stores its own copy
for the chat, so old ComfyUI copies can be deleted safely.

```sh
cp setup/comfyui/cleanup-output.sh /opt/comfyui/ && chmod 755 /opt/comfyui/cleanup-output.sh
(crontab -l 2>/dev/null; echo '30 3 * * * /opt/comfyui/cleanup-output.sh') | crontab -
journalctl -t comfyui-cleanup        # see what each run removed
```

Deletes `.png/.jpg/.webp` older than 7 days (edit `KEEP_DAYS`), daily at 03:30 UTC.

## Auto-unload the model when idle

Loaded, ComfyUI holds ~18.5 GiB of RAM (SDXL-Turbo unpacked to fp32 on CPU). After 15 idle minutes
it is told to free it via `POST /free` (~18.5 → 8-10 GiB). The next image takes ~4 s longer.

```sh
cp setup/comfyui/idle-unload.py /opt/comfyui/ && chmod 755 /opt/comfyui/idle-unload.py
(crontab -l 2>/dev/null; echo '*/5 * * * * /opt/comfyui/idle-unload.py') | crontab -
journalctl -t comfyui-idle-unload    # see each unload
```

## Test without Open WebUI

```sh
python3 setup/comfyui/test-gen.py 1 2 4   # prints seconds per image for each step count
```

Images are saved in `/opt/comfyui/output`.
