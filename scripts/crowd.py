"""A transparent pictogram chart. The two number labels stay native in Jianying."""
import cv2
import numpy as np
import subprocess as sp
from math import ceil,sqrt

def render_population(effect, path, color):
    n=effect['end']-effect['start']
    switch=effect['at'][1]-effect['start']
    count=effect['label']; left=effect['left']
    cols=ceil(sqrt(count));rows=ceil(count/cols)
    cell=min(44,420//max(cols,rows))
    first=min(14,max(1,switch-5))
    fade=min(17,max(1,n-switch-5))
    args=['ffmpeg','-v','error','-y','-f','rawvideo','-pixel_format','bgra','-s','960x520','-r','24','-i','-','-c:v','prores_ks','-profile:v','4','-pix_fmt','yuva444p10le',str(path)]
    def icon(img,x,y,s,c):
        r=max(1,round(s*.165))
        cv2.circle(img,(x,y-round(s*.22)),r,c,-1,cv2.LINE_AA)
        cv2.ellipse(img,(x,y+round(.23*s)),(round(.31*s),round(.26*s)),0,180,360,c,-1,cv2.LINE_AA)
        cv2.rectangle(img,(x-round(.31*s),y+round(.22*s)),(x+round(.31*s),y+round(.34*s)),c,-1)
    with sp.Popen(args,stdin=sp.PIPE) as enc:
        for f in range(n):
            img=np.zeros((520,960,4),np.uint8)
            cv2.rectangle(img,(12,22),(948,498),(15,12,9,165),-1)
            cv2.line(img,(482,85),(482,435),(*color,125),2)
            for i in range(count):
                x=245+round((i%cols-(cols-1)/2)*cell)
                y=260+round((i//cols-(rows-1)/2)*cell)
                intro=min(1,max(0,(f-first*i/count)/5))
                gone=0 if i<left else min(1,max(0,(f-switch-fade*(count-1-i)/max(1,count-left))/5))
                if intro<=0:continue
                icon(img,x,y,cell,(140,140,140,84))
                if gone<1:
                    icon(img,x,y+round((1-intro)*19-gone*24),cell*intro*(1-gone),(*color,round(255*intro*(1-gone))))
            progress=min(1,max(0,(f-switch)/(fade+3)))
            cv2.line(img,(554,363),(866,363),(120,120,120,165),10,cv2.LINE_AA)
            width=round(312*(1-progress*(1-left/count)))
            if width:cv2.line(img,(554,363),(554+width,363),(*color,255),10,cv2.LINE_AA)
            img[:,:,3]=(img[:,:,3]*min(1.,(f+1)/5,(n-f)/5)).astype('uint8')
            enc.stdin.write(img.tobytes())
        enc.stdin.close()
        if enc.wait():raise RuntimeError('Cannot encode population animation')
