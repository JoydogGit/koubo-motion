"""Make a dry-voice reel of non-contiguous edits, with source timecodes."""
from pathlib import Path
import json,sys
import numpy as np
import soundfile as sf

def review(job):
    track=json.loads((job/'engine/timeline.json').read_text('utf8'))
    voice,sr=sf.read(job/'cache/dialogue.wav',always_2d=True)
    audio=[]; rows=['试听起秒\t成片切点秒\t原片前出秒\t原片后入秒\t前句\t后句']
    offset=0
    for (_,end,_),(start,_,frame) in zip(track['clips'],track['clips'][1:]):
        if start==end:continue
        t=round(frame*sr/24)
        snippet=voice[max(0,t-round(1.55*sr)):t+round(1.55*sr)]
        left=next((q['text'] for q in track['cues'] if q['end']==frame),'')
        right=next((q['text'] for q in track['cues'] if q['start']==frame),'')
        rows.append(f'{offset/sr:.2f}\t{frame/24:.3f}\t{end/24:.3f}\t{start/24:.3f}\t{left}\t{right}')
        audio.extend([snippet,np.zeros((round(.45*sr),voice.shape[1]))])
        offset+=len(audio[-2])+len(audio[-1])
    (job/'剪点清单.tsv').write_text('\n'.join(rows)+'\n',encoding='utf-8-sig')
    if audio:sf.write(job/'剪点试听.wav',np.concatenate(audio),sr)
    print('Non-contiguous cuts:',len(rows)-1)

if __name__=='__main__':review(Path(sys.argv[1]))
