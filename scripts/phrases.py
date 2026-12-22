"""Derive frame-locked, individually selectable speech units. Optional proofread TSV."""
import argparse,json,re,subprocess as sp
from pathlib import Path
import numpy as np
p=argparse.ArgumentParser();p.add_argument('job',type=Path);p.add_argument('--proof',type=Path);a=p.parse_args()
d=a.job/'in'
def load(key):return json.loads((d/(key+'.json')).read_text(encoding='utf-8-sig'))
source=load('source')
words=load('words')
x=np.frombuffer(sp.check_output(['ffmpeg','-v','error','-i',source['source'],'-ac','1','-ar','16000','-af','highpass=f=110','-f','f32le','-']),dtype='<f4')
level=20*np.log10(1e-9+np.std(x[:len(x)//160*160].reshape(-1,160),axis=1))
floor=np.percentile(level,18)
voiced=np.where(level>np.clip(floor+9,-42,-28))[0]/100
if a.proof:
    raw=[s.split(maxsplit=2) for s in a.proof.read_text(encoding='utf-8-sig').splitlines() if s.strip()]
    items=[(float(b),float(e),t) for b,e,t in raw]
else:
    items=[];line='';start=0;end=0
    for b,e,word,prob in words:
        plain=re.sub(r'[，。,.、；！!：\s]','',word).replace('?','？')
        if not plain:continue
        if line and ((len(line)>=3 and b-end>.30) or len(line+plain)>15 or (len(line)>6 and e-start>4.6)):
            items.append((start,end,line));line=''
        if not line:start=b
        line+=plain;end=e
        if word[-1:] in '，。,；？！?!.' and len(line)>2:
            items.append((start,end,line));line=''
    if line:items.append((start,end,line))
    merged=[]
    for b,e,t in items:
        if merged and len(t.strip('？'))<=2 and b-merged[-1][1]<.22 and len(merged[-1][2]+t)<=16 and not any(ch.isdigit() for ch in t):
            merged[-1]=(merged[-1][0],e,merged[-1][2]+t)
        else:merged.append((b,e,t))
    items=merged
    (d/'proof.tsv').write_text('\n'.join(f'{b:.2f}\t{e:.2f}\t{t}' for b,e,t in items),encoding='utf8')
out=[]
for idx,(s,e,txt) in enumerate(items):
    if not (s<e and source['start']-.05<=s<source['end']+.05 and e<=source['end']+.1):raise ValueError((idx,s,e))
    if not a.proof:
        v=voiced[(voiced>=s)&(voiced<e)]
        if len(v)>3:
            s=max(s,v[0]-.04);e=min(e,v[-1]+.06)
    prev=items[idx-1][1] if idx else source['start']
    after=items[idx+1][0] if idx<len(items)-1 else source['end']
    l=max(source['start'],s-min(.075,max(0,(s-prev)*.45)))
    r=min(source['end'],e+min(.135,max(0,(after-e)*.55)))
    left,right=round(l*24),round(r*24)
    if right<=left:raise ValueError((idx,txt,'Check proof.tsv'))
    out.append(dict(id=idx+1,l=left,r=right,text=txt))
(d/'units.json').write_text(json.dumps(out,ensure_ascii=False,indent=1),encoding='utf8')
rows=[f"{z['id']} {((z['r']-z['l'])/24):.2f} {z['text']}" for z in out]
(d/'choices.txt').write_text('\n'.join(rows),encoding='utf8')
print(len(rows),'units')
