"""Langkah 4a: potong video 4K, crop ikut muka, laras warna, bersihkan suara, bina caption.

Guna: .venv/bin/python scripts/final_cut.py
Input : input/IMG_5145.MOV, public/final/face-track.json, public/final/transkrip-whisper.json
Output: public/final/base.mp4, broll-tray.mp4, captions.json, brightness.json

- FFmpeg menyahkod sumber 4K (2160x3840). Kotak crop ikut muka (scripts/crop_path.py) dipotong
  terus dari 4K dan dikecilkan ke 1080x1920 (INTER_AREA), jadi video akhir 1080p sebenar.
- Zum selang-seli setiap potongan (punch-in) seperti video inspirasi.
- Suara: highpass + buang hingar (afftdn) + loudnorm -14 LUFS.
"""
import json, os, subprocess, sys
import cv2, numpy as np
sys.path.insert(0, "scripts")
from crop_path import load, crop_box

SRC = "input/IMG_5145.MOV"
OUT = "public/final"
SW, SH = 2160, 3840          # resolusi sumber selepas putaran
OW, OH = 1080, 1920
# warna: lebih cerah & warm (permintaan Fatin, v2)
GRADE = ("eq=contrast=1.06:brightness=0.06:saturation=1.12:gamma=1.12,"
         "colorbalance=rs=0.06:gs=0.02:bs=-0.05:rm=0.07:gm=0.02:bm=-0.06:rh=0.03:bh=-0.04,"
         "curves=all='0/0.02 0.5/0.6 1/1'")
ZOOMS = [1.45, 1.75]

# (mula, tamat) saat dalam video asal — bahagian senyap & ayat berulang dibuang
SEGMENTS = [
    (0.00, 5.85),    # 0 hook: penuh tray, satu customer
    (10.20, 12.20),  # 1 apa treatment customer ni buat?
    (15.58, 21.95),  # 2 masalah: sagging, temple cengkung
    (21.97, 27.50),  # 3 01 thread lift
    (27.75, 31.90),  # 4 benang PCL
    (37.80, 41.05),  # 5 02 temple filler
    (55.50, 60.75),  # 6 filler
    (62.65, 65.20),  # 7 03 botox
    (67.65, 71.25),  # 8 2 botox forehead
    (74.25, 78.70),  # 9 04 jaw tox
    (79.30, 82.35),  # 10 05 fat burner
    (83.00, 85.90),  # 11 muka lebih kecil
    (88.75, 94.55),  # 12 CTA: cari BFF
]
BROLL = (95.95, 97.70)  # close-up tray (kamera dialih ke troli)

FIX = {"thread": "tray", "cengkong": "cengkung", "masa": "masseter", "tox": "tox", "pcl": "PCL", "bff": "BFF"}


def run(cmd):
    subprocess.run(cmd, check=True)


def words_from(tr):
    ws = []
    for s in tr["segments"]:
        for w in s["words"]:
            t = w["word"].strip()
            if t.startswith("-") and ws:  # "ramai -ramai" -> "ramai-ramai"
                ws[-1]["w"] += t; ws[-1]["e"] = w["end"]; continue
            ws.append({"w": t, "s": w["start"], "e": w["end"]})
    out = []
    for w in ws:
        core = w["w"].strip(".,?!").lower()
        punct = w["w"][len(w["w"].rstrip(".,?!")):]
        new = FIX.get(core, w["w"].strip(".,?!"))
        if core == "thread" and w["s"] > 5:  # hanya "penuh thread" (tray) di awal
            new = "thread"
        if core == "masa" and w["s"] < 77:
            new = "masa"
        if core == "tox" and 78 < w["s"] < 79:  # "masa tox" -> "masseter"
            continue
        out.append({**w, "w": new + punct})
    return out


