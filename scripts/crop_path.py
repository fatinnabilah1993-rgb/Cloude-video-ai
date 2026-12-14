"""Kira kotak crop 9:16 yang mengikut muka, dari public/final/face-track.json.

Koordinat dalam ruang 1080x1920 (video asal yang dikecilkan). Darab untuk resolusi lain.
"""
import json
import numpy as np

FACE_Y = 0.30  # muka diletak 30% dari atas kotak crop (ruang untuk badan & troli di bawah)


def load(path="public/final/face-track.json"):
    return json.load(open(path))


def crop_box(track, i, zoom):
    """Pulang (x0, y0, w, h) untuk frame i. Kotak sentiasa dalam sempadan video (tiada bar hitam)."""
    W, H = track["width"], track["height"]
    sm = track["smooth"]
    cx, cy, _ = sm[min(i, len(sm) - 1)]
    cw, ch = W / zoom, H / zoom
    x0 = float(np.clip(cx - cw / 2, 0, W - cw))
    y0 = float(np.clip(cy - ch * FACE_Y, 0, H - ch))
    return x0, y0, cw, ch
