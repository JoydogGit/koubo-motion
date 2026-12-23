"""Render one source-ordered commercial cut. All plan times are normalized 24 fps."""
import argparse,json,sys,subprocess as sp,shutil,time,uuid,re
from pathlib import Path
import numpy as np
import soundfile as sf
import foley,motion,review_cuts,visual_cuts
from caption_text import clean
from align_words import align
from self_review import review,read,write,norm

FPS=24
SAMPLES=48000//FPS
SOUNDS={k[2:]:v for k,v in vars(foley).items() if k.startswith('s_')}
def us(f): return round(f*1000000/FPS)
def tc(f):
    t=round(f*100/FPS)
    return f'{t//360000}:{t//6000%60:02}:{t//100%60:02}.{t%100:02}'

def edit(plan,w,src):
    lines=plan['lines']
    if not lines or any(a[1]>=b[0] for a,b in zip(lines,lines[1:])):
        raise ValueError('需要原序且不重复的词号')
    issues=review(dict(lines=lines,cuts=[[1,len(lines),1]],effects=[]),w)
    units,report=align(w,lines,src)
    for key,pair in plan.get('bounds',{}).items():
        if not 1<=int(key)<=len(lines):raise ValueError(key)
        u=units[int(key)-1]
        u['l'],u['r']=pair
    cuts=[];cues=[];pos=0
    for i,u in enumerate(units,1):
        a,b=u['l'],u['r']
        if not (type(a)==type(b)==int and round(src['start']*FPS)<=a<b<=int(src['end']*FPS)) or (cuts and cuts[-1][1]>a):
            raise ValueError(f'第{i}行原片范围冲突，检查 bounds 与词号 {a}:{b}')
        if cuts and cuts[-1][1]==a:cuts[-1][1]=b
        else:cuts.append([a,b,pos])
        text=clean(u['text'])
        if not text or re.search(r'[\\{}\n\r★【】*]',text):raise ValueError(f'第{i}行需纯文本')
        if len(text)>16 or (b-a)<12:issues.append(f'第{i}行阅读时间或长度需复查')
        cues.append(dict(start=pos,end=pos+b-a,text=text,source=[a,b]))
        pos+=b-a
    if plan.get('target_frames',pos)!=pos:raise ValueError(f'实际 {pos} 帧，目标 {plan["target_frames"]}；请调整自然气口')
    fx=[]
    for effect in plan.get('highlights',[]):
        i=effect['line']
        if not 1<=i<=len(cues):raise ValueError(i)
        c=cues[i-1];label=clean(effect['text']);kind=effect.get('kind','native')
        if not 1<=len(label)<=16 or label not in c['text']:raise ValueError(f'第{i}行重点需来自原句')
        if kind not in motion.KINDS|{'native','custom'}:raise ValueError(kind)
        a,b,_=lines[i-1]
        prefix=norm(c['text'].split(label,1)[0])
        loc=a
        while loc<b and prefix:
            prefix=prefix[len(norm(w[loc-1][2])):];loc+=1
        onset=round(w[loc-1][0]*FPS)-c['source'][0]
        start=c['start']+effect.get('offset',max(0,min(onset,c['end']-c['start']-12)))
        end=start+effect.get('frames',c['end']-start)
        y=effect.get('y',310)
        sound=effect.get('sound','none')
        if sound not in SOUNDS.keys()|{'none'}:raise ValueError(sound)
        if not all(type(z)==int for z in (start,end,y)) or not c['start']<=start<end<=c['end'] or end-start<4 or not 280<=y<=1330:raise ValueError(effect)
        if kind=='chart' and not effect.get('illustration'):raise ValueError('chart 只作示意，需明确 illustration=true')
        fx.append(dict(effect,text=label,kind=kind,start=start,end=end,y=y,sound=sound))
    fx.sort(key=lambda e:e['start'])
    if any(a['end']>b['start'] for a,b in zip(fx,fx[1:])):raise ValueError('重点字时间冲突')
    return dict(clips=cuts,cues=cues,fx=fx,frames=pos,alignment=report,flags=issues)

def probe(path):
    return json.loads(sp.check_output(['ffprobe','-v','error','-show_streams','-of','json',path]))['streams']

