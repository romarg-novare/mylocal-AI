"""Connect Open WebUI to local ComfyUI with an SDXL-Turbo workflow (run inside the open-webui container)."""
import json, sqlite3, time

DB = "/app/backend/data/webui.db"

# ComfyUI API-format workflow: official SDXL-Turbo setup (SamplerCustom + SDTurboScheduler, CFG 1.0)
WORKFLOW = {
    "4": {"class_type": "CheckpointLoaderSimple",
          "inputs": {"ckpt_name": "sd_xl_turbo_1.0_fp16.safetensors"}},
    "5": {"class_type": "EmptyLatentImage",
          "inputs": {"width": 512, "height": 512, "batch_size": 1}},
    "6": {"class_type": "CLIPTextEncode",
          "inputs": {"text": "a photo of a cat", "clip": ["4", 1]}},
    "7": {"class_type": "CLIPTextEncode",
          "inputs": {"text": "", "clip": ["4", 1]}},
    "14": {"class_type": "KSamplerSelect",
           "inputs": {"sampler_name": "euler_ancestral"}},
    "22": {"class_type": "SDTurboScheduler",
           "inputs": {"steps": 2, "denoise": 1.0, "model": ["4", 0]}},
    "13": {"class_type": "SamplerCustom",
           "inputs": {"add_noise": True, "noise_seed": 0, "cfg": 1.0,
                      "model": ["4", 0], "positive": ["6", 0], "negative": ["7", 0],
                      "sampler": ["14", 0], "sigmas": ["22", 0], "latent_image": ["5", 0]}},
    "8": {"class_type": "VAEDecode",
          "inputs": {"samples": ["13", 0], "vae": ["4", 2]}},
    "9": {"class_type": "SaveImage",
          "inputs": {"filename_prefix": "MyLocal", "images": ["8", 0]}},
}

# Which workflow inputs Open WebUI fills from each request
NODES = [
    {"type": "prompt", "key": "text", "node_ids": ["6"]},
    {"type": "model", "key": "ckpt_name", "node_ids": ["4"]},
    {"type": "width", "key": "width", "node_ids": ["5"]},
    {"type": "height", "key": "height", "node_ids": ["5"]},
    {"type": "n", "key": "batch_size", "node_ids": ["5"]},
    {"type": "steps", "key": "steps", "node_ids": ["22"]},
    {"type": "seed", "key": "noise_seed", "node_ids": ["13"]},
]

SETTINGS = {
    "image_generation.enable": True,
    "image_generation.engine": "comfyui",
    "image_generation.comfyui.base_url": "http://127.0.0.1:8188",
    "image_generation.comfyui.workflow": json.dumps(WORKFLOW, indent=2),
    "image_generation.comfyui.nodes": NODES,
    "image_generation.model": "sd_xl_turbo_1.0_fp16.safetensors",
    "image_generation.size": "512x512",   # SDXL-Turbo's native size; fastest on CPU
    "image_generation.steps": 2,          # Turbo: 1-4 steps; 2 balances speed and quality
    # Skip the extra LLM call that rewrites the prompt (saves ~15 s per image on CPU)
    "image_generation.prompt.enable": False,
}

c = sqlite3.connect(DB)
now = int(time.time())
for k, v in SETTINGS.items():
    n = c.execute("update config set value=?, updated_at=? where key=?", (json.dumps(v), now, k)).rowcount
    print(f"{k}: {'updated' if n else 'MISSING'}")

# Image button in chat runs the image directly only in "legacy" function calling
# (native mode expects the model to call the built-in generate_image tool, which is off for speed).
row = c.execute("select value from config where key='models.default_params'").fetchone()
params = json.loads(row[0]) if row and row[0] else {}
params["function_calling"] = "legacy"
c.execute("update config set value=?, updated_at=? where key='models.default_params'", (json.dumps(params), now))
print("models.default_params:", params)
c.commit()
