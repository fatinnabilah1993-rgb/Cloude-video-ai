"""Kesan muka setiap frame dengan MediaPipe Face Detection, kemudian licinkan pergerakan.

Guna:
  .venv/bin/python scripts/face_track.py input/IMG_5145.MOV public/final/face-track.json

- FFmpeg menyahkod video (putaran telefon dibetulkan automatik) ke 1080x1920.
- MediaPipe dijalankan pada kawasan sekitar muka terakhir (lebih tepat untuk muka kecil),
  dan pada seluruh frame kalau muka hilang.
- Lonjakan salah kesan dibuang (median), frame tanpa muka kekal di kedudukan terakhir,
  kemudian dilicinkan dengan penapis Kalman (ke depan + ke belakang, RTS) supaya
  kamera bergerak perlahan dan tidak bergegar.
"""
import json, subprocess, sys
import numpy as np
import mediapipe as mp
from mediapipe.tasks.python import vision, BaseOptions

src, out = sys.argv[1:3]
W, H = 1080, 1920
MODEL = "models/blaze_face_short_range.tflite"

info = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
                       "stream=r_frame_rate", "-of", "csv=p=0", src], capture_output=True, text=True).stdout.strip().strip(",").split("\n")[0].strip(",")
num, den = map(int, info.split("/"))
fps = num / den

det = vision.FaceDetector.create_from_options(vision.FaceDetectorOptions(
    base_options=BaseOptions(model_asset_path=MODEL), min_detection_confidence=0.5))


def detect(img, x0, y0):
    """Kesan muka dalam img (sebahagian frame bermula di x0,y0). Pulang (cx, cy, w, skor) atau None."""
    res = det.detect(mp.Image(image_format=mp.ImageFormat.SRGB, data=np.ascontiguousarray(img)))
    if not res.detections:
        return None
    d = max(res.detections, key=lambda d: d.categories[0].score * d.bounding_box.width)
    b = d.bounding_box
    return (x0 + b.origin_x + b.width / 2, y0 + b.origin_y + b.height / 2, b.width, d.categories[0].score)


ff = subprocess.Popen(["ffmpeg", "-v", "error", "-i", src, "-map", "0:v:0", "-vf", f"scale={W}:{H}",
                       "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE)
cx, cy, fw = [], [], []
last = None
n = 0
while True:
    buf = ff.stdout.read(W * H * 3)
    if len(buf) < W * H * 3:
        break
    f = np.frombuffer(buf, np.uint8).reshape(H, W, 3)
    hit = None
    if last is not None:  # cari dulu sekitar muka terakhir
        s = int(max(360, last[2] * 6))
        x0 = int(np.clip(last[0] - s / 2, 0, W - s)); y0 = int(np.clip(last[1] - s / 2, 0, H - s))
        hit = detect(f[y0:y0 + s, x0:x0 + s], x0, y0)
    if hit is None:  # cari di bahagian atas frame (jubin bertindih), kemudian seluruh frame
        for (x0, y0, s) in [(0, 0, 720), (360, 0, 720), (0, 480, 720), (360, 480, 720), (0, 0, 1080)]:
            hit = detect(f[y0:y0 + s, x0:x0 + s], x0, y0)
            if hit:
                break
    if hit:
        last = hit
        cx.append(hit[0]); cy.append(hit[1]); fw.append(hit[2])
    else:
        cx.append(np.nan); cy.append(np.nan); fw.append(np.nan)
    n += 1
ff.wait()
cx, cy, fw = map(np.array, (cx, cy, fw))
ok = ~np.isnan(cx)
print(f"frame {n}, muka dikesan {ok.mean() * 100:.1f}%")


def clean(v, k=7):
    """Buang lonjakan (median bergerak) dan isi frame tanpa muka dengan kedudukan terakhir."""
    v = v.copy()
    good = ~np.isnan(v)
    if not good.any():
        return np.full_like(v, np.nan)
    first = np.argmax(good)
    v[:first] = v[first]
    for i in range(1, len(v)):  # kekal di kedudukan terakhir
        if np.isnan(v[i]):
            v[i] = v[i - 1]
    pad = np.pad(v, k, mode="edge")
    return np.array([np.median(pad[i:i + 2 * k + 1]) for i in range(len(v))])


def kalman_rts(z, q, r):
    """Penapis Kalman halaju malar + pelicin RTS. q kecil = kamera lebih tenang."""
    F = np.array([[1, 1], [0, 1]], float); Hm = np.array([[1, 0]], float)
    Q = q * np.array([[1 / 4, 1 / 2], [1 / 2, 1]]); R = np.array([[r]])
    x = np.array([z[0], 0.0]); P = np.eye(2) * 100
    xs, Ps, xp_s, Pp_s = [], [], [], []
    for zi in z:
        xp = F @ x; Pp = F @ P @ F.T + Q
        K = Pp @ Hm.T @ np.linalg.inv(Hm @ Pp @ Hm.T + R)
        x = xp + (K @ (np.array([zi]) - Hm @ xp)); P = (np.eye(2) - K @ Hm) @ Pp
        xs.append(x); Ps.append(P); xp_s.append(xp); Pp_s.append(Pp)
    xs = np.array(xs)
    for i in range(len(z) - 2, -1, -1):
        C = Ps[i] @ F.T @ np.linalg.inv(Pp_s[i + 1])
        xs[i] = xs[i] + C @ (xs[i + 1] - xp_s[i + 1])
    return xs[:, 0]


sx = kalman_rts(clean(cx), q=0.02, r=400.0)
sy = kalman_rts(clean(cy), q=0.02, r=400.0)
sw = kalman_rts(clean(fw), q=0.002, r=100.0)
json.dump({"fps": fps, "width": W, "height": H, "detected": ok.mean(),
           "raw": [[None if np.isnan(a) else round(a, 1), None if np.isnan(b) else round(b, 1)] for a, b in zip(cx, cy)],
           "smooth": [[round(a, 2), round(b, 2), round(c, 2)] for a, b, c in zip(sx, sy, sw)]},
          open(out, "w"))
print("siap", out)
