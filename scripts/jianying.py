from pathlib import Path
import sys,json,uuid,time,shutil,copy,importlib.util,re
import cv2,numpy as np,soundfile as sf,subprocess as sp
p=Path(sys.argv[1]).resolve()
cfg=json.loads((p/'settings.json').read_text('utf8'))
sys.path.append(cfg['lib'])
import pyJianYingDraft as j
t=json.loads((p/'engine/timeline.json').read_text('utf8'))
baked=cfg.get('graphics')=='foil'
N=len(t['motion']);c=p/'cache';d=media=p/'剪映素材'
d.mkdir(exist_ok=False)
src=Path(json.loads((p/'in/source.json').read_text('utf8'))['source'])
name=cfg['name']
root=Path(cfg['root'])
home=p/'剪映工程';home.mkdir(exist_ok=True)
draft=home/name
accent,stroke,card={
    'gold':('FFD586','FD794D','FFDC9B'),
    'mint':('7FF3CE','58F3C2','A8F5DD'),
    'ice':('A7DCFF','60BFFF','C4E8FF')
}[cfg['theme']]
def bgr(h):return tuple(bytes.fromhex(h)[::-1])
def wave(name,x):sf.write(d/(name+'.wav'),x,48000,subtype='PCM_24')
for k,stem in [('dialogue','精剪人声'),('music','配乐')]:
    y,sr=sf.read(c/(k+'.wav'));wave(stem,y)
fx,sr=sf.read(c/'fx.wav')
marks={0:'标题'}
for e in t['effects']:
    for i,a in enumerate(e['at']):
        k=e['kind']
        marks[max(0,a-5) if k=='hero' else a]={'circle':'手写圈','hero':'大字','steps':'要点','people':'人数','chat':'对话'}[k]+str(i+1)
for q in t['cues']:
    if '*' in q['text'] and not q.get('fx'):marks[max(0,q['accent'])]='重音'
