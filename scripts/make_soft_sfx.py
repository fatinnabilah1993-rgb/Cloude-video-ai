"""Jana SFX lembut (tanpa hak cipta) untuk ganti bunyi 'pop' dan 'whoosh' yang terlalu tajam.

Guna: python3 scripts/make_soft_sfx.py public/final
- soft-swoosh.wav : desiran angin perlahan (hingar ditapis, naik & turun perlahan) untuk transisi
- soft-chime.wav  : loceng kecil yang lembut untuk tajuk rawatan
- soft-sparkle.wav: kilauan halus untuk penutup
"""
import sys, wave
import numpy as np

out = sys.argv[1]
sr = 44100
rng = np.random.default_rng(3)


def save(name, sig, peak):
    sig = sig / np.abs(sig).max() * peak
    w = wave.open(f"{out}/{name}.wav", "wb"); w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr)
    w.writeframes((sig * 32767).astype(np.int16).tobytes()); w.close()


def lowpass(x, fc):
    a = np.exp(-2 * np.pi * fc / sr); y = np.zeros_like(x); acc = 0.0
    for i, v in enumerate(x):
        acc = (1 - a) * v + a * acc; y[i] = acc
    return y


# desiran: hingar merah jambu, tapis rendah yang bergerak, sampul sinus (tiada hentakan)
dur = 0.75
t = np.arange(int(sr * dur)) / sr
n = rng.standard_normal(len(t))
n = lowpass(n, 1800) - lowpass(n, 250)
n = lowpass(n, 1400)
env = np.sin(np.pi * np.clip(t / dur, 0, 1)) ** 2
save("soft-swoosh", n * env, 0.5)

# loceng: dua nada harmoni, naik 15 ms, reput perlahan
dur = 1.4
t = np.arange(int(sr * dur)) / sr
att = np.minimum(t / 0.015, 1)
sig = sum(a * np.sin(2 * np.pi * f * t) * np.exp(-t * d) for f, a, d in ((1318.5, 1, 3.2), (1975.5, 0.45, 4.5), (2637, 0.2, 6)))
save("soft-chime", sig * att, 0.45)

# kilauan: arpeggio loceng halus
dur = 1.6
t = np.arange(int(sr * dur)) / sr
sig = np.zeros_like(t)
for k, f in enumerate((1568, 1976, 2349, 3136)):
    st = k * 0.09; m = t >= st; tt = t[m] - st
    sig[m] += np.sin(2 * np.pi * f * tt) * np.exp(-tt * 4) * np.minimum(tt / 0.01, 1) * (0.9 - 0.15 * k)
save("soft-sparkle", sig, 0.45)
print("ok")
