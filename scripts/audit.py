"""Local preflight and dialogue re-transcription, no remote calls."""
from pathlib import Path
import argparse,sys,subprocess as sp,json,re,uuid
s=Path(__file__).resolve().parent
p=argparse.ArgumentParser()
p.add_argument('job',type=Path);p.add_argument('--take',default='main')
p.add_argument('--min',default='30');p.add_argument('--max',default='40')
a=p.parse_args();j=a.job.resolve()
if not re.fullmatch('[a-zA-Z0-9_-]+',a.take):raise ValueError('take')
def run(name,*args):
    code=sp.call([sys.executable,s/name,*args])
    if code:raise SystemExit(code)
run('self_review.py',j,'--take',a.take,'--compile')
d=j/'run'/a.take
q=d/('qc_'+uuid.uuid4().hex[:8])
import shutil
(q/'in').mkdir(parents=True);(q/'run/main').mkdir(parents=True)
shutil.copy2(j/'in/source.json',q/'in/source.json')
for f in ['plan.json','units.json']:shutil.copy2(d/f,q/'run/main'/f)
run('build.py',q,'main','draft','--min',a.min,'--max',a.max)
run('audio.py',q)
run('review_cuts.py',q)
run('visual_cuts.py',q)
print('Low confidence lines',[r['id'] for r in json.loads((d/'alignment.json').read_text('utf8')) if r['check']])
cfg=json.loads((Path.home()/'.dsh/koubo-runtime/local.json').read_text('utf-8-sig'))
print('QC',q,flush=True)
run('transcribe.py',q/'cache/dialogue.wav',q/'heard','--libs',cfg['libs'],*(['--cpu'] if (j/'original.json').exists() and json.loads((j/'original.json').read_text('utf8')).get('cpu') else []))
run('self_review.py',j,'--take',a.take,'--verify',q/'heard/in/words.json')
