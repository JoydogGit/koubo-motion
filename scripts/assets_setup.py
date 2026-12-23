"""Fetch missing runtime assets only. Do not replace existing user files."""
import hashlib,json,shutil,sys,urllib.request,uuid
from pathlib import Path

runtime=Path.home()/'.dsh/koubo-runtime'
cfg=json.loads((runtime/'local.json').read_text('utf-8-sig'))
def fetch(url,path,sha):
    if path.is_file():return
    path.parent.mkdir(parents=True,exist_ok=True)
    tmp=path.with_name(uuid.uuid4().hex+'.part')
    try:
        print('Downloading',path.name,flush=True)
        with urllib.request.urlopen(url,timeout=90) as response,tmp.open('xb') as out:
            shutil.copyfileobj(response,out)
        if hashlib.sha256(tmp.read_bytes()).hexdigest()!=sha:raise ValueError('Unexpected file hash: '+url)
        tmp.rename(path)
    finally:tmp.unlink(missing_ok=True)
fetch('https://raw.githubusercontent.com/google/fonts/main/ofl/notosanssc/NotoSansSC%5Bwght%5D.ttf',
      runtime/'NotoSansSC-VF.ttf','a3041811a78c361b1de50f953c805e0244951c21c5bd412f7232ef0d899af0da')
fetch('https://storage.googleapis.com/mediapipe-models/image_segmenter/selfie_segmenter/float16/latest/selfie_segmenter.tflite',
      Path(cfg['model']),'191ac9529ae506ee0beefa6b2c945a172dab9d07d1e802a290a4e4038226658b')
folder=Path.home()/'.cache/whisper-models/large-v3'
names=['config.json','model.bin','tokenizer.json','vocabulary.json','preprocessor_config.json']
missing=[n for n in names if not (folder/n).is_file()]
if missing:
    sys.path.append(cfg['libs'])
    from huggingface_hub import snapshot_download
    snapshot_download('Systran/faster-whisper-large-v3',local_dir=folder,allow_patterns=missing)
