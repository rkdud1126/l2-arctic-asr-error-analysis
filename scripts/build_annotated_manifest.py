#!/usr/bin/env python3
import csv
from pathlib import Path
ROOT=Path(__file__).resolve().parent.parent
SPEAKERS=[("BWC","Mandarin"),("LXC","Mandarin"),("NCC","Mandarin"),("TXHC","Mandarin"),("HJK","Korean"),("HKK","Korean"),("YDCK","Korean"),("YKWK","Korean")]
rows=[]
for sp,l1 in SPEAKERS:
    base=ROOT/"data"/"extracted"/sp
    for ann in sorted((base/"annotation").glob("*.TextGrid")):
        uid=ann.stem
        wav=base/"wav"/f"{uid}.wav"; txt=base/"transcript"/f"{uid}.txt"
        assert wav.exists() and txt.exists(), (sp,uid)
        rows.append({"speaker":sp,"l1":l1,"utterance_id":uid,"audio_path":str(wav.relative_to(ROOT)),"annotation_path":str(ann.relative_to(ROOT)),"reference":txt.read_text(encoding="utf-8",errors="replace").strip()})
out=ROOT/"data"/"manifest_annotated1200.csv"
with open(out,"w",newline="",encoding="utf-8") as f:
    w=csv.DictWriter(f,fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
from collections import Counter
print(out, len(rows), Counter(r["speaker"] for r in rows))