marks=sorted(marks.items())
for i,(a,tag) in enumerate(marks):
    b=marks[i+1][0] if i+1<len(marks) else N
    y=fx[a*2000:b*2000]
    nz=np.where(abs(y).max(1)>0.00006)[0]
    if not len(nz):continue
    length=min(len(y),((nz[-1]+1999)//2000+1)*2000)
    wave('%06d_%s'%(a,tag),y[:length])
camera=d/('口播原片'+src.suffix)
shutil.copy2(src,camera)
def png(name,img):cv2.imencode('.png',img)[1].tofile(str(d/(name+'.png')))
img=np.zeros((1920,1080,4),np.uint8)
img[:460,:,:3]=(9,12,19)
img[:460,:,3]=np.interp(np.arange(460),[0,154,310,460],[245,206,125,0])[:,None]
for side in (1,-1):
    for i in range(92):
        x=540+side*((len(t["title"][0])*32+54)+i);img[123:126,x]=(*bgr(accent),int(230*(1-i/92)))
    cv2.fillConvexPoly(img,np.array([[540+side*(len(t["title"][0])*32+54)+u,124+v] for u,v in [(0,-8),(8,0),(0,8),(-8,0)]]),(*bgr(accent),255))
cv2.ellipse(img,(540+len(t["title"][1])*40,312),(len(t["title"][2])*40,18),-4,189,339,(*bgr(accent),252),5,cv2.LINE_AA)
png('标题渐变与金线',img)
img[:,:,:]=0;img[:780,:,:3]=(10,17,34);img[:780,:,3]=np.interp(np.arange(780),[0,350,780],[230,171,0])[:,None];png('大字暗底',img)
def bez(a,b,c,d):
    x=np.linspace(0,1,160)[:,None]
    return (1-x)**3*a+3*(1-x)**2*x*b+3*(1-x)*x*x*c+x**3*d
curve=np.vstack([bez(*np.array([[595,42],[380,13],[41,99],[37,189]])),bez(*np.array([[37,189],[31,318],[743,248],[741,113]])),bez(*np.array([[741,113],[741,55],[565,31],[384,67]]))])
u=bez(*np.array([[173,275],[303,235],[385,222],[555,229]]))
for e in t['effects']:
    if baked or e['kind']!='circle':continue
    n=e['end']-e['start']
    proc=sp.Popen(['ffmpeg','-v','error','-y','-f','rawvideo','-pixel_format','bgra','-s','780x308','-r','24','-i','-','-c:v','prores_ks','-profile:v','4','-pix_fmt','yuva444p10le',d/(str(e['start'])+'笔画.mov')],stdin=sp.PIPE)
    for i in range(n):
        a=np.zeros((308,780,4),np.uint8)
        for pts,delay,k,w in [(curve,1,12,10),(u,8,9,5)]:
            count=round(len(pts)*(1-(1-np.clip((i-delay)/k,0,1))**3))
            if count>1:cv2.polylines(a,[np.int32(pts[:count])],False,(*bgr(stroke),round(255*min(1,(n-i)/4))),w,cv2.LINE_AA)
        proc.stdin.write(a.tobytes())
    proc.stdin.close();assert proc.wait()==0
heroes=[e for e in t['effects'] if e['kind']=='hero']
if heroes:
    spec=importlib.util.spec_from_file_location('portrait',cfg['matte'])
    mat=importlib.util.module_from_spec(spec);spec.loader.exec_module(mat)
    opt=mat.mp_vision.ImageSegmenterOptions(base_options=mat.mp_python.BaseOptions(model_asset_buffer=Path(cfg['model']).read_bytes()),output_category_mask=False,output_confidence_masks=True)
    with mat.mp_vision.ImageSegmenter.create_from_options(opt) as seg:
        for e in heroes:
            a,b=e['start'],e['end'];l=t['motion'][a][0]
            tmp=c/f'hair{a}.mov'
            mat.matte_window(src,l/24,(l+b-a)/24,tmp,seg,fps=24)
            sp.run(['ffmpeg','-v','error','-y','-i',tmp,'-c:v','prores_ks','-profile:v','4','-pix_fmt','yuva444p10le',d/f'{a}前景.mov'],check=True)
sp.run(['ffmpeg','-v','error','-y','-ss',str(t['clips'][0][0]/24),'-i',src,'-frames:v','1','-vf','scale=360:640',d/'cover.jpg'],check=True)
s=j.ScriptFile(1080,1920,24,False)
tr={}
def track(k,n):tr[n]=s.append_track(j.TrackSpec(getattr(j.TrackType,k),n))
for k,n in [('video','口播'),('video','顶栏'),('text','上标题'),('text','下标题'),('text','花字'),('video','透明花字'),('video','人像与笔画'),('text','要点一'),('text','要点二'),('text','要点三'),('text','字幕'),('text','独立重点字'),('audio','人声'),('audio','音乐'),('audio','音效')]:track(k,n)
def put(n,o):s.add_segment(o,tr[n])
def us(f):return round(f*1e6/24)
def span(a,b):return j.Timerange(us(a),us(b)-us(a))
def key(o,k,items):
    for frame,value in items:o.add_keyframe(getattr(j.KeyframeProperty,k),us(frame),float(value))
def pos(x=540,y=960,z=1,r=0):return j.ClipSettings(transform_x=x/540-1,transform_y=1-y/960,scale_x=z,scale_y=z,rotation=r)
def path(f):return str(media/f)
def shot(n,f,a,b,offset):
    m=j.VideoMaterial(f) if isinstance(f,str) else f
    dur=min(m.duration-us(offset),us(b)-us(a))
    assert us(b)-us(a)-dur<=1100
    v=j.VideoSegment(m,span(a,b),source_timerange=j.Timerange(us(offset),dur),volume=0)
    frames=sorted({round((b-a-1)*i/6) for i in range(7)})
    values=[t['motion'][a+i] for i in frames]
    for k,x in [('uniform_scale',[z*cfg['fit'] for _,z,c,h in values]),('position_x',[(272-c)*2*z/540 if cfg['original'] else 0 for _,z,c,h in values]),('position_y',[-(1-2*h)*(z-1) for _,z,c,h in values])]:key(v,k,zip(frames,x))
    put(n,v)
cam=j.VideoMaterial(str(camera))
for l,r,a in t['clips']:shot('口播',cam,a,a+r-l,l)
white=(1,.99,.96);gold=tuple(u/255 for u in bytes.fromhex(accent));ink=(.16,.09,.035)
rich={}
def txt(n,w,a,b,size,y,color=white,x=540,tilt=0,bg=None,anim=None,accent_frame=None):
    clean=w.replace('*','')
    o=j.TextSegment(clean,span(a,b),style=j.TextStyle(size=size,bold=True,color=color,align=1,max_line_width=1),clip_settings=pos(x,y,1,tilt),background=bg,shadow=None if bg else j.TextShadow(alpha=.8,diffuse=12,distance=4))
    if '*' in w:
        l,mid,r=w.split('*');rich[o.material_id]=(len(l),len(l)+len(mid))
    if anim and b-a>=10:
        last=b-a-1
        key(o,'uniform_scale',[(0,.48),(3,.92),(6,1.12),(9,1)] + ([(last-4,1),(last,.82)] if last>13 else []))
        if n.startswith('要点'):
            target=x/540-1
            key(o,'position_x',[(0,target+(-.43 if x<540 else .43)),(5,target+.025),(9,target)])
        else:
            target=1-y/960
            key(o,'position_y',[(0,target-.115),(5,target+.015),(9,target)])
    elif n=='字幕' and b-a>=10 and cfg['density']!='plain':
        target=1-y/960
        key(o,'position_y',[(0,target-.033),(4,target)])
        if '*' in w and b-a>=14:
            k=max(2,min(accent_frame-a,b-a-9))
            key(o,'uniform_scale',[(k-1,1),(k+2,1.07),(k+7,1)])
    elif n in ('上标题','下标题') and a==0 and b-a>=15:
        k=0 if n=='上标题' else 3
        key(o,'position_y',[(k,1-y/960+.085),(k+6,1-y/960-.008),(k+10,1-y/960)])
    put(n,o)
cursor=0
for a,b in [(e['start'],e['end']) for e in heroes]+[(N,N)]:
    if cursor<a:
        put('顶栏',j.VideoSegment(path('标题渐变与金线.png'),span(cursor,a)))
        txt('上标题',t['title'][0],cursor,a,9,124)
        txt('下标题',t['title'][1]+'*'+t['title'][2]+'*',cursor,a,13,229)
    if b>a:
        put('顶栏',j.VideoSegment(path('大字暗底.png'),span(a,b)))
        shot('人像与笔画',path(f'{a}前景.mov'),a,b,0)
    cursor=b
if baked:
    from graphic_layer import render
    (p/'花字配方.json').write_text(json.dumps(t['effects'],ensure_ascii=False,indent=2),encoding='utf8')
for index,e in enumerate(t['effects']):
    a,b,w=e['start'],e['end'],e['label']
    if baked:
        kind=e['kind']
        label={'hero':'人后大字','people':'人数变化','steps':'递进要点','chat':'对话','circle':'划线强调'}[kind]
        file=media/f'FX{index:02d}_{label}.mov'
        render(e,file)
        m=j.VideoMaterial(str(file))
        y={'hero':280,'people':1260,'steps':1260,'chat':1260,'circle':1260}[kind]
        put('透明花字',j.VideoSegment(m,span(a,b),source_timerange=j.Timerange(0,min(m.duration,span(a,b).duration)),clip_settings=pos(540,y),volume=0))
        continue
    if e['kind']=='circle':
        txt('花字',w,a,b,min(19,83/len(w)),1294,gold,tilt=-3,anim=True)
        m=j.VideoMaterial(path(str(a)+'笔画.mov'))
        put('人像与笔画',j.VideoSegment(m,span(a,b),source_timerange=j.Timerange(0,min(m.duration,span(a,b).duration)),clip_settings=pos(540,1294,780/1080)))
    if e['kind']=='hero':txt('花字',w,a,b,44 if w.isascii() and len(w)<=3 else 32,268,gold,anim=True)
    if e['kind'] in ('steps','chat'):
        for i,(start,label) in enumerate(zip(e['at'],w)):
            chat=e['kind']=='chat'
            phrase=label if chat else f'0{i+1}  '+label
            color='FFF9EF' if chat and i%2==0 else card
            x=(720 if i%2 else 360) if chat else 370
            txt('要点'+'一二三'[i],phrase,start,b,min(8,86/len(phrase)),1152+125*i,ink,x,bg=j.TextBackground(color='#'+color,round_radius=.38,width=.16,height=.19),anim=True)
    if e['kind']=='people':
        from crowd import render_population
        file=media/f'{a}人数变化.mov'
        render_population(e,file,bgr(accent))
        m=j.VideoMaterial(str(file))
        put('人像与笔画',j.VideoSegment(m,span(a,b),source_timerange=j.Timerange(0,min(m.duration,span(a,b).duration)),clip_settings=pos(540,1280,960/1080)))
        for start,end,value in [(a,e['at'][1],f'原有 {w} 人'),(e['at'][1],b,f'剩余 {e["left"]} 人')]:
            txt('花字',value,start,end,10,1260,gold,770,anim=True)
for q in t['cues']:
    fx=q.get('fx');a,b=q['start'],q['end']
    line=q['text']
    if '*' in line and not cfg.get('inline_focus'):
        _,word,_=line.split('*')
        line=line.replace('*','')
        # When an explicit graphic already covers the cue, avoid a third competing title.
        if not fx and word:
            start=max(a,min(q.get('accent') or a,b-10))
            txt('独立重点字',word,start,b,min(16,105/len(word)),1050,gold,anim=True)
    txt('字幕',line,a,b,min(9.4,119/len(q['text'].replace('*',''))),{'circle':1540,'steps':1610,'chat':1610,'people':1610}.get(fx,1356),accent_frame=q['accent'])
def sound(n,f,a,b,offset=0):
    m=j.AudioMaterial(path(f));tm=span(a,b)
    dur=min(m.duration-us(offset),tm.duration)
    assert tm.duration-dur<=1100
    put(n,j.AudioSegment(m,tm,source_timerange=j.Timerange(us(offset),dur)))
sound('音乐','配乐.wav',0,N)
for l,r,a in t['clips']:sound('人声','精剪人声.wav',a,a+r-l,a)
for f in sorted(media.glob('[0-9]*wav')):
    a=int(f.name.split('_')[0]);m=j.AudioMaterial(str(f));length=round(m.duration*24/1e6)
    put('音效',j.AudioSegment(m,span(a,a+length),source_timerange=j.Timerange(0,min(m.duration,span(a,a+length).duration))))
data=json.loads(s.dumps())
data['tracks']=[u for u in data['tracks'] if u['segments']]
for u in data['tracks']:u['segments'].sort(key=lambda seg:seg['target_timerange']['start'])
for m in data['materials']['texts']:
    if m['id'] in rich:
        v=json.loads(m['content']);l,r=rich[m['id']];style=v['styles'][0];v['styles']=[]
        for a,b in [(0,l),(l,r),(r,len(v['text']))]:
            if b<=a:continue
            c=copy.deepcopy(style);c['range']=[a,b]
            if a==l:c['fill']['content']['solid']['color']=gold
            v['styles'].append(c)
        m['content']=json.dumps(v,ensure_ascii=False)
print(data['duration'],[(u['name'],len(u['segments'])) for u in data['tracks']])
assert data['duration']==us(N)
for track in data['tracks']:
    prev=0
    for seg in track['segments']:
        tm=seg['target_timerange'];end=tm['start']+tm['duration']
        assert prev<=tm['start']<end<=us(N)
        prev=end
for k in ('videos','audios'):
    assert all(Path(m['path']).is_file() for m in data['materials'][k])
if not draft.exists():j.DraftFolder(str(home)).create_draft(name,1080,1920,24,maintrack_adsorb=False)
meta=json.loads((draft/'draft_meta_info.json').read_text('utf8'))
now=int(time.time()*1e6);uid=str(uuid.uuid4()).upper()
meta.update(draft_id=uid,draft_name=name,draft_fold_path=(root/name).as_posix(),draft_root_path=root.as_posix(),draft_cover='draft_cover.jpg',tm_duration=data['duration'],tm_draft_create=now,tm_draft_modified=now)
data['id']=uid
for key,v in [('draft_content',data),('draft_meta_info',meta)]:(draft/(key+'.json')).write_text(json.dumps(v,ensure_ascii=False),encoding='utf8')
shutil.copyfile(media/'cover.jpg',draft/'draft_cover.jpg')
if cfg['install']:
    if not root.is_dir():raise FileNotFoundError(root)
    shutil.copytree(draft,root/name)
print('工程',root/name if cfg['install'] else draft)
print('素材请保留',media)
