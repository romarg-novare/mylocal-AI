"""Create the "MyLocal Assistant" profile for local-agent and set clean UI defaults.

Uses Open WebUI's own model code (same as Admin Panel -> Models), so the record is valid.
Run inside the container, then restart it:
    docker cp create-model-profile.py open-webui:/tmp/p.py
    docker exec -w /app/backend -e PYTHONPATH=/app/backend open-webui python3 /tmp/p.py
    docker restart open-webui
"""
import asyncio, base64, io, json, sqlite3, time
from PIL import Image, ImageDraw

MODEL_ID = "local-agent:latest"   # keep the Ollama ID; only the display name changes
DB = "/app/backend/data/webui.db"


def avatar_data_url(size=256):
    """Rounded blue gradient square with a white "M", matching the landing page logo."""
    s = size * 4
    img = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    grad = Image.new("RGBA", (s, s))
    top, bottom = (47, 111, 237), (91, 140, 255)
    gd = ImageDraw.Draw(grad)
    for y in range(s):
        t = y / (s - 1)
        gd.line([(0, y), (s, y)], fill=tuple(int(top[i] + (bottom[i] - top[i]) * t) for i in range(3)) + (255,))
    mask = Image.new("L", (s, s), 0)
    ImageDraw.Draw(mask).rounded_rectangle([0, 0, s - 1, s - 1], radius=int(s * 0.22), fill=255)
    img.paste(grad, (0, 0), mask)
    d = ImageDraw.Draw(img)
    w = int(s * 0.11)
    pts = [(s * 0.24, s * 0.74), (s * 0.24, s * 0.27), (s * 0.5, s * 0.53), (s * 0.76, s * 0.27), (s * 0.76, s * 0.74)]
    d.line(pts, fill=(255, 255, 255, 255), width=w, joint="curve")
    r = w // 2
    for x, y in (pts[0], pts[-1], pts[1], pts[3]):
        d.ellipse([x - r, y - r, x + r, y + r], fill=(255, 255, 255, 255))
    img = img.resize((size, size), Image.LANCZOS)
    buf = io.BytesIO()
    img.save(buf, "PNG", optimize=True)
    return "data:image/png;base64," + base64.b64encode(buf.getvalue()).decode()


async def main():
    from open_webui.models.models import Models, ModelForm

    con = sqlite3.connect(DB)
    admin_id = con.execute("select id from user where role='admin' order by created_at limit 1").fetchone()[0]

    form = ModelForm(
        id=MODEL_ID,
        base_model_id=None,
        name="MyLocal Assistant",
        meta={
            "profile_image_url": avatar_data_url(),
            "description": "Private assistant running on your own server (Qwen3.5 35B-A3B). "
                           "Concise answers; turn on Think in Chat Controls for harder problems.",
            "capabilities": {"builtin_tools": False},
            "tags": [{"name": "local"}, {"name": "private"}],
        },
        params={},
        # Public read: every signed-in user can see and use the model
        access_grants=[{"principal_type": "user", "principal_id": "*", "permission": "read"}],
        is_active=True,
    )
    existing = await Models.get_model_by_id(MODEL_ID)
    if existing:
        print("model profile already exists; edit it in Admin Panel -> Models:", existing.name)
    else:
        m = await Models.insert_new_model(form, admin_id)
        print("created model profile:", m.id, "->", m.name)

    # Defaults merged into every user's settings (users can still change their own)
    ui_defaults = {
        "showUpdateToast": False,
        "showChangelog": False,
        "copyFormatted": True,
        "stylizedPdfExport": True,
        "chatBubble": True,
        "widescreenMode": False,
    }
    con.execute("update config set value=?, updated_at=? where key='ui.default_interface_settings'",
                (json.dumps(ui_defaults), int(time.time())))
    con.commit()
    print("default interface settings:", ui_defaults)


asyncio.run(main())
