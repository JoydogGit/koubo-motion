"""Synthetic, non-client integration test. No model, network or draft installation."""
import sys,subprocess as sp,json,tempfile
from pathlib import Path
import numpy as np
from PIL import Image
S=Path(__file__).resolve().parents[1]/'scripts'
sys.path.insert(0,str(S))
from self_review import write, read
import motion,foley
job=Path(tempfile.mkdtemp(prefix='koubo-demo-'))
print('JOB',job,flush=True)
(job/'in').mkdir();(job/'run/main').mkdir(parents=True)
labels=['开始记录','灵感闪过','再听一次','一锤定音','留意细节','点亮瞬间','重新出发']
kinds=['typewriter','trail','echo','stamp','ring','hero_spark','native']
sounds=['tick','whoosh','wave','thump','pop','sparkle','chime']
n=len(labels)
y,x=np.mgrid[0:960,0:544];v=np.exp(-((x-140)**2+(y-380)**2)/160000)
im=np.stack([14+22*v,18+26*v,30+30*v],axis=2)+np.random.default_rng(1).standard_normal((960,544,1))*1.8
Image.fromarray(im.astype('uint8')).save(job/'bg.png')
src=job/'test.mp4'
sp.run(['ffmpeg','-v','error','-loop','1','-framerate','24','-i',job/'bg.png','-f','lavfi','-i','sine=frequency=180:sample_rate=48000','-af',"volume='if(lt(mod(t,2),0.23),0.45,0)':eval=frame",'-t',str(n*2),'-pix_fmt','yuv420p','-c:v','libx264','-preset','ultrafast','-c:a','aac',src],check=True)
write(job/'in/source.json',dict(source=str(src),start=0,end=n*2))
write(job/'in/words.json',[[i*2,i*2+1.9,'现在'+t,1]for i,t in enumerate(labels)])
plan=dict(lines=[[i+1,i+1,'现在'+t]for i,t in enumerate(labels)],highlights=[dict(line=i+1,text=t,kind=kinds[i],sound=sounds[i],y=850)for i,t in enumerate(labels)],bounds={str(i+1):[i*48,i*48+48]for i in range(n)},target_frames=n*48)
write(job/'run/main/plan.json',plan)
sp.run([sys.executable,S/'commercial.py',job],check=True)
v=next((job/'exports').iterdir())
p=read(next(v.glob('剪映工程/*/draft_content.json')))
tracks={t['name']:t['segments'] for t in p['tracks']}
assert len(tracks['普通字幕'])==n and len(tracks['独立重点字'])==1 and len(tracks['独立动效'])==n-1
assert len(tracks['音效1'])==n
assert len({s['material_id']for t in tracks.values()for s in t})==sum(map(len,tracks.values()))
plain=[json.loads(t['content']) for t in p['materials']['texts']]
assert all(len(c['styles'])==1 for c in plain)
assert all('现在'+t in [c['text'] for c in plain] for t in labels)
assert p['duration']==2*n*1000000
for kind in sorted(motion.KINDS):
    draw=motion.animator(kind,'精彩瞬间',32,24)
    assert draw(6).getbbox() and draw(6).tobytes()!=draw(17).tobytes(),kind
print('PASS',v/'preview.mp4')
