"""Transparent V2 title clips. Never bake dialogue subtitles into these layers."""
import hashlib, json, math, subprocess, uuid
from pathlib import Path
from functools import lru_cache
from PIL import Image, ImageFont, ImageDraw, ImageFilter
import ornaments as art

HERO = {'hero_'+s for s in 'spark brackets coins ripple ring ribbon'.split()}
MARK = set('underline underline_ticks bracket burst dots4 ring swash globe swaparrows ticks3 ring_burst wave ring_wait dissolve'.split())
KINDS = HERO | MARK | {'chart','typewriter','trail','echo','stamp'}
FONT = Path.home()/'.dsh/koubo-runtime/NotoSansSC-VF.ttf'
W,H=1080,560

@lru_cache(64)
def face(size):
    f=ImageFont.truetype(str(FONT),size)
    f.set_variation_by_axes([820])
    return f

def lettering(t,size):
    f=face(size)
    x,y,r,b=f.getbbox(t,stroke_width=4)
    im=Image.new('RGBA',(r-x+32,b-y+32))
    mask=Image.new('L',im.size)
    ImageDraw.Draw(mask).text((16-x,16-y),t,font=f,fill=255)
    edge=mask.filter(ImageFilter.MaxFilter(9))
    im.paste((24,12,3,180),(1,6),edge.filter(ImageFilter.GaussianBlur(6)))
    im.paste((57,31,7,244),(0,0,*im.size),edge)
    paint=Image.new('RGB',im.size)
    draw=ImageDraw.Draw(paint)
    for i in range(im.height):
        u=i/im.height
        draw.line((0,i,im.width,i),fill=(255,round(243-79*u),round(191-148*u)))
    paint.putalpha(mask)
    im.alpha_composite(paint)
    return im

def place(canvas,im,x,y,z=1,alpha=1):
    if alpha<=0:return
    tile=im.resize((max(1,round(im.width*z)),max(1,round(im.height*z))),Image.Resampling.LANCZOS) if z!=1 else im.copy()
    if alpha<1:tile.putalpha(tile.getchannel('A').point(lambda p:round(p*alpha)))
    canvas.alpha_composite(tile,(round(x-tile.width/2),round(y-tile.height/2)))

def animator(kind,text,n,fps):
    if kind not in KINDS or not 1<=len(text)<=16 or n<2:raise ValueError((kind,text,n))
    size=min(148,int(818/max(.1,face(100).getlength(text))*100))
    glyph=lettering(text,size)
    width=glyph.width-32
    cue=dict(kind=kind,size=size,width=width,span=(540-width/2,540+width/2),
             rel_ticks=[int(k*min(n*.52,fps*.42)/4) for k in range(4 if kind=='dots4' else 3)],
             targets=[(540+width*(k/4-.5),540+width*((k+1)/4-.5)) for k in range(4)])
    offsets=[round(face(size).getlength(text[:i]))+20 for i in range(len(text)+1)]
    def frame(i):
        a=Image.new('RGBA',(W,H))
        t=i/fps
        p=min(1,t/min(.44,.42*n/fps))
        k=round(t*28)
        total=round(n/fps*28)
        if kind=='chart':
            a.alpha_composite(art.draw_chart_cue(cue,k,total),(0,35))
        elif kind=='typewriter':
            count=min(len(text),1+int(t*len(text)/min(.86,.57*n/fps)))
            x=(W-glyph.width)//2
            edge=offsets[count] if count<len(text) else glyph.width
            a.alpha_composite(glyph.crop((0,0,edge,glyph.height)),(x,(H-glyph.height)//2))
            if count<len(text) or (i<.82*n and int(t*6)%2==0):
                ImageDraw.Draw(a).rounded_rectangle((x+edge+4,280-size*.48,x+edge+12,280+size*.48),4,fill='#fff1be')
        elif kind=='trail':
            for lag in (4,3,2,1,0):
                u=max(0,p-.085*lag)
                x=540-390*(1-u)**3+15*math.sin(u*math.pi)
                place(a,glyph,x,280,1,(1-p)*(.47-.085*lag) if lag else 1)
        elif kind=='echo':
            for j in (2,1):
                for sign in (-1,1):
                    place(a,glyph,540+sign*(170+70*j)*art.ease(p),280+sign*(75+58*j),.44,.42*(1-p*.65))
            place(a,glyph,540,280,.68+.32*art.ease(p))
        elif kind=='stamp':
            place(a,glyph,540,280,1+.6*(1-p)**4-.06*math.sin(p*math.pi*2),min(1,.3+p*4))
            if p<1:
                for r in range(8):
                    theta=r*math.pi/4
                    x,y=math.cos(theta)*(width/2+52*p),math.sin(theta)*(size*.66+48*p)
                    ImageDraw.Draw(a).line((540+x,280+y,540+x*1.07,280+y*1.1),fill=(255,219,120,int(230*(1-p))),width=5)
        elif kind in HERO:
            a.alpha_composite(art.draw_hero_cue(cue,k,total),(0,15))
            place(a,glyph,540,270,.86+.14*art.ease(p))
        else:
            # Anchor decoration and word to the same glyph metrics, independent of subtitle fonts.
            place(a,glyph,540,280+15*(1-art.ease(p)))
            a.alpha_composite(art.draw_sub_cue(cue,k,total),(0,200))
        fade=min(1,(n-i)/max(1,min(n*.15,fps*.13)))
        if fade<1:a.putalpha(a.getchannel('A').point(lambda v:round(v*fade)))
        return a
    return frame

def render(folder,kind,text,n,fps):
    h=hashlib.sha256(json.dumps([kind,text,n,fps]).encode())
    for p in (Path(__file__),Path(art.__file__),FONT):
        h.update(p.read_bytes())
    out=folder/(kind+'_'+h.hexdigest()[:20]+'.mov')
    if out.exists() and subprocess.check_output(['ffprobe','-v','error','-select_streams','v:0','-show_entries','stream=nb_frames','-of','csv=p=0',out]).strip()==str(n).encode():return out
    tmp=folder/(uuid.uuid4().hex+'.mov')
    draw=animator(kind,text,n,fps)
    try:
        with subprocess.Popen(['ffmpeg','-v','error','-n','-f','rawvideo','-pix_fmt','rgba','-s',f'{W}x{H}','-r',str(fps),'-i','-','-c:v','prores_ks','-profile:v','4','-threads','4','-pix_fmt','yuva444p10le',tmp],stdin=subprocess.PIPE) as proc:
            for i in range(n):proc.stdin.write(draw(i).tobytes())
            proc.stdin.close()
            if proc.wait(): raise RuntimeError('MOV encoding failed')
        tmp.replace(out)
    finally:tmp.unlink(missing_ok=True)
    return out
