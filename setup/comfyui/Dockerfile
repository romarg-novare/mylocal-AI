# ComfyUI (CPU-only) for MyLocal AI image generation
FROM python:3.12-slim

ARG COMFYUI_VERSION=v0.45.0

RUN apt-get update \
 && apt-get install -y --no-install-recommends git libgl1 libglib2.0-0 \
 && rm -rf /var/lib/apt/lists/*

RUN useradd -m -u 1000 comfy
WORKDIR /app
RUN git clone --depth 1 --branch ${COMFYUI_VERSION} https://github.com/Comfy-Org/ComfyUI.git /app \
 && pip install --no-cache-dir torch torchvision torchaudio --index-url https://download.pytorch.org/whl/cpu \
 && pip install --no-cache-dir -r requirements.txt \
 && chown -R comfy:comfy /app

USER comfy
# Leave one core free for the OS / Open WebUI (same reasoning as Ollama's num_thread 9)
ENV OMP_NUM_THREADS=9 MKL_NUM_THREADS=9

EXPOSE 8188
CMD ["python", "main.py", "--cpu", "--listen", "127.0.0.1", "--port", "8188", "--disable-auto-launch"]
