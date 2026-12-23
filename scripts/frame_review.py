"""Sample highlights and estimate risks. A detector miss is not visual approval."""
import cv2,numpy as np

def check(v,t):
    folder=v/'review';folder.mkdir()
    cap=cv2.VideoCapture(str(v/'preview.mp4'))
    detector=cv2.CascadeClassifier(cv2.data.haarcascades+'haarcascade_frontalface_default.xml')
    report=[]
    try:
        for i,e in enumerate(t['fx']):
            a,b=e['start'],e['end']
            frames=sorted(set([a+(b-a)//6,(a+b)//2,b-2]))
            samples=[];risks=[];detected=0
            for f in frames:
                cap.set(cv2.CAP_PROP_POS_FRAMES,f)
                ok,img=cap.read()
                if not ok:raise ValueError(f'无法解码第 {f} 帧')
                small=cv2.resize(img,(270,480),interpolation=cv2.INTER_AREA)
                samples.append(small)
                gray=cv2.cvtColor(small,cv2.COLOR_BGR2GRAY)
                if gray.mean()<4:risks.append('near_black')
                if not detector.empty():
                    for x,y,w,h in detector.detectMultiScale(gray,1.12,4,minSize=(38,38)):
                        detected+=1
                        if 4*y-82<=e['y']<=4*(y+h)+82:risks.append('possible_face_overlap')
            if not detected:risks.append('face_not_verified')
            file=folder/f'{i+1:03}_{e["kind"]}.jpg'
            ok,jpeg=cv2.imencode('.jpg',np.hstack(samples))
            if not ok:raise RuntimeError('JPEG')
            file.write_bytes(jpeg.tobytes())
            report.append(dict(line=e['line'],frames=frames,risks=sorted(set(risks)),sheet=file.name))
    finally:cap.release()
    return report
