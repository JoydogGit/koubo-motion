"""Compile numbered source ranges to one local V02 film. Run from the runtime directory."""
from pathlib import Path
import sys,json,shutil,subprocess as sp,argparse,importlib.util
here=Path(__file__).resolve().parent
p=argparse.ArgumentParser()
p.add_argument('job',type=Path);p.add_argument('take')
p.add_argument('mode',choices=['draft','plan','prep','check','full','mux'])
p.add_argument('--modules',type=Path,default=Path('src/v02/node_modules'))
p.add_argument('--font',type=Path,default=Path('assets/fonts/NotoSansSC-VF.ttf'))
p.add_argument('--model',type=Path,default=Path('out/cache/v02/selfie_segmenter.tflite'))
p.add_argument('--matte',type=Path,default=here/'portrait.py')
p.add_argument('--min',type=float,default=30);p.add_argument('--max',type=float,default=40)
a=p.parse_args(); job=a.job.resolve()
def read(f):return json.loads((job/f).read_text('utf-8-sig'))
def run(*args):sp.run(args,check=True)
plan=read('run/'+a.take+'/plan.json');src=Path(read('in/source.json')['source'])
from caption_text import clean,plain
word_mode='lines' in plan
uf='run/'+a.take+'/units.json' if word_mode else 'in/units.json'
units={u['id']:dict(u,text=clean(u['text'])) for u in read(uf)}
plan['title']=plain(plan['title'])
plan['effects']=plain(plan['effects'])
plan['focus']=plain(plan['focus'])
cache=job/'cache';d=cache/'public';eng=job/'engine'
d.mkdir(exist_ok=True,parents=True);eng.mkdir(exist_ok=True)
title=plan['title']
assert len(title)==3 and all(type(x)==str and x for x in title) and len(title[0])<=9 and len(''.join(title[1:]))<=9 and len(title[2])<=6,'title length'
cues=[];by={};motion=[];clips=[];effects=[]
focus=dict(plan['focus'])
for lo,hi,shot in plan['cuts']:
    assert lo<=hi
    base=len(motion)
    for i in range(lo,hi+1):
        assert i not in by
        v=units[i];l,r=v['l'],v['r'];s=len(motion)
        if not word_mode and a.mode!='draft' and i==max(units) and i==plan['cuts'][-1][1]:r=min(r+10,int(read('in/source.json')['end']*24))
        n=r-l
        assert n>0
        if clips and clips[-1][1]==l and (a.mode!='draft' or i!=lo):clips[-1][1]=r
        else:clips.append([l,r,s])
        t=v['text'];w=focus.get(i)
        if w:assert w in t and 2<=len(w)<=6
        q=dict(id=i,start=s,end=s+n,text=t.replace(w,'*'+w+'*',1) if w else t,accent=s+round(t.index(w)*(n-4)/len(t)) if w else s)
        cues.append(q);by[i]=q
        motion.extend(range(l,r))
    continuous=base>0 and motion[base-1][0]+1==motion[base]
    for j in range(base,len(motion)):
        x=(j-base)/max(1,len(motion)-base-1)
        z,dz={'中':(1.055,.021),'近':(1.162,.026),'推':(1.08,.127)}[shot]
        z+=dz*x*x*(3-2*x)
        if continuous:
            k=min(1,(j-base)/12)
            z=motion[base-1][1]+(z-motion[base-1][1])*k*k*(3-2*k)
        motion[j]=[motion[j],round(z,6),min(543-270/z,282),.31]
assert set(focus)<=by.keys()
for kind,ids,label,*extra in plan['effects']:
    if kind in ('hero','circle'):
        assert label in units[ids]['text'] and 2<=len(label)<=(4 if kind=='hero' else 6)
        ids=[ids]
    elif kind in ('steps','chat'):
        assert 2<=len(ids)==len(label)<=3 and max(map(len,label))<=(8 if kind=='steps' else 10)
    else:assert kind=='people' and len(ids)==2 and 0<=extra[0]<label<=100
    at=[by[i]['start'] for i in ids]
    assert at==sorted(set(at)) and (not effects or at[0]>=effects[-1]['end'])
    end=by[ids[-1]]['end']
    assert end-at[0]>=({'circle':21,'hero':23}.get(kind,15))
    effects.append(dict(kind=kind,start=at[0],end=end,at=at,label=label,left=extra[0] if extra else 0))
    for q in cues:
        if at[0]<=q['start']<end:q['fx']=kind
