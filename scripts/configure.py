"""Create a local config for a fresh install only. Never overwrite the user's settings."""
import argparse, json, sys
from pathlib import Path
p=argparse.ArgumentParser()
p.add_argument('--root',type=Path,required=True,help='Existing Jianying draft directory')
p.add_argument('--jobs',type=Path,default=Path.home()/'Videos/koubo-jobs')
args=p.parse_args()
if not args.root.is_dir():
    p.error('Open Jianying first and supply the actual draft directory')
runtime=Path.home()/'.dsh/koubo-runtime'
runtime.mkdir(parents=True,exist_ok=True)
cfg=runtime/'local.json'
if cfg.exists():
    sys.exit('Existing local.json preserved. Run doctor.py to check it.')
lib=Path(sys.prefix)/'Lib/site-packages'
values=dict(python=sys.executable,lib=lib,libs=lib,root=args.root.resolve(),
            jobs=args.jobs.resolve(),matte=Path(__file__).resolve().with_name('portrait.py'),
            model=runtime/'selfie_segmenter.tflite')
with cfg.open('x',encoding='utf8') as f:
    json.dump(values,f,default=str,ensure_ascii=False,indent=2)
print(cfg)
