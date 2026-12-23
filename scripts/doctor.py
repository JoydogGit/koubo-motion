"""Probe the configured interpreter without calling a model or changing settings."""
from pathlib import Path
import json,shutil,subprocess,sys,re
skill=Path(__file__).resolve().parents[1]
runtime=Path.home()/'.dsh/koubo-runtime'
missing=[]
def check(name,ok):
    print('[OK]' if ok else '[MISSING]',name)
    if not ok:missing.append(name)
def command(*args):
    return subprocess.check_output(args,stderr=subprocess.STDOUT).decode(errors='replace')
config=runtime/'local.json'
if not config.is_file():sys.exit('Run scripts/setup.ps1 first.')
cfg=json.loads(config.read_text(encoding='utf-8-sig'))
py=cfg['python']
if not Path(py).is_file():sys.exit('Repair configured Python path.')
for label,code in [
    ('editor dependencies',"import sys;sys.path.append(sys.argv[1]);import cv2,numpy,scipy,soundfile,PIL;from mediapipe.tasks.python import vision;from pyJianYingDraft import TrackSpec,TextSegment"),
    ('transcription dependencies',"import sys;sys.path.insert(0,sys.argv[2]);import faster_whisper,huggingface_hub"),
]:
    proc=subprocess.run([py,'-B','-c',code,cfg['lib'],cfg['libs']],capture_output=True,timeout=120)
    check(label,proc.returncode==0)
    if proc.returncode:print(proc.stderr.decode(errors='replace')[-450:])
if '--packages-only' in sys.argv:sys.exit(int(bool(missing)))
for f in ('SKILL.md','scripts/commercial.py','scripts/motion.py','scripts/ornaments.py','scripts/foley.py','scripts/project.py','scripts/jianying.py','scripts/transcribe.py','references/commercial.md'):
    check(f,(skill/f).is_file())
for name in ('matte','model'):check(name,Path(cfg[name]).is_file())
for name in ('lib','libs','root'):check(name,Path(cfg[name]).is_dir())
check('jobs',bool(cfg.get('jobs')))
for f in ('model.bin','config.json','tokenizer.json','vocabulary.json','preprocessor_config.json'):
    path=Path.home()/'.cache/whisper-models/large-v3'/f
    check('large-v3/'+f,path.is_file() and path.stat().st_size>(3000000000 if f=='model.bin' else 0))
check('variable CJK font',subprocess.call([py,'-B','-c','from PIL import ImageFont;import sys;ImageFont.truetype(sys.argv[1],64).set_variation_by_axes([820])',runtime/'NotoSansSC-VF.ttf'])==0)
for tool in ('ffmpeg','ffprobe'):check(tool,shutil.which(tool))
if shutil.which('ffmpeg'):
    version=command('ffmpeg','-version').splitlines()[0]
    match=re.search(r'version (?:n)?(\d+)',version)
    check('FFmpeg 7+ '+version,bool(match and int(match[1])>=7))
    enc=command('ffmpeg','-hide_banner','-encoders')
    for key in ('prores_ks','libx264','aac'):check(key,key in enc)
    check('libass',bool(re.search(r'\sass\s',command('ffmpeg','-hide_banner','-filters'))))
if missing:sys.exit('Check README.md before creating a draft.')
print('Runtime OK. No model calls or draft changes.')