if not word_mode and a.mode=='draft' and plan['cuts'][-1][1]==max(units):
    tail=min(10,int(read('in/source.json')['end']*24)-clips[-1][1],int(a.max*24)-len(motion))
    if tail>0:
        for i in range(tail):motion.append([motion[-1][0]+1,*motion[-1][1:]])
        clips[-1][1]+=tail;cues[-1]['end']+=tail
        if effects and effects[-1]['end']==len(motion)-tail:effects[-1]['end']+=tail
N=len(motion);print(N,N/24,clips,flush=True)
assert a.min<=N/24<=a.max
track=dict(title=title,cues=cues,motion=motion,effects=effects,clips=clips)
track['soft_out']=[u['r'] for u in units.values() if u.get('soft_out')]
data=json.dumps(track,ensure_ascii=False)
def tc(f):
    s,m=divmod(round(f*1000/24),1000)
    return f'{s//3600:02}:{s//60%60:02}:{s%60:02},{m:03}'
(job/'dialogue.srt').write_text(''.join(f"{i}\n{tc(q['start'])} --> {tc(q['end'])}\n{q['text'].replace('*','')}\n\n" for i,q in enumerate(cues,1)),encoding='utf-8-sig')
if a.mode=='plan':sys.exit()
if a.mode=='draft':
    (eng/'timeline.json').write_text(data,encoding='utf8')
    sys.exit()
if a.mode=='prep':
    (eng/'timeline.json').write_text(data,encoding='utf8')
    shutil.copy2(a.font,d/'noto.ttf')
    if not (eng/'node_modules').exists():
        assert a.modules.is_dir()
        run('node','-e',"require('fs').symlinkSync(process.argv[1],process.argv[2],'junction')",a.modules.resolve(),eng/'node_modules')
    for l,r,s in clips:
        run('ffmpeg','-v','error','-y','-ss',str(l/24),'-i',src,'-frames:v',str(r-l),'-vf','scale=in_color_matrix=bt709:out_range=full,format=rgb24','-threads','4','-compression_level','2','-start_number',str(s),d/'f%04d.png')
    for e in effects:
        if e['kind']!='hero':continue
        spec=importlib.util.spec_from_file_location('portrait',a.matte)
        mat=importlib.util.module_from_spec(spec);spec.loader.exec_module(mat)
        opt=mat.mp_vision.ImageSegmenterOptions(base_options=mat.mp_python.BaseOptions(model_asset_buffer=a.model.read_bytes()),output_category_mask=False,output_confidence_masks=True)
        s=e['start'];n=e['end']-s;l=motion[s][0]
        with mat.mp_vision.ImageSegmenter.create_from_options(opt) as seg:
            mat.matte_window(src,l/24,(l+n)/24,cache/'hair.mov',seg,fps=24)
        run('ffmpeg','-v','error','-y','-i',cache/'hair.mov','-vf','alphaextract','-start_number',str(s),d/'matte%04d.png')
        assert all((d/f'matte{i:04}.png').exists() for i in range(s,s+n))
    sys.exit()
assert (eng/'timeline.json').read_text('utf8')==data,'Run prep for this plan'
if a.mode in ('check','full'):
    shutil.copytree(here/'render',eng,dirs_exist_ok=True,ignore=shutil.ignore_patterns('node_modules'))
    picks=sorted({min(N-1,q['start']+min(18,(q['end']-q['start'])//2)) for q in cues})
    run('node',eng/'render.cjs',a.mode,*([str(f) for f in picks] if a.mode=='check' else []))
    if a.mode=='check':sys.exit()
for i in range(N):
    assert (cache/f'images/r{i:04}.png').stat().st_size>8000
run('ffmpeg','-v','error','-y','-framerate','24','-start_number','0','-i',cache/'images/r%04d.png','-i',cache/'master.wav','-vf','scale=out_color_matrix=bt709:flags=lanczos,format=yuv420p','-color_primaries','bt709','-color_trc','bt709','-colorspace','bt709','-c:v','libx264','-threads','10','-crf','15','-preset','fast','-maxrate','14M','-bufsize','22M','-c:a','aac','-b:a','256k','-ar','48000','-t',str(N/24),'-movflags','+faststart',job/'sample.mp4')
