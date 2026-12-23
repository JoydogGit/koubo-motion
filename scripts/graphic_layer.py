"""One 1080-wide straight-alpha ProRes 4444 clip per cue. No client-specific text."""
import math,subprocess as sp,json,sys,functools
from pathlib import Path
import numpy as np
from PIL import Image,ImageFont,ImageDraw,ImageFilter
FONT=Path.home()/'.dsh/koubo-runtime/NotoSansSC-VF.ttf'
W,H=1080,560
@functools.lru_cache(72)
def font(size,weight=750):
    f=ImageFont.truetype(str(FONT),size);f.set_variation_by_axes([weight]);return f
def fit(text,size,width,weight=820):
    f=font(size,weight)
    return font(min(size,int(size*width/max(1,f.getlength(text)))),weight)
def u(x):return min(1,max(0,x))
def ease(x):return 1-(1-u(x))**3
def pop(x):return 1-(1+6*u(x))*math.exp(-6*u(x))+0.078*math.sin(math.pi*u(x))
def blank():return Image.new('RGBA',(W,H))
def opacity(im,v):
    im.putalpha(im.getchannel('A').point(lambda a:round(a*u(v))))
    return im
def star(d,x,y,r):
    d.polygon([(x+math.cos(i*math.pi/4)*r*(.23 if i%2 else 1),y+math.sin(i*math.pi/4)*r*(.23 if i%2 else 1)) for i in range(8)],fill='#fff8d6')
def foil(im,text,x,y,size,width,time):
    mask=Image.new('L',im.size);f=fit(text,size,width,900)
    ImageDraw.Draw(mask).text((x,y),text,font=f,anchor='mm',fill=255)
    box=mask.getbbox()
    if not box:return
    l,t,r,b=box
    Y,X=np.ogrid[:b-t,:r-l]
    pos=Y/max(b-t,1)
    beam=np.maximum(0,1-np.abs(X+.31*Y-(time*55-270))/110)**2
    rgb=np.stack([np.minimum(255,np.interp(pos,[0,.36,.62,1],v)+beam*72) for v in [(255,255,245,255),(252,225,166,223),(226,159,79,162)]],axis=-1)
    m=mask.crop(box)
    im.paste((90,43,9,255),(l,t+5,r,b+5),m)
    layer=Image.fromarray(rgb.astype('uint8'));layer.putalpha(m);im.alpha_composite(layer,(l,t))
def frame(e,i):
    n=e['end']-e['start'];k=e['kind'];label=e['label']
    im=blank();d=ImageDraw.Draw(im);a=ease((i+1)/6)*ease((n-i)/6)
    if k=='hero':
        z=pop((i+1)/10);y=257+int(66*(1-z))
        foil(im,label,540,y,round(383*(.85+.15*z)),918,i)
        star(d,963,109,7+16*math.sin(math.pi*u(i/22)))
        star(d,119,361,11)
    elif k=='people':
        v=u((i-e['at'][1]+e['start'])/16);v=v*v*(3-2*v)
        count=label-round((label-e['left'])*v)
        d.rounded_rectangle((72,44,1008,512),38,fill=(25,20,18,230),outline=(244,202,140,178),width=2)
        d.line((531,99,531,460),fill='#856442',width=2)
        for j in range(label):
            x=137+38*(j%10);y=106+38*(j//10)
            p=ease((i+1-j*.085)/6)
            c='#ffdb94' if j<count else '#524541'
            y+=round((1-p)*18);r=round(6*p)
            if r:
                d.ellipse((x-r,y-r,x+r,y+r),fill=c)
                d.rounded_rectangle((x-2*r,y+8,x+2*r,y+8+2*r),r,fill=c)
        tag=e.get('captions',['原有客户','剩余客户'])[int(v>0)]
        d.text((762,132),tag,font=fit(tag,42,335,520),anchor='mm',fill='#fff0d7')
        foil(im,str(count),762,277,184,353,i%32)
        d.rounded_rectangle((607,424,916,433),4,fill='#675849')
        if count:d.rounded_rectangle((607,424,607+309*count/label,433),4,fill='#ffd580')
    elif k in ('steps','chat'):
        for j,(at,txt) in enumerate(zip(e['at'],label)):
            age=i+e['start']-at
            if age<0:continue
            active=j==len(label)-1 or i+e['start']<e['at'][j+1]
            p=ease((age+1)/8);x=round(111-(1-p)*161+18*j);y=54+j*152
            f=fit(txt,62,660,780);w=round(f.getlength(txt))+212
            o=blank();q=ImageDraw.Draw(o)
            q.rounded_rectangle((x,y,x+w,y+124),25,fill='#ffdf9f' if active else (29,23,20,233),outline='#d9b87d',width=2)
            q.ellipse((x+23,y+22,x+103,y+102),fill='#32251a' if active else '#554536')
            q.text((x+63,y+60),f'{j+1:02}',font=font(37,800),anchor='mm',fill='#ffdf9f')
            q.text((x+132,y+58),txt,font=f,anchor='lm',fill='#2e1b0d' if active else '#ffefd4')
            im.alpha_composite(opacity(o,p))
    elif k=='circle':
        z=pop((i+1)/9);y=258+round(54*(1-z))
        foil(im,label,540,y,int(158*(.82+.18*z)),822,i)
        p=ease((i-2)/14)
        for j in range(120):
            if j/120>=p:break
            x=146+j*6.5;h=402-29*math.sin(j/66)-j*.09
            d.line((x,h,x+7,h-.3),fill='#ff7447',width=max(1,round(18*math.sin(math.pi*(j+1)/122)**.62)))
        if i>9:d.line((436,407,436+465*ease((i-9)/11),381),fill='#ffb36c',width=4)
        star(d,929,147,18+9*math.sin(i*.2))
        im=im.rotate(3,resample=Image.Resampling.BICUBIC)
    else:raise ValueError(k)
    shade=blank();shade.paste((10,5,2,193),(0,0,W,H),im.getchannel('A').filter(ImageFilter.GaussianBlur(11)))
    out=blank();out.alpha_composite(shade,(0,8));out.alpha_composite(im)
    return opacity(out,a)
def render(e,dest):
    n=e['end']-e['start']
    if n<1:raise ValueError('duration')
    proc=sp.Popen(['ffmpeg','-v','error','-n','-f','rawvideo','-pix_fmt','rgba','-s',f'{W}x{H}','-r','24','-i','-','-c:v','prores_ks','-profile:v','4','-threads','6','-pix_fmt','yuva444p10le','-vendor','apl0',dest],stdin=sp.PIPE)
    try:
        for i in range(n):proc.stdin.write(frame(e,i).tobytes())
    finally:
        proc.stdin.close();rc=proc.wait()
    if rc:raise RuntimeError(rc)
if __name__=='__main__':
    import argparse
    p=argparse.ArgumentParser();p.add_argument('recipe',type=Path);p.add_argument('index',type=int);p.add_argument('output',type=Path)
    a=p.parse_args();render(json.loads(a.recipe.read_text('utf-8-sig'))[a.index],a.output)