def assets(job,v,t,src):
    cache=job/'motion_cache';cache.mkdir(exist_ok=True)
    x=np.frombuffer(sp.check_output(['ffmpeg','-v','error','-i',src,'-vn','-ac','1','-ar','48000','-f','f32le','-']),dtype='<f4')
    voice=np.zeros(t['frames']*SAMPLES,dtype=np.float32)
    for a,b,k in t['clips']:
        cut=x[a*SAMPLES:b*SAMPLES].copy()
        if len(cut)<(b-a)*SAMPLES-SAMPLES:raise ValueError('原声短于所选区间')
        cut[:144]*=np.linspace(0,1,144);cut[-144:]*=np.linspace(1,0,144)
        voice[k*SAMPLES:k*SAMPLES+len(cut)]=cut
    sf.write(v/'cache/dialogue.wav',voice,48000)
    busy=[]
    mix=voice.copy()
    for i,e in enumerate(t['fx']):
        n=e['end']-e['start'];kind=e['kind']
        if kind=='custom':
            f=(job/'custom'/e['file']).resolve(strict=True)
            if not f.is_relative_to((job/'custom').resolve()) or f.suffix.lower()!='.mov':raise ValueError(f)
            streams=probe(f)
            if len(streams)!=1:raise ValueError('custom must be a silent video')
            dest=v/f'custom_{i}.mov';shutil.copyfile(f,dest);f=dest
        elif kind!='native':f=motion.render(cache,kind,e['text'],n,FPS)
        if kind!='native':
            a=probe(f)[0]
            if (a['width'],a['height'],a['avg_frame_rate'],int(a['nb_frames']))!=(1080,560,'24/1',n) or not a['pix_fmt'].startswith(('yuva','rgba','gbrap')):raise ValueError(f)
            e['movie']=str(f)
        if e['sound']=='none':continue
        level=float(e.get('gain',.36))
        if not 0<=level<=1:raise ValueError(level)
        snd=SOUNDS[e['sound']]()*level
        start=e['start'];length=min(t['frames']-start,max(1,round(len(snd)/SAMPLES)))
        snd=np.pad(snd,(0,length*SAMPLES))[:length*SAMPLES]
        snd[-240:]*=np.linspace(1,0,240)
        path=v/f'sfx_{i:03}.wav';sf.write(path,snd,48000)
        mix[start*SAMPLES:(start+length)*SAMPLES]+=snd
        lane=next((j for j,r in enumerate(busy) if r<=start),len(busy))
        if lane==len(busy):busy.append(0)
        busy[lane]=start+length
        e.update(wav=str(path),lane=lane,length=length)
    t['gain']=min(1,.96/max(.001,float(np.max(np.abs(mix)))))
    sf.write(v/'mix.wav',mix*t['gain'],48000)

