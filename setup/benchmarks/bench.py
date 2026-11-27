#!/usr/bin/env python3
"""Benchmark an Ollama model: prompt/generation speed and tool calling.

Usage:
    OLLAMA_URL=http://<vm-ip>:11434 python3 bench.py local-agent
    OLLAMA_URL=http://<vm-ip>:11434 python3 bench.py local-agent --threads 8 9 10

Uses the same settings Open WebUI sends (thinking off). A unique prefix on each
prompt defeats Ollama's prompt cache so prompt speed is measured honestly.
Each --threads value reloads the model once (~30 s) before measuring.
"""
import argparse, json, os, time, urllib.request, uuid

HOST = os.environ.get("OLLAMA_URL", "http://localhost:11434")

TOOLS = [
    {"type": "function", "function": {
        "name": "get_disk_usage", "description": "Get disk usage for a mount point on a host",
        "parameters": {"type": "object", "properties": {
            "host": {"type": "string"}, "mount": {"type": "string"}}, "required": ["host", "mount"]}}},
    {"type": "function", "function": {
        "name": "restart_service", "description": "Restart a systemd service on a host",
        "parameters": {"type": "object", "properties": {
            "host": {"type": "string"}, "service": {"type": "string"}}, "required": ["host", "service"]}}},
]
TOOL_CASES = [
    ("How full is the root filesystem on vm1?", "get_disk_usage", {"host": "vm1", "mount": "/"}),
    ("nginx is hung on web02, please restart it.", "restart_service", {"host": "web02", "service": "nginx"}),
    ("What is 2+2? Answer directly.", None, None),
]


def chat(model, messages, options=None, tools=None):
    body = {"model": model, "messages": messages, "stream": False, "think": False, "options": options or {}}
    if tools:
        body["tools"] = tools
    req = urllib.request.Request(f"{HOST}/api/chat", data=json.dumps(body).encode(),
                                 headers={"Content-Type": "application/json"})
    t = time.time()
    with urllib.request.urlopen(req, timeout=900) as r:
        res = json.load(r)
    res["_wall"] = time.time() - t
    return res


def rate(n, ns):
    return n / (ns / 1e9) if ns else 0.0


def speed(model, options, runs=2):
    chat(model, [{"role": "user", "content": "Say OK."}], options)  # load / warm-up
    pp, tg = [], []
    for _ in range(runs):
        prompt = (f"Request {uuid.uuid4().hex}. Log: " + "nginx 200 GET /api/health 3ms; " * 40 +
                  "\n\nIn about 120 words, explain how Linux load average differs from CPU utilization.")
        r = chat(model, [{"role": "user", "content": prompt}], {**options, "num_predict": 120})
        pp.append(rate(r["prompt_eval_count"], r["prompt_eval_duration"]))
        tg.append(rate(r["eval_count"], r["eval_duration"]))
    return sum(pp) / runs, sum(tg) / runs


def tool_calls(model):
    ok = 0
    for prompt, want, args in TOOL_CASES:
        r = chat(model, [{"role": "user", "content": prompt}], tools=TOOLS)
        calls = r["message"].get("tool_calls") or []
        if want is None:
            good = not calls
        else:
            good = bool(calls) and calls[0]["function"]["name"] == want and all(
                str(calls[0]["function"]["arguments"].get(k, "")) == v for k, v in args.items())
        ok += good
        print(f"  tool {'PASS' if good else 'FAIL'} ({r['_wall']:.1f}s): {prompt}")
    return ok


ap = argparse.ArgumentParser()
ap.add_argument("model")
ap.add_argument("--threads", type=int, nargs="*", help="num_thread values to compare")
a = ap.parse_args()

print(f"Ollama: {HOST}  model: {a.model}")
for t in (a.threads or [None]):
    opts = {"num_thread": t} if t else {}
    pp, tg = speed(a.model, opts)
    print(f"  threads={t or 'model default'}: generation {tg:.2f} tok/s | prompt {pp:.1f} tok/s")
print(f"  tool calling: {tool_calls(a.model)}/{len(TOOL_CASES)} correct")
