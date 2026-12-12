#!/usr/bin/env bash
# Smoke-test the video toolchain: FFmpeg, Remotion, HyperFrames, yt-dlp, Whisper.
# Usage: npm run test:tools   (or: bash scripts/test-tools.sh)
set -u
cd "$(dirname "$0")/.."
OUT=out/tests
mkdir -p "$OUT"
VENV=.venv/bin
export HYPERFRAMES_NO_TELEMETRY=1
export HYPERFRAMES_BROWSER_PATH="${HYPERFRAMES_BROWSER_PATH:-/opt/pw-browsers/chromium_headless_shell}"
declare -A RESULT

probe() { ffprobe -v error -show_entries format=duration:stream=codec_name,width,height -of compact "$1"; }

echo "=== 1. FFmpeg ==="
ffmpeg -hide_banner -version | head -1
if ffmpeg -hide_banner -loglevel error -y \
     -f lavfi -i testsrc2=size=640x360:rate=30:duration=3 \
     -f lavfi -i sine=frequency=440:duration=3 \
     -vf "drawtext=text='FFmpeg works':fontsize=40:fontcolor=white:x=(w-tw)/2:y=h-60" \
     -c:v libx264 -pix_fmt yuv420p -c:a aac -shortest "$OUT/ffmpeg-test.mp4" \
   && probe "$OUT/ffmpeg-test.mp4"; then RESULT[ffmpeg]=PASS; else RESULT[ffmpeg]=FAIL; fi

echo "=== 2. Remotion ==="
npx remotion --version 2>/dev/null | tail -1
if npx remotion render remotion/index.ts HelloWorld "$OUT/remotion-test.mp4" --log=error \
   && probe "$OUT/remotion-test.mp4"; then RESULT[remotion]=PASS; else RESULT[remotion]=FAIL; fi

echo "=== 3. HyperFrames ==="
npx hyperframes --version
if npx hyperframes lint hyperframes-test >/dev/null \
   && npx hyperframes render hyperframes-test -o "$OUT/hyperframes-test.mp4" --quality draft --quiet \
   && probe "$OUT/hyperframes-test.mp4"; then RESULT[hyperframes]=PASS; else RESULT[hyperframes]=FAIL; fi

echo "=== 4. yt-dlp ==="
"$VENV/yt-dlp" --version
# Serve the FFmpeg clip locally and download it with yt-dlp's generic extractor.
PORT=8765
python3 -m http.server "$PORT" --bind 127.0.0.1 --directory "$OUT" >/dev/null 2>&1 &
SRV=$!; sleep 1
rm -f "$OUT/ytdlp-download.mp4"
if "$VENV/yt-dlp" --no-progress -o "$OUT/ytdlp-download.%(ext)s" "http://127.0.0.1:$PORT/ffmpeg-test.mp4" \
   && cmp -s "$OUT/ffmpeg-test.mp4" "$OUT/ytdlp-download.mp4"; then RESULT[yt-dlp]=PASS; else RESULT[yt-dlp]=FAIL; fi
kill "$SRV" 2>/dev/null
# Online check against YouTube (needs www.youtube.com on the network allowlist).
if "$VENV/yt-dlp" --simulate --print title "https://www.youtube.com/watch?v=jNQXAC9IVRw" 2>"$OUT/ytdlp-youtube.err"; then
  RESULT[yt-dlp-youtube]=PASS
else
  RESULT[yt-dlp-youtube]="FAIL ($(tail -1 "$OUT/ytdlp-youtube.err" | cut -c1-90))"
fi

echo "=== 5. Whisper ==="
# Speech clip synthesised with FFmpeg's flite filter.
ffmpeg -hide_banner -loglevel error -y -f lavfi \
  -i "flite=text='Hello. This is a test of the video toolkit.':voice=slt" -ar 16000 -ac 1 "$OUT/speech.wav"
"$VENV/python" -I scripts/whisper_test.py "$OUT/speech.wav" tiny.en
case $? in 0) RESULT[whisper]=PASS;; 2) RESULT[whisper]="SMOKE-PASS (model weights not downloadable)";; *) RESULT[whisper]=FAIL;; esac

echo; echo "=== Summary ==="
for k in ffmpeg remotion hyperframes yt-dlp yt-dlp-youtube whisper; do printf '  %-15s %s\n' "$k" "${RESULT[$k]}"; done
