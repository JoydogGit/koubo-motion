"""Read-only checks for a local DSH installation. Does not call a model."""
from pathlib import Path
import json, shutil, subprocess, sys
root = Path(__file__).resolve().parents[1]
runtime = Path.home() / '.dsh/koubo-runtime'
missing = []

def check(name, ok):
    print('[OK]' if ok else '[MISSING]', name)
    if not ok:
        missing.append(name)

for file in ('SKILL.md', 'scripts/project.py', 'scripts/jianying.py', 'scripts/build.py',
             'scripts/phrases.py', 'scripts/audio.py', 'scripts/transcribe.py'):
    check(file, (root / file).is_file())
for tool in ('ffmpeg', 'ffprobe'):
    check(tool, shutil.which(tool))
config = runtime / 'local.json'
check('local.json', config.is_file())
if not config.is_file():
    sys.exit('See README.md to set up ~/.dsh/koubo-runtime/local.json')
cfg = json.loads(config.read_text(encoding='utf-8-sig'))
for field in ('python', 'matte', 'model'):
    check(field, bool(cfg.get(field)) and Path(cfg[field]).is_file())
for field in ('lib', 'libs', 'root'):
    check(field, bool(cfg.get(field)) and Path(cfg[field]).is_dir())
check('jobs path configured', bool(cfg.get('jobs')))
for file in ('model.bin', 'config.json', 'tokenizer.json'):
    check('large-v3/' + file, (Path.home() / '.cache/whisper-models/large-v3' / file).is_file())
if 'python' not in missing:
    for label, code in [
        ('editor dependencies', "import sys; sys.path.append(sys.argv[1]); import cv2, numpy, scipy, soundfile, mediapipe, pyJianYingDraft"),
        ('transcription dependencies', "import sys; sys.path.insert(0,sys.argv[2]); import faster_whisper"),
    ]:
        proc = subprocess.run([cfg['python'], '-B', '-c', code, cfg.get('lib',''), cfg.get('libs','')],
                              capture_output=True, timeout=90)
        check(label, proc.returncode == 0)
        if proc.returncode and proc.stderr:
            print(proc.stderr.decode(errors='replace').splitlines()[-1][:200])
if missing:
    sys.exit('Check README.md before creating a draft.')
print('Runtime checks passed. No video processed or draft installed.')
