#!/usr/bin/env bash
set -eu
cp -R "$(dirname "$0")/files/." .
# своя запись: 12 с, 1080×1920, 30 к/с, звук — тон вместо голоса; генерируется, чтобы не хранить видео в git
V=projects/demo/topics/smm-experts/videos/2026-12-10_stories
ffmpeg -v error -y -f lavfi -i testsrc2=size=1080x1920:rate=30 -f lavfi -i "sine=frequency=220:sample_rate=48000" \
  -t 12 -c:v libx264 -pix_fmt yuv420p -c:a aac -b:a 192k -movflags +faststart -shortest "$V/self/take_v1.mp4"
ffmpeg -v error -y -i "$V/self/take_v1.mp4" -vn -ac 1 -ar 48000 -c:a pcm_s16le "$V/audio/voice.wav"