def render_segment(tr, idx, a, b, zoom, path):
    fps = tr["fps"]
    n = round((b - a) * 30)
    f0 = round(a * fps)
    dec = subprocess.Popen(["ffmpeg", "-v", "error", "-ss", f"{a:.3f}", "-i", SRC, "-map", "0:v:0",
                            "-f", "rawvideo", "-pix_fmt", "bgr24", "-"], stdout=subprocess.PIPE)
    enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgr24",
                            "-s", f"{OW}x{OH}", "-r", "30000/1001", "-i", "-",
                            "-ss", f"{a:.3f}", "-t", f"{n / 30:.3f}", "-i", f"{OUT}/voice.wav",
                            "-map", "0:v", "-map", "1:a",
                            "-vf", f"{GRADE},fps=30,setsar=1", "-frames:v", str(n),
                            "-af", f"afade=t=in:d=0.03,afade=t=out:st={n / 30 - 0.04:.3f}:d=0.04",
                            "-c:v", "libx264", "-crf", "14", "-preset", "fast", "-pix_fmt", "yuv420p",
                            "-c:a", "pcm_s16le", path], stdin=subprocess.PIPE)
    s = SW / tr["width"]
    for k in range(n + 2):
        buf = dec.stdout.read(SW * SH * 3)
        if len(buf) < SW * SH * 3:
            break
        f = np.frombuffer(buf, np.uint8).reshape(SH, SW, 3)
        x0, y0, cw, ch = [v * s for v in crop_box(tr, f0 + k, zoom)]
        x0, y0 = int(round(x0)), int(round(y0))
        cw, ch = int(round(cw)), int(round(ch))
        o = cv2.resize(f[y0:y0 + ch, x0:x0 + cw], (OW, OH), interpolation=cv2.INTER_AREA)
        try:
            enc.stdin.write(o.tobytes())
        except BrokenPipeError:
            break
    dec.stdout.close(); dec.kill()
    enc.stdin.close(); enc.wait()


def main():
    os.makedirs(OUT, exist_ok=True)
    tr = load()
    words = words_from(json.load(open(f"{OUT}/transkrip-whisper.json")))
    # suara bersih untuk seluruh video
    run(["ffmpeg", "-v", "error", "-y", "-i", SRC, "-map", "0:a:0", "-ac", "1", "-ar", "48000",
         "-af", "highpass=f=80,lowpass=f=12000,afftdn=nf=-28:tn=1,acompressor=threshold=-20dB:ratio=2.5:attack=8:release=120",
         f"{OUT}/voice.wav"])
    lst, caps, seg_starts, t = [], [], [], 0.0
    for i, (a, b) in enumerate(SEGMENTS):
        d = round((b - a) * 30) / 30
        b = a + d
        p = f"{OUT}/seg{i:02d}.mov"
        print(f"segmen {i}: {a:.2f}-{b:.2f} zum {ZOOMS[i % 2]}", flush=True)
        render_segment(tr, i, a, b, ZOOMS[i % 2], p)
        lst.append(f"file 'seg{i:02d}.mov'")
        for w in words:
            mid = (w["s"] + w["e"]) / 2
            if a <= mid < b:
                caps.append({"w": w["w"], "s": round(max(w["s"], a) - a + t, 3),
                             "e": round(min(w["e"], b) - a + t, 3), "seg": i})
        seg_starts.append(round(t, 3))
        t += d
    open(f"{OUT}/list.txt", "w").write("\n".join(lst) + "\n")
    run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", f"{OUT}/list.txt",
         "-c:v", "copy", "-af", "loudnorm=I=-14:TP=-1.5:LRA=9,aresample=48000",
         "-c:a", "aac", "-b:a", "192k", f"{OUT}/base.mp4"])
    for f in os.listdir(OUT):
        if f.startswith("seg") and f.endswith(".mov"):
            os.remove(f"{OUT}/{f}")
    # B-roll close-up troli (tiada muka, jadi zum tengah sedikit)
    run(["ffmpeg", "-v", "error", "-y", "-ss", str(BROLL[0]), "-to", str(BROLL[1]), "-i", SRC, "-an",
         "-vf", f"crop=iw/1.1:ih/1.1,scale={OW}:{OH}:flags=lanczos,setsar=1,{GRADE},fps=30",
         "-c:v", "libx264", "-crf", "14", "-pix_fmt", "yuv420p", f"{OUT}/broll-tray.mp4"])
    json.dump({"duration": round(t, 3), "segStarts": seg_starts, "words": caps},
              open(f"{OUT}/captions.json", "w"), ensure_ascii=False, indent=1)
    # kecerahan penjuru kanan atas (5 sampel/saat) untuk pilih logo putih atau berwarna
    bright = {}
    for name in ("base", "broll-tray"):
        p = subprocess.run(["ffmpeg", "-v", "error", "-i", f"{OUT}/{name}.mp4", "-vf",
                            "fps=5,crop=260:260:iw-300:40,scale=1:1:flags=area,format=gray",
                            "-f", "rawvideo", "-"], capture_output=True).stdout
        bright[name] = list(np.frombuffer(p, np.uint8).astype(int))
    bright = {k: [int(x) for x in v] for k, v in bright.items()}
    json.dump(bright, open(f"{OUT}/brightness.json", "w"))
    print("durasi", round(t, 2))
    print(" ".join(c["w"] for c in caps))


main()
