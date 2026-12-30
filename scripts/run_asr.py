#!/usr/bin/env python3
"""Run faster-whisper on annotated manifest. Usage: .venv/bin/python scripts/run_asr.py base|tiny
Incremental CSV with resume. CPU int8 beam=1 language=en."""
import csv, sys, time, wave
from pathlib import Path
import numpy as np
from faster_whisper import WhisperModel
ROOT=Path(__file__).resolve().parent.parent
MODEL=sys.argv[1]

def load_wav_16k(path):
    with wave.open(str(path),"rb") as w:
        nch,sw,sr,n=w.getnchannels(),w.getsampwidth(),w.getframerate(),w.getnframes()
        raw=w.readframes(n)
    assert sw==2
    audio=np.frombuffer(raw,dtype=np.int16).astype(np.float32)/32768.0
    if nch>1: audio=audio.reshape(-1,nch).mean(axis=1)
    if sr!=16000:
        idx=np.arange(0,len(audio),sr/16000)
        audio=np.interp(idx,np.arange(len(audio)),audio).astype(np.float32)
    return audio

rows=list(csv.DictReader(open(ROOT/"data"/"manifest_annotated1200.csv",encoding="utf-8")))
out=ROOT/"results"/f"annotated1200_{MODEL}.csv"
done=set()
if out.exists():
    done={(r["speaker"],r["utterance_id"]) for r in csv.DictReader(open(out,encoding="utf-8"))}
print(f"model={MODEL} total={len(rows)} already_done={len(done)}",flush=True)
t0=time.time(); model=WhisperModel(MODEL,device="cpu",compute_type="int8")
print(f"model loaded {time.time()-t0:.1f}s",flush=True)
fields=["speaker","l1","model","utterance_id","audio_path","reference","hypothesis"]
mode="a" if out.exists() else "w"
with open(out,mode,newline="",encoding="utf-8") as f:
    w=csv.DictWriter(f,fieldnames=fields)
    if mode=="w": w.writeheader()
    n=0
    for r in rows:
        if (r["speaker"],r["utterance_id"]) in done: continue
        seg,info=model.transcribe(load_wav_16k(ROOT/r["audio_path"]),language="en",beam_size=1)
        hyp=" ".join(s.text.strip() for s in seg).strip()
        w.writerow({"speaker":r["speaker"],"l1":r["l1"],"model":MODEL,"utterance_id":r["utterance_id"],"audio_path":r["audio_path"],"reference":r["reference"],"hypothesis":hyp})
        f.flush(); n+=1
        if n%50==0: print(f"{n} done elapsed={time.time()-t0:.0f}s rate={n/(time.time()-t0):.2f} utt/s",flush=True)
print(f"wrote {out} new={n} total_elapsed={time.time()-t0:.1f}s",flush=True)
