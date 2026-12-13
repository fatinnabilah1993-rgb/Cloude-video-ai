"""Jana muzik latar lembut (ambient pad + loceng) tanpa hak cipta. Guna: python3 scripts/make_pad_music.py out.wav saat"""
import sys, wave, numpy as np
out, dur = sys.argv[1], float(sys.argv[2])
sr = 44100
t = np.arange(int(sr * dur)) / sr
f = lambda n: 440 * 2 ** ((n - 69) / 12)
chords = [[53, 57, 60, 64], [50, 57, 60, 65], [46, 53, 57, 62], [48, 55, 60, 64]]  # Fmaj7 Dm Bbmaj7 C
bar = 4.0
sig = np.zeros_like(t)
for k in range(int(dur / bar) + 1):
    ch = chords[k % 4]
    st, en = k * bar, k * bar + bar + 1.5
    m = (t >= st) & (t < en)
    tt = t[m] - st
    env = np.minimum(tt / 1.2, 1) * np.clip((en - st - tt) / 1.5, 0, 1)
    for n in ch:
        for det in (-0.12, 0.12):
            sig[m] += env * np.sin(2 * np.pi * f(n) * (1 + det / 100) * tt) * 0.05
    for j, n in enumerate([ch[2] + 24, ch[3] + 12, ch[1] + 24, ch[3] + 24]):  # loceng lembut
        bs = j * 1.0
        b = (tt >= bs)
        tb = tt[b] - bs
        sig[np.where(m)[0][b]] += np.exp(-tb * 3) * np.sin(2 * np.pi * f(n) * tb) * 0.025
sig *= np.minimum(t / 2, 1) * np.clip((dur - t) / 2.5, 0, 1)
# gema ringkas
for d, g in ((0.23, 0.35), (0.41, 0.25), (0.67, 0.15)):
    s = int(d * sr); sig[s:] += sig[:-s] * g
sig = sig / np.abs(sig).max() * 0.8
w = wave.open(out, "wb"); w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr)
w.writeframes((sig * 32767).astype(np.int16).tobytes()); w.close()
