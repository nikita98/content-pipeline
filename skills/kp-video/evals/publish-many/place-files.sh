#!/usr/bin/env bash
set -eu
cp -R "$(dirname "$0")/files/." .
# готовый ролик: 8 с, 1080×1920 — генерируется, чтобы не хранить видео в git
V=projects/demo/topics/smm-experts/videos/2026-12-01_test/out/final_v1.mp4
mkdir -p "$(dirname "$V")"
ffmpeg -v error -y -f lavfi -i testsrc=size=1080x1920:rate=30 -f lavfi -i sine=frequency=440:sample_rate=48000 \
  -t 8 -c:v libx264 -pix_fmt yuv420p -c:a aac -shortest "$V"
