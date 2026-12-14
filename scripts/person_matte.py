"""Asingkan subjek (orang) dari latar dengan MediaPipe Image Segmenter, untuk kesan "teks di belakang kepala".

Guna: .venv/bin/python scripts/person_matte.py public/final/base.mp4 public/final/person.webm
Output: video VP9 lutsinar (alpha) — hanya orang kelihatan, latar lutsinar.
Remotion meletak tajuk di antara video penuh dan lapisan ini, jadi kepala subjek menutup tajuk.
"""
import subprocess, sys
import cv2, numpy as np
import mediapipe as mp
from mediapipe.tasks.python import vision, BaseOptions

src, out = sys.argv[1:3]
W, H = 1080, 1920
seg = vision.ImageSegmenter.create_from_options(vision.ImageSegmenterOptions(
    base_options=BaseOptions(model_asset_path="models/selfie_multiclass_256x256.tflite"),
    running_mode=vision.RunningMode.VIDEO, output_confidence_masks=True))

dec = subprocess.Popen(["ffmpeg", "-v", "error", "-i", src, "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
                       stdout=subprocess.PIPE)
enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgba", "-s", f"{W}x{H}",
                        "-r", "30", "-i", "-", "-c:v", "libvpx-vp9", "-pix_fmt", "yuva420p", "-b:v", "0",
                        "-crf", "32", "-deadline", "realtime", "-cpu-used", "8", "-row-mt", "1",
                        "-auto-alt-ref", "0", out], stdin=subprocess.PIPE)
prev = None
i = 0
while True:
    buf = dec.stdout.read(W * H * 3)
    if len(buf) < W * H * 3:
        break
    f = np.frombuffer(buf, np.uint8).reshape(H, W, 3)
    # segmentasi pada saiz kecil (lebih laju), kemudian besarkan
    small = cv2.resize(f, (540, 960), interpolation=cv2.INTER_AREA)
    res = seg.segment_for_video(mp.Image(image_format=mp.ImageFormat.SRGB, data=small), int(i * 1000 / 30))
    m = 1.0 - res.confidence_masks[0].numpy_view()  # 0 = latar
    m = cv2.resize(m, (W, H), interpolation=cv2.INTER_LINEAR)
    if prev is not None:  # licin antara frame supaya tepi tak berkelip
        m = 0.6 * m + 0.4 * prev
    prev = m
    a = np.clip((m - 0.35) / 0.3, 0, 1)
    a = cv2.GaussianBlur(a, (0, 0), 2.0)
    rgba = np.dstack([f, (a * 255).astype(np.uint8)])
    enc.stdin.write(rgba.tobytes())
    i += 1
enc.stdin.close(); enc.wait(); dec.wait()
print("siap", out, i, "frame")
