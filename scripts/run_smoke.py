#!/usr/bin/env python3
"""Smoke test: faster-whisper on first N utterances per speaker from manifest.

Usage: .venv/bin/python scripts/run_smoke.py [model] [n_per_speaker]
Writes results/smoke20.csv (speaker,l1,model,utterance_id,reference,hypothesis)
"""
import csv
import sys
import time
import wave
from pathlib import Path

import numpy as np
from faster_whisper import WhisperModel


def load_wav_16k(path):
    """Decode 16-bit PCM wav with stdlib and resample to 16 kHz float32.

    Avoids faster-whisper's PyAV decode path (av 19.1.0 incompatibility:
    TypeError on metadata_errors kwarg, seen 2026-12-30).
    """
    with wave.open(str(path), "rb") as w:
        nch, sw, sr, n = w.getnchannels(), w.getsampwidth(), w.getframerate(), w.getnframes()
        raw = w.readframes(n)
    assert sw == 2, f"expected 16-bit PCM, got sampwidth={sw}"
    audio = np.frombuffer(raw, dtype=np.int16).astype(np.float32) / 32768.0
    if nch > 1:
        audio = audio.reshape(-1, nch).mean(axis=1)
    if sr != 16000:
        idx = np.arange(0, len(audio), sr / 16000)
        audio = np.interp(idx, np.arange(len(audio)), audio).astype(np.float32)
    return audio

ROOT = Path(__file__).resolve().parent.parent
MODEL = sys.argv[1] if len(sys.argv) > 1 else "tiny"
N = int(sys.argv[2]) if len(sys.argv) > 2 else 10


def main():
    rows = list(csv.DictReader(open(ROOT / "data" / "manifest.csv", encoding="utf-8")))
    picked, counts = [], {}
    for r in rows:
        if counts.get(r["speaker"], 0) < N:
            picked.append(r)
            counts[r["speaker"]] = counts.get(r["speaker"], 0) + 1
    print(f"model={MODEL} utterances={len(picked)} counts={counts}", flush=True)
    t0 = time.time()
    model = WhisperModel(MODEL, device="cpu", compute_type="int8")
    print(f"model loaded in {time.time()-t0:.1f}s", flush=True)
    out_rows = []
    for r in picked:
        t = time.time()
        segments, info = model.transcribe(load_wav_16k(ROOT / r["audio_path"]), language="en", beam_size=1)
        hyp = " ".join(s.text.strip() for s in segments).strip()
        print(f"{r['speaker']} {r['utterance_id']} ({time.time()-t:.1f}s) ref={r['reference']!r} hyp={hyp!r}", flush=True)
        out_rows.append({**r, "model": MODEL, "hypothesis": hyp})
    out = ROOT / "results" / "smoke20.csv"
    with open(out, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["speaker", "l1", "model", "utterance_id", "audio_path", "reference", "hypothesis"])
        w.writeheader()
        w.writerows(out_rows)
    print(f"wrote {out} rows={len(out_rows)} total={time.time()-t0:.1f}s")


if __name__ == "__main__":
    main()
