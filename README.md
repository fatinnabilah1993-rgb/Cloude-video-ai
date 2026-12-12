# Cloude Video AI

Video toolchain: **Remotion** (React → video), **HyperFrames** (HTML → video),
**FFmpeg**, **Whisper** (speech-to-text) and **yt-dlp** (video download).

## Setup

```bash
npm install
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
```

FFmpeg comes from the system (`apt-get install -y ffmpeg`).

Remotion and HyperFrames use a local Chrome headless shell, `/opt/pw-browsers/chromium_headless_shell`
by default. To use another path, set `REMOTION_BROWSER_EXECUTABLE` / `HYPERFRAMES_BROWSER_PATH`.

## Test everything

```bash
npm run test:tools
```

Renders or creates a 3-second clip with each tool in `out/tests/` and prints a pass/fail summary.

| Path | What |
| --- | --- |
| `remotion/` | Remotion `HelloWorld` composition (`npm run remotion:render`) |
| `hyperframes-test/` | HyperFrames composition (GSAP is in `vendor/`, so no CDN is needed) |
| `scripts/test-tools.sh` | Toolchain test |
| `scripts/whisper_test.py` | Whisper transcription test, with an offline fallback |
