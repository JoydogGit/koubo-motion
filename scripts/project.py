"""Two local stages. The hosting DSH session supplies the JSON decision in between."""
from pathlib import Path
import argparse,json,os,re,subprocess as sp,sys,shutil,time,uuid
from fractions import Fraction
S=Path(__file__).resolve().parent
R=Path.home()/'.dsh/koubo-runtime'
def read(f):return json.loads(f.read_text('utf-8-sig'))
def save(f,obj):f.write_text(json.dumps(obj,ensure_ascii=False,indent=2),encoding='utf8')
cfg=read(R/'local.json')
def run(*args):
    sp.run([str(x) for x in args],check=True,env=dict(os.environ,PYTHONUTF8='1'))
def py(script,*args):run(cfg['python'],S/script,*args)
def probe(src):
    return json.loads(sp.check_output(['ffprobe','-v','error','-show_streams','-of','json',src]))
def normalize(src,j):
    streams=probe(src)['streams']
    v=next(x for x in streams if x['codec_type']=='video')
    if not any(x['codec_type']=='audio' for x in streams):raise ValueError('原片没有音轨')
    rot=next((x['rotation'] for x in v.get('side_data_list',[]) if 'rotation' in x),0)
    w,h=v['width'],v['height']
    if rot%180:w,h=h,w
    if abs(w/h-9/16)>.025:raise ValueError('仅接近 9:16 的竖屏。请先确认横片或其他比例的构图。')
    if v.get('color_transfer') in ('smpte2084','arib-std-b67'):raise ValueError('HDR 需要先确定转换方式。')
    if not rot and w==544 and h==960 and v['avg_frame_rate']==v['r_frame_rate']=='24/1' and v['codec_name']=='h264' and src.suffix.lower()=='.mp4':return src,True
    f=j/'input24.mp4'
    run('ffmpeg','-v','error','-n','-i',src,'-map','0:v:0','-map','0:a:0','-vf','setpts=PTS-STARTPTS,fps=24,scale=1080:1920:force_original_aspect_ratio=decrease:force_divisible_by=2,pad=1080:1920:(ow-iw)/2:(oh-ih)/2,setsar=1','-c:v','libx264','-preset','veryfast','-crf','15','-pix_fmt','yuv420p','-af','aresample=async=1:first_pts=0','-c:a','aac','-b:a','256k','-ar','48000',f)
    return f,False
p=argparse.ArgumentParser()
sub=p.add_subparsers(dest='mode',required=True)
q=sub.add_parser('prepare');q.add_argument('video',type=Path);q.add_argument('--job',type=Path);q.add_argument('--start',type=float,default=0);q.add_argument('--end',type=float);q.add_argument('--cpu',action='store_true')
q=sub.add_parser('draft');q.add_argument('--inline-focus',action='store_true');q.add_argument('job',type=Path);q.add_argument('--take',default='main');q.add_argument('--name');q.add_argument('--theme',choices=['gold','mint','ice'],default='gold');q.add_argument('--density',choices=['normal','light','plain'],default='normal');q.add_argument('--min',type=float,default=30);q.add_argument('--max',type=float,default=40);q.add_argument('--install',action='store_true');q.add_argument('--root',type=Path);q.add_argument('--graphics',choices=['native','foil'],default='native')
a=p.parse_args()
if a.mode=='prepare':
    src=a.video.resolve(strict=True)
    job=(a.job or Path(cfg['jobs'])/(time.strftime('%Y%m%d_%H%M%S')+'_'+uuid.uuid4().hex[:5])).resolve()
    job.mkdir(parents=True,exist_ok=False)
    print('JOB',job,flush=True)
    f,original=normalize(src,job)
    save(job/'original.json',dict(file=str(src),original=original,cpu=a.cpu))
    py('transcribe.py',f,job,'--start',a.start,'--libs',cfg['libs'],*(['--end',a.end] if a.end else []),*(['--cpu'] if a.cpu else []))
    py('phrases.py',job)
    py('self_review.py',job)
    (job/'run/main').mkdir(parents=True)
    print('READ',job/'in/word_choices.txt','WRITE',job/'run/main/plan.json')
    sys.exit()
job=a.job.resolve()
if not re.fullmatch('[a-zA-Z0-9_-]+',a.take):raise ValueError('take')
plan=read(job/'run'/a.take/'plan.json')
name=re.sub(r'[<>:"/\\|?*\x00-\x1f]','_',a.name or 'DSH_'+plan['title'][0])[:48].strip(' .')
if not name or (os.path.isreserved(name) if hasattr(os.path,'isreserved') else Path(name).is_reserved()):raise ValueError('草稿名无效')
root=(a.root or Path(cfg['root'])).resolve()
if a.install and not root.is_dir():raise ValueError('找不到剪映草稿目录')
while (root/name).exists():name=name+'_'+uuid.uuid4().hex[:4]
v=job/'exports'/(time.strftime('%Y%m%d_%H%M%S')+'_'+uuid.uuid4().hex[:6])
print('EXPORT',v,flush=True)
(v/'in').mkdir(parents=True)
(v/'run/main').mkdir(parents=True)
shutil.copy2(job/'in/source.json',v/'in/source.json')
if 'lines' in plan:
    py('audit.py',job,'--take',a.take,'--min',a.min,'--max',a.max)
    shutil.copy2(job/'run'/a.take/'units.json',v/'run/main/units.json')
else:shutil.copy2(job/'in/units.json',v/'in/units.json')
src=Path(read(v/'in/source.json')['source']).resolve(strict=True)
stream=next(x for x in probe(src)['streams'] if x['codec_type']=='video')
original=(stream['width'],stream['height'])==(544,960)
if (not original and (stream['width'],stream['height'])!=(1080,1920)) or Fraction(stream['avg_frame_rate'])!=24:raise ValueError('先执行 prepare 转为标准视频')
if a.density=='plain':plan['effects']=[]
if a.density=='light':plan['effects']=[e for e in plan['effects'] if e[0] in ('circle','steps')][:2]
save(v/'run/main/plan.json',plan)
save(v/'settings.json',dict(cfg,inline_focus=a.inline_focus,name=name,graphics=a.graphics,theme=a.theme,density=a.density,install=a.install,root=str(root),fit=544/540 if original else 1,original=original))
py('build.py',v,'main','draft','--min',a.min,'--max',a.max)
py('audio.py',v)
py('jianying.py',v)
