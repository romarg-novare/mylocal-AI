# Local AI agent setup (reference)

Self-hosted AI chat/agent on a CPU-only VM: **Ollama** runs the model, **Open WebUI** is the chat UI,
**Tailscale Funnel** publishes it over HTTPS, and a **GitHub Pages** site links to it.

Last updated: 2026-11-27

```
Browser ──► GitHub Pages (romarg-novare.github.io/mylocal-AI)
   │            └─ "Open AI Chat" link
   ▼
https://stt-mylocal.tail1debba.ts.net   (Tailscale Funnel, Let's Encrypt HTTPS)
   ▼
Open WebUI v0.13.5   (Docker, host network, port 8080)
   ▼
Ollama 0.40.18       (systemd, port 11434)
   ▼
local-agent          (qwen3.5:35b-a3b, 9 threads, 32k context)

Open WebUI ──► ComfyUI v0.45.0 (127.0.0.1:8188, CPU) ──► SDXL-Turbo   [Image button]
```

## Current state

| Component | Version / setting | Config |
|---|---|---|
| VM | Ubuntu 24.04, 10 vCPU (Xeon Gold 6252, AVX-512), 62 GB RAM, no GPU, text-only (no desktop) | — |
| Ollama | 0.40.18, one model at a time, 30 min keep-alive, flash attention, q8_0 KV cache | [`ollama/override.conf`](ollama/override.conf) |
| Model | `local-agent` = qwen3.5:35b-a3b (22 GB), 9 threads, 32k ctx (model max 262k) | [`ollama/Modelfile.local-agent`](ollama/Modelfile.local-agent) |
| Open WebUI | v0.13.5 in Docker, volume `open-webui`, branded **MyLocal AI** with prompt suggestions and an info banner | [`open-webui/`](open-webui/) |
| Image generation | ComfyUI v0.45.0 (CPU, Docker) + SDXL-Turbo, ~13 s per 512×512 image, Image button in chat | [`comfyui/`](comfyui/README.md) |
| Public access | Tailscale Funnel → https://stt-mylocal.tail1debba.ts.net | [`tailscale/`](tailscale/README.md) |
| Landing page | GitHub Pages from `main` / root | [`../index.html`](../index.html) |

**Performance** (desktop off, thinking off): ~11 tok/s generation, ~80 tok/s prompt reading,
~28 s cold model load. A short question in Open WebUI answers in ~15–20 s.

## Rebuild from scratch

Run as root on the VM.

### 1. Ollama

```sh
curl -fsSL https://ollama.com/install.sh -o ollama-install.sh && sh ollama-install.sh
install -m 644 setup/ollama/override.conf /etc/systemd/system/ollama.service.d/override.conf
systemctl daemon-reload && systemctl restart ollama
```

### 2. Model

```sh
ollama pull qwen3.5:35b-a3b
ollama create local-agent -f setup/ollama/Modelfile.local-agent
```

### 3. Open WebUI

```sh
cp setup/open-webui/open-webui.env.example /root/open-webui.env
chmod 600 /root/open-webui.env
echo "WEBUI_SECRET_KEY=$(openssl rand -hex 32)" >> /root/open-webui.env
sh setup/open-webui/run.sh
```

Open `http://<vm-ip>:8080` **immediately** and create the admin account (the first visitor becomes admin).
Then set the concise system prompt: **Settings → General → System Prompt**:

> Be concise. Answer directly in as few words as needed. Use short bullet points instead of long paragraphs. Skip introductions, summaries and repetition. Give more detail only when asked.

Then create the **MyLocal Assistant** model profile (display name, avatar, description, public access) and clean UI defaults:

```sh
docker cp setup/open-webui/create-model-profile.py open-webui:/tmp/p.py
docker exec -w /app/backend -e PYTHONPATH=/app/backend open-webui python3 /tmp/p.py
docker restart open-webui
```

Existing install instead of a fresh one? Use [`open-webui/apply-settings.py`](open-webui/apply-settings.py).

### 4. Image generation (optional)

See [`comfyui/README.md`](comfyui/README.md).

### 5. Public HTTPS

See [`tailscale/README.md`](tailscale/README.md).

### 6. Free the CPU (recommended)

```sh
systemctl set-default multi-user.target   # boot without desktop
systemctl isolate multi-user.target       # stop desktop now (closes desktop apps)
# Revert: systemctl set-default graphical.target && systemctl start gdm
```

### 7. Disable services that always fail (optional)

On this VM both failed at every boot and do nothing useful:

```sh
systemctl disable systemd-networkd-wait-online.service ubuntu-advantage.service
systemctl reset-failed
# Revert: systemctl enable <name>
```

