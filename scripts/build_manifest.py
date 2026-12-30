#!/usr/bin/env python3
"""Build manifest CSV from extracted L2-ARCTIC speakers.

Usage: python3 scripts/build_manifest.py BWC:Mandarin HKK:Korean
Writes data/manifest.csv with speaker,l1,utterance_id,audio_path,reference
"""
import csv
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
EXTRACTED = ROOT / "data" / "extracted"


def main(pairs):
    rows = []
    for pair in pairs:
        speaker, l1 = pair.split(":")
        wav_dir = EXTRACTED / speaker / "wav"
        txt_dir = EXTRACTED / speaker / "transcript"
        for wav in sorted(wav_dir.glob("*.wav")):
            uid = wav.stem
            txt = txt_dir / f"{uid}.txt"
            if not txt.exists():
                print(f"WARN missing transcript {speaker} {uid}", file=sys.stderr)
                continue
            rows.append({
                "speaker": speaker,
                "l1": l1,
                "utterance_id": uid,
                "audio_path": str(wav.relative_to(ROOT)),
                "reference": txt.read_text(encoding="utf-8", errors="replace").strip(),
            })
    out = ROOT / "data" / "manifest.csv"
    with open(out, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["speaker", "l1", "utterance_id", "audio_path", "reference"])
        w.writeheader()
        w.writerows(rows)
    print(f"wrote {out} rows={len(rows)}")


if __name__ == "__main__":
    main(sys.argv[1:])
