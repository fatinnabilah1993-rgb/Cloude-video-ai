"""Crop 9:16 yang ikut muka subjek + tajamkan.
Guna: .venv/bin/python scripts/track_crop.py public/lift/base_native.mp4 public/lift/captions.json public/lift/base.mp4
- Kesan muka setiap frame (OpenCV Haar cascade)
- Lancarkan pergerakan kamera (Gaussian) dalam setiap segmen, supaya tiada gegar
- Zum selang-seli setiap segmen (punch-in), muka diletak ~30% dari atas
- Besarkan ke 1080x1920 (Lanczos) dan tajamkan (unsharp)
"""
import json, subprocess, sys
import cv2, numpy as np

src, capj, out = sys.argv[1:4]
cap_data = json.load(open(capj))
seg_starts = cap_data["segStarts"]
FPS, OW, OH = 30, 1080, 1920
ZOOMS = [1.32, 1.5]  # selang-seli setiap segmen
FACE_Y = 0.30        # kedudukan muka dari atas (nisbah)

det = cv2.CascadeClassifier(cv2.data.haarcascades + "haarcascade_frontalface_default.xml")
cap = cv2.VideoCapture(src)
W, H = int(cap.get(3)), int(cap.get(4))
cx, cy, ok = [], [], []
while True:
    r, f = cap.read()
    if not r:
        break
    g = cv2.cvtColor(f, cv2.COLOR_BGR2GRAY)
    faces = det.detectMultiScale(g, 1.1, 5, minSize=(50, 50))
    if len(faces):
        x, y, w, h = max(faces, key=lambda b: b[2] * b[3])
        cx.append(x + w / 2); cy.append(y + h / 2); ok.append(True)
    else:
        cx.append(np.nan); cy.append(np.nan); ok.append(False)
cap.release()
N = len(cx)
cx, cy, ok = np.array(cx), np.array(cy), np.array(ok)
print(f"frame {N}, muka dikesan {ok.mean()*100:.0f}%")

seg_idx = np.zeros(N, int)
for i, s in enumerate(seg_starts):
    seg_idx[int(round(s * FPS)):] = i


def smooth(v, sigma):
    out = np.empty_like(v)
    for s in np.unique(seg_idx):
        m = seg_idx == s
        seg = v[m].copy()
        good = ~np.isnan(seg)
        if good.sum() == 0:
            seg[:] = np.nanmedian(v)
        else:
            idx = np.arange(len(seg))
            seg = np.interp(idx, idx[good], seg[good])
            # buang lonjakan (salah kesan) dengan median, kemudian Gaussian
            k = 7
            pad = np.pad(seg, k, mode="edge")
            seg = np.array([np.median(pad[i:i + 2 * k + 1]) for i in range(len(seg))])
            r = int(3 * sigma)
            kern = np.exp(-0.5 * (np.arange(-r, r + 1) / sigma) ** 2); kern /= kern.sum()
            seg = np.convolve(np.pad(seg, r, mode="edge"), kern, mode="valid")
        out[m] = seg
    return out


sx, sy = smooth(cx, 14), smooth(cy, 18)
crops = []
for i in range(N):
    z = ZOOMS[seg_idx[i] % 2]
    cw, ch = W / z, H / z
    x0 = np.clip(sx[i] - cw / 2, 0, W - cw)
    y0 = np.clip(sy[i] - ch * FACE_Y, 0, H - ch)
    crops.append((x0, y0, cw, ch))
json.dump({"crops": [[round(v, 1) for v in c] for c in crops]}, open(out.replace(".mp4", "-crop.json"), "w"))

ff = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{OW}x{OH}",
                       "-r", str(FPS), "-i", "-", "-i", src, "-map", "0:v", "-map", "1:a",
                       "-vf", "unsharp=5:5:1.1:5:5:0,unsharp=3:3:0.4:3:3:0", "-c:v", "libx264", "-crf", "15",
                       "-preset", "fast", "-threads", "2", "-pix_fmt", "yuv420p", "-c:a", "copy", out],
                      stdin=subprocess.PIPE)
cap = cv2.VideoCapture(src)
for i in range(N):
    r, f = cap.read()
    x0, y0, cw, ch = crops[i]
    # crop sub-piksel dengan warpAffine supaya gerakan licin
    M = np.float32([[OW / cw, 0, -x0 * OW / cw], [0, OH / ch, -y0 * OH / ch]])
    o = cv2.warpAffine(f, M, (OW, OH), flags=cv2.INTER_LANCZOS4, borderMode=cv2.BORDER_REPLICATE)
    ff.stdin.write(o.tobytes())
ff.stdin.close(); ff.wait()
print("siap", out)
