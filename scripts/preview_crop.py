"""Buat output/preview_crop.mp4: video asal penuh dengan kotak crop dilukis, untuk semak face tracking.

Guna: .venv/bin/python scripts/preview_crop.py input/IMG_5145.MOV output/preview_crop.mp4
- Kotak pink   = kawasan yang akan jadi video akhir (zum 1.5x)
- Kotak putih nipis = punch-in (zum 1.75x)
- Titik hijau  = muka yang dikesan MediaPipe pada frame itu
- Titik pink   = kedudukan kamera selepas dilicinkan (Kalman)
"""
import subprocess, sys
import cv2, numpy as np
sys.path.insert(0, "scripts")
from crop_path import load, crop_box

src, out = sys.argv[1:3]
tr = load()
PW, PH = 540, 960
k = PW / tr["width"]
fps = tr["fps"]
dec = subprocess.Popen(["ffmpeg", "-v", "error", "-i", src, "-map", "0:v:0", "-vf", f"scale={PW}:{PH}",
                        "-f", "rawvideo", "-pix_fmt", "bgr24", "-"], stdout=subprocess.PIPE)
enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{PW}x{PH}",
                        "-r", f"{fps}", "-i", "-", "-i", src, "-map", "0:v", "-map", "1:a:0", "-shortest",
                        "-c:v", "libx264", "-crf", "28", "-preset", "medium", "-pix_fmt", "yuv420p",
                        "-c:a", "aac", "-b:a", "96k", "-movflags", "+faststart", out], stdin=subprocess.PIPE)
PINK, WHITE, GREEN = (200, 140, 246), (255, 255, 255), (80, 220, 80)
i = 0
while True:
    buf = dec.stdout.read(PW * PH * 3)
    if len(buf) < PW * PH * 3:
        break
    f = np.frombuffer(buf, np.uint8).reshape(PH, PW, 3).copy()
    shade = f.copy()
    x0, y0, w, h = [v * k for v in crop_box(tr, i, 1.5)]
    # gelapkan kawasan luar crop supaya mudah nampak apa yang dibuang
    mask = np.ones((PH, PW), bool); mask[int(y0):int(y0 + h), int(x0):int(x0 + w)] = False
    shade[mask] = (shade[mask] * 0.45).astype(np.uint8)
    f = shade
    cv2.rectangle(f, (int(x0), int(y0)), (int(x0 + w), int(y0 + h)), PINK, 3)
    a0, b0, w2, h2 = [v * k for v in crop_box(tr, i, 1.75)]
    cv2.rectangle(f, (int(a0), int(b0)), (int(a0 + w2), int(b0 + h2)), WHITE, 1)
    raw = tr["raw"][i] if i < len(tr["raw"]) else [None, None]
    if raw[0] is not None:
        cv2.circle(f, (int(raw[0] * k), int(raw[1] * k)), 5, GREEN, -1)
    else:
        cv2.putText(f, "muka tidak dikesan - kekal", (14, PH - 20), cv2.FONT_HERSHEY_SIMPLEX, 0.6, WHITE, 2)
    sx, sy, _ = tr["smooth"][min(i, len(tr["smooth"]) - 1)]
    cv2.circle(f, (int(sx * k), int(sy * k)), 7, PINK, 2)
    cv2.putText(f, f"{i / fps:5.1f}s", (14, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.8, WHITE, 2)
    enc.stdin.write(f.tobytes())
    i += 1
enc.stdin.close(); enc.wait(); dec.wait()
print("siap", out, i, "frame")
