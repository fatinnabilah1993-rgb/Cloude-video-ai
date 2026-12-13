"""Bersihkan suara subjek: DeepFilterNet (buang bunyi latar / suara jauh) + gate ikut masa perkataan Whisper.
Guna (dengan shim torchaudio dalam PYTHONPATH):
  .venv/bin/python scripts/clean_voice.py <video> <transkrip.json> <out.wav>
"""
import json, subprocess, sys, tempfile, os
import numpy as np, soundfile as sf, torch
from df.enhance import init_df, enhance

src, trj, out = sys.argv[1:4]
tmp = os.path.join(tempfile.mkdtemp(), "a.wav")
subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", src, "-vn", "-ac", "1", "-ar", "48000",
                "-af", "highpass=f=80", tmp], check=True)
x, sr = sf.read(tmp, dtype="float32")
model, st, _ = init_df()
y = enhance(model, st, torch.from_numpy(x)[None]).numpy()[0]

# gate: hanya kekalkan bahagian bila subjek bercakap
tr = json.load(open(trj))
spans = sorted((w["start"] - 0.10, w["end"] + 0.15) for s in tr["segments"] for w in s["words"])
merged = []
for a, b in spans:
    if merged and a - merged[-1][1] < 0.25:
        merged[-1][1] = max(merged[-1][1], b)
    else:
        merged.append([a, b])
env = np.zeros(len(y), np.float32)
for a, b in merged:
    env[max(0, int(a * sr)):int(b * sr)] = 1
# gate tenaga: suara jauh/latar (jauh lebih perlahan dari subjek) disenyapkan
hop = int(0.02 * sr)
n = len(y) // hop
rms = np.sqrt(np.mean(y[: n * hop].reshape(n, hop) ** 2, axis=1)) + 1e-9
db = 20 * np.log10(rms)
speech_db = np.percentile(db[env[: n * hop : hop] > 0], 70)
thr = speech_db - 16
openg = db > thr
hold = int(0.18 / 0.02)  # tahan 180 ms selepas suara
g = np.zeros(n, np.float32); last = -999
for i in range(n):
    if openg[i]: last = i
    g[i] = 1.0 if i - last <= hold else 0.0
# buka sedikit lebih awal (30 ms) supaya konsonan awal tak terpotong
g = np.maximum(g, np.concatenate([g[2:], [0, 0]]))
env = env * np.repeat(g, hop)[: len(env)] if len(env) <= n * hop else env * np.concatenate([np.repeat(g, hop), np.zeros(len(env) - n * hop)])
print("aras ucapan %.1f dB, ambang %.1f dB, peratus dibuka %.0f%%" % (speech_db, thr, 100 * g.mean()))
k = int(0.04 * sr)  # fade 40 ms
env = np.convolve(env, np.ones(k) / k, mode="same")
sf.write(out, y * env, sr)
print("siap", out, len(merged), "bahagian ucapan")
