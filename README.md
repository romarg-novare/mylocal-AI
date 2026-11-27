# myopenweb-ui

**MyLocal AI**: my self-hosted AI agent, Open WebUI + Ollama on a CPU-only VM, published over HTTPS.

- **Chat:** https://stt-mylocal.tail1debba.ts.net (sign-in required; public sign-up disabled)
- **Landing page:** https://romarg-novare.github.io/myopenweb-ui/
- **Full setup, rebuild steps, benchmarks and troubleshooting:** [`setup/README.md`](setup/README.md)

| Path | What |
|---|---|
| `index.html` | GitHub Pages landing page with the chat link |
| `setup/ollama/` | Ollama service tuning and the `local-agent` Modelfile |
| `setup/open-webui/` | Env file template, `docker run` script, settings script |
| `setup/tailscale/` | Tailscale Funnel install and public HTTPS steps |
| `setup/benchmarks/` | Speed and tool-calling benchmark |

Stack: Open WebUI v0.13.5 · Ollama 0.40.18 · `local-agent` (qwen3.5:35b-a3b) · Tailscale Funnel.

GitHub Pages publishes from `main`, folder `/ (root)`.
