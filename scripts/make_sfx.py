"""Jana bunyi kesan (tanpa hak cipta): pop lembut untuk caption, whoosh untuk transisi, shimmer untuk penutup."""
import wave, numpy as np
sr = 44100
rng = np.random.default_rng(7)


def save(name, sig):
    sig = sig / np.abs(sig).max() * 0.9
    w = wave.open(f"public/lift/{name}.wav", "wb"); w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr)
    w.writeframes((sig * 32767).astype(np.int16).tobytes()); w.close()


def pop(f0, f1, dur=0.09):
    t = np.arange(int(sr * dur)) / sr
    f = f1 + (f0 - f1) * np.exp(-t * 60)
    ph = 2 * np.pi * np.cumsum(f) / sr
    return np.sin(ph) * np.exp(-t * 45) * np.minimum(t / 0.002, 1)


save("pop1", pop(1400, 600))
save("pop2", pop(1250, 520))
save("pop3", pop(1550, 680))

# whoosh: hingar ditapis dengan sweep frekuensi naik-turun
dur = 0.6
n = int(sr * dur); t = np.arange(n) / sr
noise = rng.standard_normal(n)
env = np.sin(np.pi * np.clip(t / dur, 0, 1)) ** 2.2
cut = 400 + 5000 * env  # 'bandpass' bergerak
out = np.zeros(n); y1 = 0; y2 = 0
for i in range(n):
    a = np.exp(-2 * np.pi * cut[i] / sr)
    y1 = (1 - a) * noise[i] + a * y1
    y2 = (1 - a) * y1 + a * y2
    out[i] = y1 - y2
save("whoosh", out * env)

# shimmer untuk logo penutup
dur = 1.6; t = np.arange(int(sr * dur)) / sr
s = sum(np.sin(2 * np.pi * f * t) * np.exp(-t * (2.5 + k)) for k, f in enumerate([1568, 2093, 2637, 3136]))
save("shimmer", s * np.minimum(t / 0.01, 1))
print("ok")
