"""Register local ComfyUI (SDXL-Turbo) as an Open WebUI 0.13 image connection and make it the default.

Open WebUI 0.13 reads image engines from the `images.connections` list. The older
`image_generation.engine` / `image_generation.comfyui.*` keys are only migrated ONCE at first start,
so setting them later does nothing ("An error occurred while generating an image").

Run AFTER owui-image-settings.py (it reads the workflow/nodes saved there):
    docker cp owui-image-connection.py open-webui:/tmp/c.py
    docker exec -w /app/backend -e PYTHONPATH=/app/backend open-webui python3 /tmp/c.py
    docker restart open-webui
"""
import json, sqlite3, time

from open_webui.utils.images.connections import (
    PUBLIC_ACCESS_GRANTS,
    get_image_model_ref,
    normalize_image_connection,
)

DB = "/app/backend/data/webui.db"
CONNECTION_ID = "local-comfyui"
MODEL = "sd_xl_turbo_1.0_fp16.safetensors"

c = sqlite3.connect(DB)
legacy = dict(c.execute("select key, value from config where key in "
                        "('image_generation.comfyui.workflow','image_generation.comfyui.nodes')").fetchall())
workflow = json.loads(legacy["image_generation.comfyui.workflow"])   # stored JSON string of the workflow
nodes = json.loads(legacy["image_generation.comfyui.nodes"])

connection = normalize_image_connection({
    "id": CONNECTION_ID,
    "name": "Local ComfyUI (SDXL-Turbo)",
    "type": "comfyui",
    "url": "http://127.0.0.1:8188",
    "key": "",
    "config": {
        "enable": True,
        "capabilities": {"image_generation": True, "image_edit": False},
        "model_ids": [MODEL],
        "access_grants": PUBLIC_ACCESS_GRANTS,   # every signed-in user may generate images
        "auth_type": "none",
        "size": "512x512",
        "steps": 2,
        "workflow": workflow,
        "nodes": nodes,
    },
})

now = int(time.time())
default_ref = get_image_model_ref(CONNECTION_ID, MODEL)
for key, value in (("images.connections", [connection]), ("image_generation.default_model", default_ref)):
    n = c.execute("update config set value=?, updated_at=? where key=?", (json.dumps(value), now, key)).rowcount
    print(key, "updated" if n else "MISSING")
c.commit()
print("default image model:", default_ref)
