"""Flag conspicuous changes in the speaker area across hard edits, not a face tracker."""
from pathlib import Path
import json,sys,cv2,numpy as np
def scan(job):
    read=lambda f: json.loads((job/f).read_text('utf-8-sig'))
    track=read('engine/timeline.json'); motion=track['motion']
    cap=cv2.VideoCapture(read('in/source.json')['source'])
    rows=[]
    try:
        for i in range(1,len(motion)):
            if motion[i][0]==motion[i-1][0]+1:continue
            def window(k):
                cap.set(cv2.CAP_PROP_POS_FRAMES,k)
                imgs=[]
                for _ in range(4):
                    ok,x=cap.read()
                    if not ok:raise ValueError('无法解码切点 '+str(k))
                    imgs.append(cv2.resize(cv2.cvtColor(x,cv2.COLOR_BGR2GRAY),(108,192),interpolation=cv2.INTER_AREA)[32:146,13:95].astype(float))
                return imgs
            a=window(max(0,motion[i-1][0]-3));b=window(motion[i][0])
            diff=lambda x,y:float(np.abs(x-y).mean())
            jump=diff(a[-1],b[0])
            normal=float(np.median([diff(x,y) for z in (a,b) for x,y in zip(z,z[1:])]))
            rows.append(dict(second=round(i/24,3),change=round(jump,2),local=round(normal,2),review=jump>max(10,normal*4)))
    finally:cap.release()
    (job/'visual_cuts.json').write_text(json.dumps(rows,indent=2),encoding='utf8')
    print('Source continuity flags',[r['second'] for r in rows if r['review']])
if __name__=='__main__':scan(Path(sys.argv[1]))
