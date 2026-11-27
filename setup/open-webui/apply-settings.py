"""Apply the tuned settings to an EXISTING Open WebUI install (env vars only apply on first start).

Run inside the container, then restart it:
    docker cp apply-settings.py open-webui:/tmp/apply-settings.py
    docker exec open-webui python3 /tmp/apply-settings.py
    docker restart open-webui

Back up first:  docker exec open-webui cp /app/backend/data/webui.db /app/backend/data/webui.db.bak
"""
import json
import sqlite3
import time

DB = "/app/backend/data/webui.db"

SETTINGS = {
    "ollama.base_urls": ["http://127.0.0.1:11434"],
    "openai.enable": False,
    "webui.url": "https://stt-mylocal.tail1debba.ts.net",
    "ui.default_models": "local-agent:latest",
    "task.model.default": "local-agent:latest",
    "models.default_params": {"think": False},
    "task.model.params": {"think": False},
    "models.default_metadata": {"capabilities": {"builtin_tools": False}},
    "task.title.enable": True,
    "task.tags.enable": False,
    "task.follow_up.enable": False,
    "task.autocomplete.enable": False,
    "rag.embedding_batch_size": 32,
    "ui.default_user_role": "pending",
}

# Per-user system prompt (Settings -> General -> System Prompt) applied to every user.
SYSTEM_PROMPT = (
    "Be concise. Answer directly in as few words as needed. "
    "Use short bullet points instead of long paragraphs. "
    "Skip introductions, summaries and repetition. "
    "Give more detail only when asked."
)

c = sqlite3.connect(DB)
now = int(time.time())
for key, value in SETTINGS.items():
    n = c.execute("update config set value=?, updated_at=? where key=?", (json.dumps(value), now, key)).rowcount
    print(f"{key} = {json.dumps(value)}" + ("" if n else "   (key not found, skipped)"))

for uid, settings in c.execute("select id, settings from user").fetchall():
    data = json.loads(settings or "{}")
    data.setdefault("ui", {})["system"] = SYSTEM_PROMPT
    c.execute("update user set settings=?, updated_at=? where id=?", (json.dumps(data), now, uid))
    print(f"system prompt set for user {uid}")

c.commit()
print("Done. Restart the container: docker restart open-webui")
