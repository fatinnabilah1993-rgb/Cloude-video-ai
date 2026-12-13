"""Potong & laras warna 'video lif up muka.mp4' dengan FFmpeg, dan bina caption dari Whisper.
Guna: python3 scripts/lift_up_cut.py <transkrip_whisper.json>
"""
import json, subprocess, sys, os

SRC = "input/raw video/video lif up muka.mp4"
VOICE = "public/lift/voice-clean.wav"  # dari scripts/clean_voice.py
OUT_DIR = "public/lift"
GRADE = ("eq=contrast=1.06:brightness=0.02:saturation=0.92,"
         "colorbalance=rs=0.02:bs=0.04:rm=0.03:bm=0.03:gm=-0.02,"
         "curves=all='0/0.03 0.5/0.53 1/0.97'")

# (mula, tamat) dalam saat pada video asal
SEGMENTS = [
    (0.00, 5.80),    # hook: penuh tray, satu customer
    (10.18, 12.10),  # apa treatment customer ni buat?
    (15.55, 21.70),  # masalah: sagging, temple cengkung
    (21.85, 27.20),  # treatment: thread lift
    (27.75, 31.68),  # benang PCL
    (37.70, 41.00),  # temple fillers
    (55.55, 60.70),  # fillers -> nampak lebih muda
    (62.05, 65.12),  # botox
    (67.62, 71.15),  # 2 botox forehead
    (73.68, 78.60),  # jaw / masseter
    (79.45, 82.30),  # fat burner
    (83.00, 85.36),  # muka lebih kecil
    (88.65, 94.10),  # CTA: cari BFF
    (94.80, 95.72),  # let's go
]

FIX = {"trimel": "treatment", "tempur": "temple", "cengkok": "cengkung", "bahagia": "bahagian",
       "sarjaskan": "suggestkan", "benar": "benang", "feelers": "fillers", "fohe": "forehead",
       "lebat": "lepas", "jawat": "jaw", "sokin": "so kita", "masa": "masseter", "toks": "",
       "ma": "", "pcl": "PCL", "bff": "BFF"}


def words_from(tr):
    ws = []
    for s in tr["segments"]:
        for w in s["words"]:
            t = w["word"].strip()
            if t.startswith("-") and ws:  # "ramai -ramai" -> "ramai-ramai"
                ws[-1]["w"] += t
                ws[-1]["e"] = w["end"]
                continue
            ws.append({"w": t, "s": w["start"], "e": w["end"]})
    out = []
    for i, w in enumerate(ws):
        core = w["w"].strip(".,?!").lower()
        punct = w["w"][len(w["w"].rstrip(".,?!")):]
        if core == "benar" and w["s"] > 80:   # "fat benar" -> "fat burner"
            new = "burner"
        else:
            new = FIX.get(core, w["w"].strip(".,?!"))
        if new == "":
            continue
        out.append({**w, "w": new + punct})
    return out


def main():
    tr = json.load(open(sys.argv[1]))
    words = words_from(tr)
    os.makedirs(OUT_DIR, exist_ok=True)
    t = 0.0
    caps, lst = [], []
    for i, (a, b) in enumerate(SEGMENTS):
        d = round((b - a) * 30) / 30  # tepat ikut frame (30 fps)
        b = a + d
        seg = f"{OUT_DIR}/seg{i:02d}.mp4"
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", str(a), "-t", f"{d:.3f}", "-i", SRC,
                        "-ss", str(a), "-t", f"{d:.3f}", "-i", VOICE, "-map", "0:v", "-map", "1:a",
                        "-vf", f"setsar=1,{GRADE},fps=30",
                        "-af", f"afade=t=in:d=0.03,afade=t=out:st={d-0.04:.3f}:d=0.04,aresample=48000",
                        "-c:v", "libx264", "-crf", "15", "-preset", "fast", "-threads", "2", "-pix_fmt", "yuv420p",
                        "-frames:v", str(round(d * 30)), "-c:a", "pcm_s16le", seg.replace(".mp4", ".mov")], check=True)
        lst.append(f"file '{os.path.basename(seg).replace('.mp4', '.mov')}'")
        for w in words:
            mid = (w["s"] + w["e"]) / 2
            if a <= mid < b:
                caps.append({"w": w["w"], "s": round(max(w["s"], a) - a + t, 3),
                             "e": round(min(w["e"], b) - a + t, 3), "seg": i})
        t += d
    open(f"{OUT_DIR}/list.txt", "w").write("\n".join(lst) + "\n")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", f"{OUT_DIR}/list.txt",
                    "-c:v", "copy", "-af", "loudnorm=I=-14:TP=-1.5:LRA=9,aresample=48000",
                    "-c:a", "aac", "-b:a", "192k", f"{OUT_DIR}/base_native.mp4"], check=True)
    for f in os.listdir(OUT_DIR):
        if f.startswith("seg") and f.endswith(".mov"):
            os.remove(f"{OUT_DIR}/{f}")
    # B-roll: close-up tray (hujung video asal)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", "95.9", "-to", "97.7", "-i", SRC, "-an",
                    "-vf", f"scale=1080:1920:force_original_aspect_ratio=increase:flags=lanczos,crop=1080:1920,setsar=1,{GRADE},unsharp=5:5:0.9:5:5:0,fps=30",
                    "-c:v", "libx264", "-crf", "15", "-pix_fmt", "yuv420p", f"{OUT_DIR}/broll-tray.mp4"], check=True)
    seg_starts, acc = [], 0.0
    for a, b in SEGMENTS:
        seg_starts.append(round(acc, 3)); acc += round((b - a) * 30) / 30
    json.dump({"duration": round(t, 3), "segStarts": seg_starts, "words": caps},
              open(f"{OUT_DIR}/captions.json", "w"), ensure_ascii=False, indent=1)
    print("durasi", round(t, 2))
    print(" ".join(c["w"] for c in caps))


main()