- `systemd-networkd-wait-online`: NetworkManager runs the network (`networkctl` shows every link
  "unmanaged"), so it always timed out after ~2 min. `NetworkManager-wait-online` stays enabled,
  so services that need the network still wait for it.
- `ubuntu-advantage`: Ubuntu Pro auto-attach only works on cloud images; `pro attach` still works manually.

### 8. Scheduled jobs (root crontab)

```
30 3 * * *  /opt/comfyui/cleanup-output.sh   # delete ComfyUI output images older than 7 days
*/5 * * * * /opt/comfyui/idle-unload.py      # unload ComfyUI model after 15 idle minutes
```

## Benchmark

```sh
OLLAMA_URL=http://<vm-ip>:11434 python3 setup/benchmarks/bench.py local-agent
OLLAMA_URL=http://<vm-ip>:11434 python3 setup/benchmarks/bench.py local-agent --threads 8 9 10
```

### Results (2026-11-27)

| Model | Generation | Prompt | Tool calls | Notes |
|---|---|---|---|---|
| **local-agent** (qwen3.5:35b-a3b) | **10.3–11.4 tok/s** | 73–85 tok/s | 3/3 | Chosen: best quality at top speed |
| qwen3.5:4b | 9.3 tok/s | 85 tok/s | 3/3 | Faster load (7 s) but weaker answers; removed |
| qwen3.5:9b | 4.8 tok/s | 43 tok/s | 3/3 | Removed |
| gemma4:12b | 4.3 tok/s | 29 tok/s | 3/3 | Removed |

Threads (local-agent, desktop off):

| Threads | Idle | One core busy |
|---|---|---|
| 8 | 10.27 tok/s | 10.34 tok/s |
| **9** (chosen) | 10.92 tok/s | 10.32 tok/s |
| 10 | 11.00 tok/s | risky: collapsed to 0.24 tok/s earlier under load |

## Lessons learned (troubleshooting)

| Symptom | Cause | Fix |
|---|---|---|
| Generation at **0.24 tok/s** | `num_thread` = all 10 cores while other processes used CPU; llama.cpp threads wait on each other | Use 1 fewer thread than cores (`num_thread 9`) |
| Open WebUI replies take **4–9 minutes** | Qwen3.5 **thinks by default**: 2,260 hidden reasoning tokens for a 3-sentence answer | `DEFAULT_MODEL_PARAMS={"think": false}` and `TASK_MODEL_PARAMS={"think": false}` (Modelfile can't set it) |
| First reply takes **~3 min** before any text | Open WebUI 0.13 built-in tools add **~7,400 tokens** to every prompt (171 s to read on CPU) | `DEFAULT_MODEL_METADATA={"capabilities": {"builtin_tools": false}}` |
| **"Invalid agent model"** (HTTP 400) | Open WebUI 0.13 reserves model IDs starting with `agent:` | Name the model `local-agent`, not `agent` |
| Default model not selected | Open WebUI matches IDs exactly; `agent` ≠ `agent:latest` | Use full IDs like `local-agent:latest` |
| Long, slow answers | Model writes ~700 tokens for simple questions | Concise system prompt (above) |
| `spice-vdagent` stuck at **100% CPU** for 13 days | Known desktop-agent hang under SPICE remote desktop | Restart it, or run the VM text-only (step 5) |
| Open WebUI image button: "An error occurred while generating an image", nothing reaches ComfyUI | 0.13 reads image engines from `images.connections`; old `image_generation.*` keys are only migrated once at first start | Run `comfyui/owui-image-connection.py` |
| Tailscale "can't connect until your tailnet admin chooses a plan" | Logged in with the work account → company tailnet | `tailscale logout`, log in with a personal (GitHub) account |
| Funnel URL dead after rename | Funnel config is tied to the old hostname | `tailscale funnel reset && tailscale funnel --bg 8080` |

## Day-to-day commands

```sh
ollama ps                                   # what's loaded
ollama list                                 # installed models
journalctl -u ollama -f | grep -E 'eval time|n_gen'   # live speed
docker logs -f open-webui                   # Open WebUI log
docker restart open-webui
tailscale funnel status
```

## Not in this repo (on the VM only)

- `/root/open-webui.env`: contains `WEBUI_SECRET_KEY`. Never commit it.
- Open WebUI data (accounts, chats): Docker volume `open-webui`. Back up with
  `docker run --rm -v open-webui:/data -v $PWD:/backup alpine tar czf /backup/open-webui.tgz -C /data .`
- Rollback copy of the original Ollama config: `/root/ollama-override.conf.bak-2026-11-27`