def draft(v,t,src,name,root):
    import pyJianYingDraft as j
    s=j.ScriptFile(1080,1920,FPS,True)
    refs={}
    def put(k,n,o):
        if n not in refs:refs[n]=s.append_track(j.TrackSpec(getattr(j.TrackType,k),n))
        s.add_segment(o,refs[n])
    def span(a,b):return j.Timerange(us(a),us(b)-us(a))
    m=j.VideoMaterial(str(src))
    for a,b,k in t['clips']:
        tm=span(k,k+b-a)
        put('video','口播',j.VideoSegment(m,tm,source_timerange=j.Timerange(us(a),tm.duration),volume=t['gain']))
    for e in t['fx']:
        a,b=e['start'],e['end']
        if 'movie' in e:
            mat=j.VideoMaterial(e['movie']);tm=span(a,b)
            put('video','独立动效',j.VideoSegment(mat,tm,source_timerange=j.Timerange(0,min(mat.duration,tm.duration)),clip_settings=j.ClipSettings(transform_y=1-e['y']/960),volume=0))
        if 'wav' in e:
            mat=j.AudioMaterial(e['wav']);tm=span(a,a+e['length'])
            put('audio','音效'+str(e['lane']+1),j.AudioSegment(mat,tm,source_timerange=j.Timerange(0,min(mat.duration,tm.duration)),volume=t['gain']))
    for accent,rows in [(False,t['cues']),(True,[e for e in t['fx'] if e['kind']=='native'])]:
        for e in rows:
            label=e['text'];a,b=e['start'],e['end']
            size=min(19 if accent else 10.4,134/len(label))
            e['px']=round(size*6.6)
            obj=j.TextSegment(label,span(a,b),font=j.FontType.金陵体,style=j.TextStyle(size=size,bold=True,align=1,color=(1,.78,.23) if accent else (1,.99,.96)),clip_settings=j.ClipSettings(transform_y=1-e.get('y',1520)/960),border=j.TextBorder(width=11,alpha=.7),shadow=j.TextShadow(alpha=.85))
            if accent and b-a>=9:
                for f,z in [(0,.8),(3,1.06),(7,1)]:obj.add_keyframe(j.KeyframeProperty.uniform_scale,us(f),z)
            put('text','独立重点字' if accent else '普通字幕',obj)
    data=json.loads(s.dumps())
    if data['duration']!=us(t['frames']):raise ValueError('草稿长度错误')
    for track in data['tracks']:
        pos=0
        for item in track['segments']:
            r=item['target_timerange']
            if r['start']<pos or r['duration']<=0:raise ValueError('同轨冲突')
            pos=r['start']+r['duration']
    home=v/'剪映工程';home.mkdir()
    j.DraftFolder(str(home)).create_draft(name,1080,1920,FPS,maintrack_adsorb=True)
    path=home/name
    meta=read(path/'draft_meta_info.json');now=int(time.time()*1e6)
    data['id']=str(uuid.uuid4()).upper()
    meta.update(draft_id=data['id'],draft_name=name,draft_fold_path=(root/name).as_posix(),draft_root_path=root.as_posix(),draft_cover='draft_cover.jpg',tm_duration=data['duration'],tm_draft_create=now,tm_draft_modified=now)
    write(path/'draft_content.json',data);write(path/'draft_meta_info.json',meta)
    return path

