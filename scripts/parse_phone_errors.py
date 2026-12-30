#!/usr/bin/env python3
"""Parse L2-ARCTIC manual annotation TextGrids.

Error label format in phones tier: correct,perceived,type
  s=substitution d=deletion a=addition (case/spacing variants exist -> stripped/lowered)
Normalization to canonical ARPAbet (stress digits and '*' deviation marks removed):
  IPA->ARPAbet map below; ARPAbet AX->AH; unknown labels kept as-is uppercased.
Word assignment: phone interval midpoint inside a words-tier interval.
Outputs results/phone_errors.csv (per utterance counts + normalized error list)
and results/phone_error_words.csv (per annotated word: has_phone_error, counts).
"""
import csv, re
from collections import Counter
from pathlib import Path
ROOT=Path(__file__).resolve().parent.parent
IPA2ARP={"i":"IY","ɪ":"IH","e":"EY","ɛ":"EH","æ":"AE","a":"AA","ɑ":"AA","ɔ":"AO","o":"OW","ʊ":"UH","u":"UW","ʌ":"AH","ə":"AH","ɚ":"ER","ɝ":"ER","aɪ":"AY","aʊ":"AW","ɔɪ":"OY","eɪ":"EY","oʊ":"OW","p":"P","b":"B","t":"T","d":"D","k":"K","ɡ":"G","g":"G","f":"F","v":"V","θ":"TH","ð":"DH","s":"S","z":"Z","ʃ":"SH","ʒ":"ZH","h":"HH","tʃ":"CH","dʒ":"JH","m":"M","n":"N","ŋ":"NG","l":"L","ɹ":"R","r":"R","w":"W","j":"Y","ɾ":"T","ʔ":"T","sil":"SIL","sp":"SIL","":"SIL"}

def norm_phone(p):
    p=p.strip().replace("*","")
    if p in IPA2ARP: return IPA2ARP[p]
    p=re.sub(r"\d+$","",p).upper()
    if p=="AX": p="AH"
    if p=="SIL": return "SIL"
    return p

def parse_textgrid(path):
    text=path.read_text(encoding="utf-8",errors="replace")
    tiers={}
    # split by item [n]:
    parts=re.split(r"item \[\d+\]:",text)
    for part in parts[1:]:
        m=re.search(r'name = "([^"]*)"',part)
        if not m: continue
        name=m.group(1)
        intervals=[]
        for im in re.finditer(r"intervals \[\d+\]:\s*xmin = ([\d.]+)\s*xmax = ([\d.]+)\s*text = \"([^\"]*)\"",part):
            intervals.append((float(im.group(1)),float(im.group(2)),im.group(3)))
        tiers[name]=intervals
    return tiers

rows=list(csv.DictReader(open(ROOT/"data"/"manifest_annotated1200.csv",encoding="utf-8")))
utt_rows=[]; word_rows=[]; label_counter=Counter()
for r in rows:
    tiers=parse_textgrid(ROOT/r["annotation_path"])
    words=[(a,b,t) for a,b,t in tiers.get("words",[]) if t.strip()]
    counts=Counter(); errors=[]
    per_word=[Counter() for _ in words]
    for a,b,t in tiers.get("phones",[]):
        lab=t.strip()
        m=re.match(r"^([^,]+),([^,]+),([sdaSDA])\s*$",lab)
        if not m: continue
        correct,perceived,typ=norm_phone(m.group(1)),norm_phone(m.group(2)),m.group(3).lower()
        counts[typ]+=1
        errors.append(f"{correct}>{perceived}:{typ}")
        label_counter[f"{correct}>{perceived}:{typ}"]+=1
        mid=(a+b)/2
        for i,(wa,wb,wt) in enumerate(words):
            if wa<=mid<=wb:
                per_word[i][typ]+=1; break
    utt_rows.append({"speaker":r["speaker"],"l1":r["l1"],"utterance_id":r["utterance_id"],
        "n_sub":counts["s"],"n_del":counts["d"],"n_add":counts["a"],
        "n_phone_errors":sum(counts.values()),"errors":";".join(errors)})
    for i,(wa,wb,wt) in enumerate(words):
        c=per_word[i]
        word_rows.append({"speaker":r["speaker"],"l1":r["l1"],"utterance_id":r["utterance_id"],
            "word_index":i,"word":wt.lower(),"has_phone_error":int(sum(c.values())>0),
            "n_sub":c["s"],"n_del":c["d"],"n_add":c["a"]})
for name,data in [("phone_errors.csv",utt_rows),("phone_error_words.csv",word_rows)]:
    with open(ROOT/"results"/name,"w",newline="",encoding="utf-8") as f:
        w=csv.DictWriter(f,fieldnames=list(data[0])); w.writeheader(); w.writerows(data)
    print(name,len(data))
print("total phone errors",sum(r["n_phone_errors"] for r in utt_rows))
for l1 in ["Mandarin","Korean"]:
    sub=[r for r in utt_rows if r["l1"]==l1]
    print(l1,"utts",len(sub),"sub",sum(r["n_sub"] for r in sub),"del",sum(r["n_del"] for r in sub),"add",sum(r["n_add"] for r in sub))
print("top labels",label_counter.most_common(20))
