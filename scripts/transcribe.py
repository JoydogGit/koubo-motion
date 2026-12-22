"""Local-only Chinese transcription with original-source timecodes. Keeps retakes."""
import os, sys, json, argparse, subprocess as sp, re
from pathlib import Path
p=argparse.ArgumentParser()
p.add_argument('video',type=Path); p.add_argument('job',type=Path)
p.add_argument('--start',type=float,default=0);p.add_argument('--end',type=float)
p.add_argument('--model',type=Path,default=Path.home()/'.cache/whisper-models/large-v3')
p.add_argument('--libs',type=Path);p.add_argument('--cpu',action='store_true')
a=p.parse_args()
if a.libs:
    sys.path.insert(0,str(a.libs.resolve()))
    dirs=[str(x.resolve()) for x in (a.libs/'nvidia').glob('*/bin')]
    os.environ['PATH']=os.pathsep.join(dirs+[os.environ['PATH']])
    if os.name=='nt':dllpaths=[os.add_dll_directory(x) for x in dirs]
import numpy as np
from faster_whisper import WhisperModel
d=a.job/'in';d.mkdir(parents=True,exist_ok=True)
if (d/'words.json').exists():raise SystemExit('Existing transcript. Choose a new job.')
cmd=['ffmpeg','-v','error','-ss',str(a.start),'-i',str(a.video)]
if a.end:cmd+=['-t',str(a.end-a.start)]
pcm=np.frombuffer(sp.check_output(cmd+['-vn','-ac','1','-ar','16000','-f','f32le','-']),dtype='<f4').copy()
engine=WhisperModel(str(a.model),device='cpu' if a.cpu else 'cuda',compute_type='int8' if a.cpu else 'float16',local_files_only=True,cpu_threads=6)
segs,info=engine.transcribe(pcm,language='zh',beam_size=5,word_timestamps=True,condition_on_previous_text=False,initial_prompt='以下是简体中文口播的逐字稿，包括重说和停顿。',vad_filter=True,vad_parameters=dict(min_silence_duration_ms=420,speech_pad_ms=180))
out=[]
for s in segs:
    words=[[round(w.start+a.start,3),round(w.end+a.start,3),w.word.strip(),round(w.probability,2)] for w in s.words]
    out+=words
    print(round(s.start+a.start,2),round(s.end+a.start,2),s.text,flush=True)
if not out:raise ValueError('Empty audio or recognition failed')
(d/'words.json').write_text(json.dumps(out,ensure_ascii=False),encoding='utf8')
(d/'source.json').write_text(json.dumps(dict(source=str(a.video.resolve()),start=a.start,end=a.start+len(pcm)/16000,model=a.model.name),ensure_ascii=False),encoding='utf8')
