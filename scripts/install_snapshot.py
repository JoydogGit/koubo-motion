"""Install only an intact commercial export in a new folder. Never overwrite drafts."""
import sys,json,shutil,uuid,re
from pathlib import Path
from self_review import read,write

def install(v):
    v=v.resolve(strict=True)
    root=Path(read(Path.home()/'.dsh/koubo-runtime/local.json')['root']).resolve(strict=True)
    audit=read(v/'audit.json')
    paths=list((v/'剪映工程').glob('*/draft_content.json'))
    if len(paths)!=1 or not (v/'preview.mp4').is_file():raise ValueError('Expected one complete export')
    src=paths[0].parent
    if src.is_symlink() or src.resolve().parent!=(v/'剪映工程').resolve():raise ValueError(src)
    data=read(src/'draft_content.json')
    meta=read(src/'draft_meta_info.json')
    if not re.fullmatch(r'[\w -]{1,64}',src.name) or data['duration']!=round(audit['frames']*1000000/24):raise ValueError('Snapshot mismatch')
    for key in ('videos','audios'):
        for item in data['materials'][key]:
            if not Path(item['path']).is_file():raise FileNotFoundError(item['path'])
    dest=root/src.name
    while dest.exists():dest=root/(src.name+'_'+uuid.uuid4().hex[:6])
    uid=str(uuid.uuid4()).upper()
    data.update(id=uid)
    meta.update(draft_id=uid,draft_name=dest.name,draft_fold_path=dest.as_posix(),draft_root_path=root.as_posix())
    stage=v/('install_'+uuid.uuid4().hex)
    stage.mkdir()
    write(stage/'draft_content.json',data)
    write(stage/'draft_meta_info.json',meta)
    shutil.copyfile(src/'draft_cover.jpg',stage/'draft_cover.jpg')
    shutil.copytree(stage,dest)
    print('DRAFT',dest)
if __name__=='__main__':install(Path(sys.argv[1]))
