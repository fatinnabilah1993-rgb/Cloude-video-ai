"""Whisper test.

Full test: transcribe a speech clip with a real model (needs the model weights,
downloaded on first use from openaipublic.azureedge.net).
Offline fallback: if the weights cannot be downloaded, run the whole pipeline
(ffmpeg audio decode -> log-mel -> encoder/decoder forward pass -> tokenizer)
on a randomly initialised tiny model, which proves the install works.
"""
import sys

import torch
import whisper
from whisper.model import ModelDimensions, Whisper
from whisper.tokenizer import get_tokenizer

audio_path = sys.argv[1]
model_name = sys.argv[2] if len(sys.argv) > 2 else "tiny.en"

try:
    model = whisper.load_model(model_name, device="cpu")
except Exception as exc:  # network blocked, etc.
    print(f"[whisper] could not load '{model_name}' weights: {type(exc).__name__}: {exc}")
    print("[whisper] running offline smoke test with random weights instead")
    audio = whisper.pad_or_trim(whisper.load_audio(audio_path))
    mel = whisper.log_mel_spectrogram(audio).unsqueeze(0)
    dims = ModelDimensions(n_mels=80, n_audio_ctx=1500, n_audio_state=384, n_audio_head=6,
                           n_audio_layer=4, n_vocab=51864, n_text_ctx=448, n_text_state=384,
                           n_text_head=6, n_text_layer=4)
    m = Whisper(dims).eval()
    tok = get_tokenizer(multilingual=False)
    with torch.no_grad():
        feats = m.embed_audio(mel)
        logits = m.logits(torch.tensor([[tok.sot]]), feats)
    print(f"[whisper] mel {tuple(mel.shape)} -> encoder {tuple(feats.shape)} -> logits {tuple(logits.shape)}")
    print("[whisper] SMOKE-PASS (install OK; real transcription needs model weights)")
    sys.exit(2)

result = model.transcribe(audio_path, fp16=False, language="en")
text = result["text"].strip()
print(f"[whisper] transcript: {text!r}")
ok = "video" in text.lower()
print("[whisper] PASS" if ok else "[whisper] FAIL (unexpected transcript)")
sys.exit(0 if ok else 1)
