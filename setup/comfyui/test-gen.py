#!/usr/bin/env python3
"""Generate test images through ComfyUI's API with the SDXL-Turbo workflow and time them.

Usage (on the VM): python3 test-gen.py 1 2 4
"""
import json, sys, time, urllib.request, uuid

URL = "http://127.0.0.1:8188"
steps_list = [int(s) for s in sys.argv[1:]] or [2]


def workflow(prompt, steps, seed):
    return {
        "4": {"class_type": "CheckpointLoaderSimple", "inputs": {"ckpt_name": "sd_xl_turbo_1.0_fp16.safetensors"}},
        "5": {"class_type": "EmptyLatentImage", "inputs": {"width": 512, "height": 512, "batch_size": 1}},
        "6": {"class_type": "CLIPTextEncode", "inputs": {"text": prompt, "clip": ["4", 1]}},
        "7": {"class_type": "CLIPTextEncode", "inputs": {"text": "", "clip": ["4", 1]}},
        "14": {"class_type": "KSamplerSelect", "inputs": {"sampler_name": "euler_ancestral"}},
        "22": {"class_type": "SDTurboScheduler", "inputs": {"steps": steps, "denoise": 1.0, "model": ["4", 0]}},
        "13": {"class_type": "SamplerCustom", "inputs": {
            "add_noise": True, "noise_seed": seed, "cfg": 1.0, "model": ["4", 0], "positive": ["6", 0],
            "negative": ["7", 0], "sampler": ["14", 0], "sigmas": ["22", 0], "latent_image": ["5", 0]}},
        "8": {"class_type": "VAEDecode", "inputs": {"samples": ["13", 0], "vae": ["4", 2]}},
        "9": {"class_type": "SaveImage", "inputs": {"filename_prefix": f"test-{steps}step", "images": ["8", 0]}},
    }


def run(steps):
    # A fresh seed each run: ComfyUI caches identical requests and would return instantly
    body = {"prompt": workflow("a cozy mountain cabin at sunset, warm light, photorealistic", steps,
                               int(time.time())),
            "client_id": uuid.uuid4().hex}
    req = urllib.request.Request(f"{URL}/prompt", data=json.dumps(body).encode(),
                                 headers={"Content-Type": "application/json"})
    pid = json.load(urllib.request.urlopen(req))["prompt_id"]
    t = time.time()
    while True:
        h = json.load(urllib.request.urlopen(f"{URL}/history/{pid}"))
        if pid in h:
            st = h[pid]["status"]
            files = [i["filename"] for o in h[pid]["outputs"].values() for i in o.get("images", [])]
            return time.time() - t, st.get("status_str"), files
        time.sleep(0.5)


for s in steps_list:
    secs, status, files = run(s)
    print(f"steps={s}: {secs:.1f}s status={status} files={files}", flush=True)
