#!/bin/sh
# Delete ComfyUI output images older than KEEP_DAYS.
# Safe: Open WebUI stores its own copy of every generated image in its Docker volume,
# so chats keep their pictures. Runs daily from root's crontab.
KEEP_DAYS=7
OUT=/opt/comfyui/output

[ -d "$OUT" ] || exit 0
count=$(find "$OUT" -maxdepth 1 -type f \( -name '*.png' -o -name '*.jpg' -o -name '*.webp' \) -mtime +"$KEEP_DAYS" | wc -l)
find "$OUT" -maxdepth 1 -type f \( -name '*.png' -o -name '*.jpg' -o -name '*.webp' \) -mtime +"$KEEP_DAYS" -delete
logger -t comfyui-cleanup "removed $count image(s) older than $KEEP_DAYS days from $OUT"
