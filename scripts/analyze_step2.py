#!/usr/bin/env python3
"""Step-2 analysis: join ASR hypotheses with phone-error annotations.
Word-level: hypothesis aligned (Levenshtein) to words-tier word sequence;
a ref word counts as ASR-wrong if substituted or deleted in alignment.
Utterance WER uses transcript reference (same normalize as evaluate.py)."""
import csv, re, sys
from collections import Counter, defaultdict
from pathlib import Path
ROOT=Path(__file__).resolve().parent.parent
MODEL=sys.argv[1] if len(sys.argv)>1 else "base"

def normalize(t):
    return re.sub(r"\s+"," ",re.sub(r"[^a-z0-9' ]+"," ",t.lower())).strip()

def align(ref,hyp):
    # returns list per ref word: 'ok'|'sub'|'del'
    n,m=len(ref),len(hyp)
    dp=[[0]*(m+1) for _ in range(n+1)]
    for i in range(n+1): dp[i][0]=i
    for j in range(m+1): dp[0][j]=j
    for i in range(1,n+1):
        for j in range(1,m+1):
            dp[i][j]=min(dp[i-1][j]+1,dp[i][j-1]+1,dp[i-1][j-1]+(ref[i-1]!=hyp[j-1]))
    res=["ok"]*n; i,j=n,m
    while i>0 or j>0:
        if i>0 and j>0 and dp[i][j]==dp[i-1][j-1]+(ref[i-1]!=hyp[j-1]):
            res[i-1]="ok" if ref[i-1]==hyp[j-1] else "sub"; i-=1; j-=1
        elif i>0 and dp[i][j]==dp[i-1][j]+1:
            res[i-1]="del"; i-=1
        else:
            j-=1
    return res,dp[n][m]

pred=list(csv.DictReader(open(ROOT/"results"/f"annotated1200_{MODEL}.csv",encoding="utf-8")))
phone={(r["speaker"],r["utterance_id"]):r for r in csv.DictReader(open(ROOT/"results"/"phone_errors.csv",encoding="utf-8"))}
words=defaultdict(list)
for r in csv.DictReader(open(ROOT/"results"/"phone_error_words.csv",encoding="utf-8")):
    words[(r["speaker"],r["utterance_id"])].append(r)

out=[]
# utterance buckets
buckets=defaultdict(lambda:[0,0,0])  # utts, word_err, ref_words
corr_x=[];corr_y=[]
word_stats=defaultdict(lambda:[0,0])  # key -> [wrong,total]
label_by_l1=defaultdict(Counter)
for r in pred:
    key=(r["speaker"],r["utterance_id"]); ph=phone[key]
    ref=normalize(r["reference"]).split(); hyp=normalize(r["hypothesis"]).split()
    _,we=align(ref,hyp)
    npe=int(ph["n_phone_errors"])
    b="0" if npe==0 else "1" if npe==1 else "2" if npe==2 else "3+"
    for bk in [b,f"{r['l1']}:{b}"]:
        buckets[bk][0]+=1; buckets[bk][1]+=we; buckets[bk][2]+=len(ref)
    corr_x.append(npe); corr_y.append(we/max(len(ref),1))
    for e in filter(None,ph["errors"].split(";")):
        label_by_l1[r["l1"]][e]+=1
    # word level vs words-tier sequence
    ws=sorted(words[key],key=lambda x:int(x["word_index"]))
    refw=[normalize(w["word"]) for w in ws]
    statuses,_=align(refw,hyp)
    for w,st in zip(ws,statuses):
        wrong=int(st!="ok")
        keys=["all",f"l1:{r['l1']}"]
        keys.append("has_phone_error" if int(w["has_phone_error"]) else "no_phone_error")
        keys.append(f"{r['l1']}:{'has' if int(w['has_phone_error']) else 'no'}")
        for typ,col in [("sub","n_sub"),("del","n_del"),("add","n_add")]:
            if int(w[col])>0: keys.append(f"type:{typ}")
        for k in keys:
            word_stats[k][0]+=wrong; word_stats[k][1]+=1

def pearson(x,y):
    n=len(x); mx=sum(x)/n; my=sum(y)/n
    num=sum((a-mx)*(b-my) for a,b in zip(x,y))
    den=(sum((a-mx)**2 for a in x)*sum((b-my)**2 for b in y))**0.5
    return num/den if den else 0

lines=[f"model={MODEL} utterances={len(pred)}",
       f"pearson(phone_errors_per_utt, utt_WER)={pearson(corr_x,corr_y):.4f}","",
       "Utterance WER by phone-error count bucket (utts, WER):"]
for bk in ["0","1","2","3+","Mandarin:0","Mandarin:1","Mandarin:2","Mandarin:3+","Korean:0","Korean:1","Korean:2","Korean:3+"]:
    u,we,rw=buckets[bk]; lines.append(f"  {bk:12s} utts={u} WER={we/max(rw,1):.4f}")
lines+=["","Word-level ASR wrong rate (substituted/deleted in alignment):"]
for k in sorted(word_stats):
    wrong,total=word_stats[k]; lines.append(f"  {k:22s} {wrong}/{total} = {wrong/max(total,1):.4f}")
for l1 in ["Mandarin","Korean"]:
    lines+=["",f"Top phone-error labels {l1}:"]
    lines+=[f"  {lab} {c}" for lab,c in label_by_l1[l1].most_common(15)]
text="\n".join(lines)
(ROOT/"results"/f"analysis_{MODEL}.txt").write_text(text+"\n",encoding="utf-8")
print(text)
