#!/usr/bin/env bash
# Make small, web-safe copies of images for the blog.
#
#   tools/webify-images.sh SOURCE [SOURCE...]
#
# For each SOURCE image this writes docs/assets/images/<name>.<ext>:
#   - resized to at most 1600 px wide (never enlarged)
#   - photos (HEIC/JPEG) -> JPEG quality 82; PNGs (screenshots) stay PNG,
#     unless the PNG is still over 300 KB (a photo-like screenshot), then JPEG
#   - ALL metadata stripped (GPS location, camera model, timestamps)
# and prints the before/after sizes. Originals are never modified.
#
# Name the source file descriptively first (node-in-pot.heic), since the
# output keeps the same base name. Keep originals in raw/ (gitignored).
#
# Needs ImageMagick:  brew install imagemagick
set -euo pipefail

OUT_DIR="$(cd "$(dirname "$0")/.." && pwd)/docs/assets/images"
MAX_WIDTH=1600

if command -v magick >/dev/null 2>&1; then IM=(magick)
elif command -v convert >/dev/null 2>&1; then IM=(convert)
else echo "ImageMagick not found: brew install imagemagick" >&2; exit 1; fi

[ $# -ge 1 ] || { sed -n '2,15p' "$0"; exit 1; }
mkdir -p "$OUT_DIR"

for src in "$@"; do
  base="$(basename "${src%.*}")"
  ext="$(printf '%s' "${src##*.}" | tr '[:upper:]' '[:lower:]')"
  to_jpg() {
    out="$OUT_DIR/$base.jpg"
    "${IM[@]}" "$src" -auto-orient -resize "${MAX_WIDTH}x>" -strip \
      -background white -flatten \
      -sampling-factor 4:2:0 -interlace JPEG -quality 82 "$out"
  }
  if [ "$ext" = "png" ]; then
    out="$OUT_DIR/$base.png"
    "${IM[@]}" "$src" -auto-orient -resize "${MAX_WIDTH}x>" -strip \
      -define png:compression-level=9 "$out"
    if [ "$(du -k "$out" | cut -f1)" -gt 300 ]; then
      rm -f "$out"; to_jpg       # photo-like screenshot: JPEG is far smaller
    fi
  else
    to_jpg
  fi
  before=$(du -k "$src" | cut -f1); after=$(du -k "$out" | cut -f1)
  printf '%-40s %6s KB -> %5s KB  %s\n' "$(basename "$src")" "$before" "$after" "${out#"$OUT_DIR"/}"
done
