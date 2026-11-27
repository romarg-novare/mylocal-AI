#!/usr/bin/env python3
"""Unload ComfyUI's model from RAM after it has been idle (like Ollama's keep-alive).

Runs every 5 minutes from root's crontab. Frees memory only when:
  1. nothing is running or queued in ComfyUI,
  2. no image was produced in the last IDLE_MINUTES,
  3. the model is actually loaded (container memory above LOADED_GIB).
Cost: the next image takes ~4 s longer while the model reloads (longer if the OS dropped
the model file from its page cache). Measured: 18.5 GiB -> ~8-10 GiB after unloading.

Test: IDLE_MINUTES=0 /opt/comfyui/idle-unload.py   (forces an unload if the model is loaded)
"""
import json, os, subprocess, syslog, time, urllib.request

IDLE_MINUTES = int(os.environ.get("IDLE_MINUTES", "15"))
LOADED_GIB = 12.0
URL = "http://127.0.0.1:8188"
OUTPUT = "/opt/comfyui/output"


def log(msg):
    syslog.openlog("comfyui-idle-unload")
    syslog.syslog(msg)


def container_mem_gib():
    out = subprocess.run(["docker", "stats", "--no-stream", "--format", "{{.MemUsage}}", "comfyui"],
                         capture_output=True, text=True, timeout=30).stdout.split("/")[0].strip()
    units = {"KiB": 1 / 1024 ** 2, "MiB": 1 / 1024, "GiB": 1, "TiB": 1024}
    for u, f in units.items():
        if out.endswith(u):
            return float(out[:-len(u)]) * f
    return 0.0


try:
    queue = json.load(urllib.request.urlopen(f"{URL}/queue", timeout=10))
except Exception:
    raise SystemExit(0)  # ComfyUI not running: nothing to do

if queue.get("queue_running") or queue.get("queue_pending"):
    raise SystemExit(0)

newest = max((os.path.getmtime(os.path.join(OUTPUT, f)) for f in os.listdir(OUTPUT)), default=0)
if time.time() - newest < IDLE_MINUTES * 60:
    raise SystemExit(0)

mem = container_mem_gib()
if mem < LOADED_GIB:
    raise SystemExit(0)

req = urllib.request.Request(f"{URL}/free", data=json.dumps({"unload_models": True, "free_memory": True}).encode(),
                             headers={"Content-Type": "application/json"})
urllib.request.urlopen(req, timeout=30)
time.sleep(5)
log(f"idle {IDLE_MINUTES}+ min: unloaded model, memory {mem:.1f} GiB -> {container_mem_gib():.1f} GiB")
