"""Local word-level decision review. Never invokes an agent or changes the source plan."""
import argparse,json,re,subprocess as sp,sys
from pathlib import Path
from difflib import SequenceMatcher
import numpy as np

def read(f):return json.loads(f.read_text(encoding='utf-8-sig'))
def write(f,o):f.write_text(json.dumps(o,ensure_ascii=False,indent=2),encoding='utf8')
def norm(t):return re.sub(r'[^\w%]','',t)
def table(w):
    return '\n'.join(f'{i} {a:.2f}-{b:.2f} {s}' for i,(a,b,s,*_) in enumerate(w,1))
def review(plan,w):
    rows=plan['lines'];issues=[]; used=set()
    tokens=[norm(v[2]) for v in w]
    offsets=np.cumsum([0]+list(map(len,tokens))).tolist()
    story=''.join(tokens)
    for i,(a,b,t) in enumerate(rows,1):
        if not 1<=a<=b<=len(w) or not norm(t):raise ValueError((i,a,b,t))
        if used.intersection(range(a,b+1)):raise ValueError('重复使用词号 '+str(i))
        used.update(range(a,b+1))
        raw=''.join(tokens[a-1:b])
        if SequenceMatcher(None,raw,norm(t)).ratio()<.8:issues.append(f'第{i}句与转写差异大 {raw}')
        if len(raw)>=5:
            at=story.find(raw,offsets[b])
            if at>=0 and at-offsets[b]<36:
                x=offsets.index(at)+1 if at in offsets else None
                y=offsets.index(at+len(raw)) if at+len(raw) in offsets else None
                if x and y and w[x-1][0]-w[b-1][1]<12:
                    issues.append(f'第{i}句附近有同文重录 {x}～{y}，检查首遍是否卡壳，优先完整末遍')
    if [n for a,b,_ in plan['cuts'] for n in range(a,b+1)]!=list(range(1,len(rows)+1)):raise ValueError('cuts 必须按顺序覆盖所有字幕')
    for kind,ids,label,*_ in plan['effects']:
        if kind=='hero':
            t=norm(rows[ids-1][2])
            if not t.startswith(norm(label)):issues.append(f'第{ids}句大字可能抢答，请把重音独立成句并重排编号')
        if kind in ('steps','chat'):
            for i,name in zip(ids,label):
                if re.search('是不是|难道|[?？]',rows[i-1][2]) and not re.search('[?？]',name):
                    issues.append(f'第{i}句疑问被写成陈述，卡片保留问号')
    return issues
def main():
    p=argparse.ArgumentParser();p.add_argument('job',type=Path);p.add_argument('--take',default='main')
    p.add_argument('--compile',action='store_true');p.add_argument('--verify',type=Path)
    a=p.parse_args()
    if not re.fullmatch('[a-zA-Z0-9_-]+',a.take):raise ValueError('take')
    j=a.job;d=j/'run'/a.take;w=read(j/'in/words.json')
    (j/'in/word_choices.txt').write_text(table(w),encoding='utf8')
    if not (d/'plan.json').exists():print('READ in/word_choices.txt');return
    plan=read(d/'plan.json');issues=review(plan,w)
    if a.verify:
        asr=''.join(z[2] for z in read(a.verify))
        expected=''.join(z[2] for z in plan['lines'])
        x,y=map(norm,(expected,asr))
        glossary=j/'in/glossary.json'
        applied=[]
        if glossary.exists():
            for heard,want in read(glossary).items():
                if heard and want and heard in y and want in x and len(heard)==len(want):
                    applied.append([heard,want]);y=y.replace(heard,want)
        diffs=[dict(want=x[i:k],heard=y[b:e],context=x[max(0,i-6):k+6]) for tag,i,k,b,e in SequenceMatcher(None,x,y,autojunk=False).get_opcodes() if tag!='equal']
        write(d/'verification.json',dict(transcript=asr,glossary=applied,differences=diffs))
        print(asr,diffs)
        if diffs:issues.append('复转写有差异，请对照 verification.json 核对同音字、残字或漏词')
    msg=json.dumps(plan,ensure_ascii=False)+'\n自动审片结果\n'+'\n'.join(issues)
    (d/'feedback.txt').write_text(msg,encoding='utf8')
    print(issues)
    if issues:sys.exit(2)
    if a.compile:
        from align_words import align
        units,report=align(w,plan['lines'],read(j/'in/source.json'))
        write(d/'alignment.json',report);write(d/'units.json',units)
if __name__=='__main__':main()