def preview(v,t,src,path):
    ass=r"""[Script Info]
ScriptType: v4.00+
PlayResX: 1080
PlayResY: 1920
ScaledBorderAndShadow: yes
[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: main,Microsoft YaHei,61,&H00F6FCFF,&H00FFFFFF,&H55080000,&H44000000,-1,0,0,0,100,100,1,0,1,3,4,5,0,0,0,1
[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    for e in t['cues']+[e for e in t['fx'] if e['kind']=='native']:
        style=r'{\pos(540,%d)\fs%d'%(e.get('y',1520),e['px'])
        if 'kind' in e:
            style+=r'\c&H38C7FF&'
            if e['end']-e['start']>=9:style+=r'\fscx80\fscy80\t(0,125,\fscx106\fscy106)\t(125,292,\fscx100\fscy100)'
        ass+=f"Dialogue: 0,{tc(e['start'])},{tc(e['end'])},main,,0,0,0,,"+style+'}'+e['text']+'\n'
    (v/'preview.ass').write_text(ass,'utf-8-sig')
    (v/'fonts').mkdir();shutil.copyfile(motion.FONT,v/'fonts'/motion.FONT.name)
    sel='+'.join(f'between(n,{a},{b-1})'for a,b,_ in t['clips'])
    filters=[f"[0:v]fps=24,select='{sel}',setpts=N/24/TB,scale=1080:1920,setsar=1[v0]"]
    cmd=['ffmpeg','-v','error','-n','-i',src,'-i','mix.wav']
    idx=0
    for e in t['fx']:
        if 'movie' not in e: continue
        cmd+=['-threads','1','-i',e['movie']]
        filters.append(f"[{idx+2}:v]fps=24,setpts=PTS-STARTPTS+{e['start']}/24/TB[f{idx}]")
        filters.append(f"[v{idx}][f{idx}]overlay=0:{e['y']-280}:eof_action=pass:repeatlast=0:enable='between(n,{e['start']},{e['end']-1})'[v{idx+1}]")
        idx+=1
    filters.append(f'[v{idx}]ass=preview.ass:fontsdir=fonts[out]')
    (v/'filters.txt').write_text(';\n'.join(filters),'utf8')
    sp.run(cmd+['-filter_complex_threads','3','-/filter_complex','filters.txt','-map','[out]','-map','1:a','-c:v','libx264','-preset','veryfast','-crf','17','-pix_fmt','yuv420p','-c:a','aac','-b:a','192k','-movflags','+faststart','preview.mp4'],cwd=v,check=True)
    video,audio=probe(v/'preview.mp4')
    if int(video['nb_frames'])!=t['frames'] or abs(float(audio['duration'])-t['frames']/FPS)>.045:raise ValueError('音画时长异常')
    sp.run(['ffmpeg','-v','error','-n','-ss',str(min(.5,t['frames']/48)),'-i',v/'preview.mp4','-frames:v','1','-vf','scale=360:640',path/'draft_cover.jpg'],check=True)

def main():
    p=argparse.ArgumentParser()
    p.add_argument('job',type=Path);p.add_argument('--take',default='main')
    p.add_argument('--name',default='DSH_商业口播');p.add_argument('--install',action='store_true')
    p.add_argument('--review-asr',action='store_true');p.add_argument('--cpu',action='store_true')
    args=p.parse_args()
    cfg=read(Path.home()/'.dsh/koubo-runtime/local.json')
    sys.path.append(cfg['lib'])
    job=args.job.resolve()
    if not re.fullmatch('[a-zA-Z0-9_-]+',args.take):p.error('take')
    name=args.name
    if not re.fullmatch(r'[\w -]{1,55}',name) or not name.strip() or Path(name).is_reserved():p.error('name')
    root=Path(cfg['root']).resolve()
    if args.install and not root.is_dir():p.error('找不到剪映草稿目录')
    if (root/name).exists():name+='_'+uuid.uuid4().hex[:6]
    src=read(job/'in/source.json');file=Path(src['source']).resolve(strict=True)
    meta=next(m for m in probe(file) if m['codec_type']=='video')
    if meta['avg_frame_rate']!='24/1' or (meta['width'],meta['height']) not in [(544,960),(1080,1920)]:p.error('先执行 project.py prepare')
    plan=read(job/'run'/args.take/'plan.json')
    t=edit(plan,read(job/'in/words.json'),src)
    v=job/'exports'/('commercial_'+uuid.uuid4().hex[:10])
    for d in ['engine','in','cache']:(v/d).mkdir(parents=True)
    print('EXPORT',v,flush=True)
    write(v/'plan.json',plan);write(v/'in/source.json',src)
    assets(job,v,t,file)
    path=draft(v,t,file,name,root)
    t['motion']=[[f] for a,b,_ in t['clips'] for f in range(a,b)]
    write(v/'engine/timeline.json',t)
    preview(v,t,file,path)
    review_cuts.review(v);visual_cuts.scan(v)
    if args.review_asr:
        args.cpu=args.cpu or ((job/'original.json').exists() and read(job/'original.json').get('cpu'))
        from difflib import SequenceMatcher
        sp.run([sys.executable,Path(__file__).with_name('transcribe.py'),v/'cache/dialogue.wav',v/'heard','--libs',cfg['libs'],*(['--cpu'] if args.cpu else [])],check=True)
        want=norm(''.join(c['text']for c in t['cues']))
        got=norm(''.join(z[2] for z in read(v/'heard/in/words.json')))
        for op,i,k,a,b in SequenceMatcher(None,want,got,autojunk=False).get_opcodes():
            if op!='equal':t['flags'].append(dict(expected=want[i:k],heard=got[a:b],context=want[max(0,i-6):k+6]))
    from frame_review import check
    write(v/'audit.json',dict(highlights=check(v,t),frames=t['frames'],flags=t['flags'],retranscribed=args.review_asr,
         cut_review=[r for r in read(v/'visual_cuts.json') if r['review']],
         alignment_checks=[r['id']for r in t['alignment']if r['check']]))
    if args.install:shutil.copytree(path,root/name)
    print('PREVIEW',v/'preview.mp4','DRAFT',root/name if args.install else path,'CHECK',v/'audit.json')
if __name__=='__main__':main()
