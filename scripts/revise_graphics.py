"""Regenerate changed overlays from our own export snapshot. Never read a live editor project."""
from pathlib import Path
import argparse,json,shutil,time,uuid,subprocess as sp,re
from graphic_layer import render
from caption_text import plain
def read(f):return json.loads(f.read_text('utf-8-sig'))
def write(f,v):f.write_text(json.dumps(v,ensure_ascii=False,indent=2),encoding='utf8')
def main():
    p=argparse.ArgumentParser()
    p.add_argument('export',type=Path);p.add_argument('recipe',type=Path)
    p.add_argument('--name',required=True);p.add_argument('--install',action='store_true')
    a=p.parse_args();v=a.export.resolve();name=a.name
    if not re.fullmatch(r'[\w\u4e00-\u9fff -]{1,48}',name) or not name.strip() or Path(name).is_reserved():raise ValueError('草稿名称无效')
    cfg=read(v/'settings.json');root=Path(cfg['root'])
    if a.install and (not root.is_dir() or (root/name).exists()):raise FileExistsError(root/name)
    src=v/'剪映工程'/cfg['name']
    if src.resolve().parent!=(v/'剪映工程').resolve():raise ValueError('需要导出快照')
    data=read(src/'draft_content.json');meta=read(src/'draft_meta_info.json')
    prev=read(v/'花字配方.json');new=read(a.recipe)
    if len(new)!=len(prev):raise ValueError('增减特效请重建时间线')
    todo=[]
    for i,(x,y) in enumerate(zip(prev,new)):
        y['label']=plain(y['label'])
        if x==y:continue
        if any(y.get(k)!=x[k] for k in ('start','end','kind','at')):raise ValueError('改时长请重建时间线')
        if x['kind']=='people':
            if not 0<=y['left']<=y['label']<=100 or not y['label']:raise ValueError('人数超限')
        elif x['kind'] in ('chat','steps'):
            if not isinstance(y['label'],list) or len(y['label'])!=len(x['at']) or not all(isinstance(z,str) and 0<len(z)<=10 for z in y['label']):raise ValueError('卡片文案')
        elif not isinstance(y['label'],str) or not 0<len(y['label'])<=6:raise ValueError('大字文案')
        todo.append(i)
    if not todo:raise ValueError('配方没有变化')
    out=v/'revisions'/uuid.uuid4().hex[:10]
    media=out/'剪映素材';media.mkdir(parents=True)
    for i in todo:
        m,=[m for m in data['materials']['videos'] if m['material_name'].startswith(f'FX{i:02d}_')]
        file=media/Path(m['path']).name
        render(new[i],file)
        info=json.loads(sp.check_output(['ffprobe','-v','error','-show_streams','-of','json',file]))['streams'][0]
        if 'yuva' not in info['pix_fmt'] or int(info['nb_frames'])!=new[i]['end']-new[i]['start']:raise ValueError('透明度或帧数异常')
        m['path']=str(file)
    for k in ('videos','audios'):
        for m in data['materials'][k]:
            if not Path(m['path']).is_file():raise FileNotFoundError(m['path'])
    dst=out/'剪映工程'/name;dst.mkdir(parents=True)
    uid=str(uuid.uuid4()).upper();now=int(time.time()*1e6);data['id']=uid
    meta.update(draft_id=uid,draft_name=name,draft_fold_path=(root/name).as_posix(),tm_draft_create=now,tm_draft_modified=now)
    cfg.update(name=name,install=a.install)
    write(dst/'draft_content.json',data);write(dst/'draft_meta_info.json',meta)
    shutil.copy2(src/'draft_cover.jpg',dst/'draft_cover.jpg')
    write(out/'settings.json',cfg);write(out/'花字配方.json',new)
    if a.install:shutil.copytree(dst,root/name)
    print('CHANGED',todo,'EXPORT',out)
if __name__=='__main__':main()
