"""Map ASR to nearby speech runs and retain short breaths. All times derive from source."""
import numpy as np,subprocess as sp

def align(w,rows,src):
    x=np.frombuffer(sp.check_output(['ffmpeg','-v','error','-i',src['source'],'-vn','-ac','1','-ar','16000','-f','f32le','-']),dtype='<f4')
    db=20*np.log10(1e-8+np.std(x[:len(x)//160*160].reshape(-1,160),axis=1))
    threshold=np.clip(np.percentile(db,20)+10,-43,-31)
    v=np.flatnonzero(db>threshold)
    runs=[(float(z[0]/100),float((z[-1]+1)/100)) for z in np.split(v,np.where(np.diff(v)>10)[0]+1) if len(z)>5]
    if not runs:raise ValueError('未检测到可用人声')
    report=[];out=[]
    for i,(a,b,t) in enumerate(rows):
        start,end=w[a-1][0],w[b-1][1]
        # ASR can assign the beginning of a long silence to the next word.
        if a<b and w[a][0]-w[a-1][1]>.55 and w[a-1][1]-start<.7:
            start=w[a][0]-(w[a-1][1]-start)
        left=[l for l,r in runs if start-.12<=l<=min(start+min(.72,max(.52,w[a-1][1]-w[a-1][0]+.08)),end-.04)]
        right=[r for l,r in runs if max(end-.13,start+.05)<=r<=end+.39]
        onset=min(left,key=lambda l:abs(l-start-.18)) if left else start
        offset=min(right,key=lambda r:abs(r-end-.14)) if right else end
        pre=max([r for l,r in runs if r<=onset]+[0])
        post=min([l for l,r in runs if l>=offset]+[src['end']])
        l=onset-min(.11,(onset-pre)*.46) if left else start
        r=offset+min(.34 if i==len(rows)-1 else .19,(post-offset)*.48) if right else end
        if not right and b<len(w) and w[b][0]-end<.12:
            # prefer a low-energy frame at the nearest connected-speech boundary
            candidates=range(round(end*24),round((end+.17)*24)+1)
            r=min(candidates,key=lambda k:db[int(k*100/24)-1:int(k*100/24)+2].mean()+abs(k/24-end-.08)*35)/24
        l=max(round(src['start']*24),round(l*24));r=min(int(src['end']*24),round(r*24))
        if i and rows[i-1][1]+1==a:
            prev=out[-1]
            if l-prev['r']<=16:
                k=(l if l-prev['r']>4 else round((l+prev['r'])/2)) if left and report[-1]['end_valley'] else round((start+.14)*24)
                l=prev['r']=k
        report.append(dict(id=i+1,asr=[start,end],start_valley=bool(left),end_valley=bool(right)))
        out.append(dict(id=i+1,l=l,r=r,text=t))
    for i,u in enumerate(out):
        if u['r']<=u['l']:raise ValueError(u)
        u['soft_out']=not report[i]['end_valley'] and (i==len(out)-1 or out[i+1]['l']!=u['r'])
        report[i]['frames']=[u['l'],u['r']]
        report[i]['check']=((not i or out[i-1]['r']!=u['l']) and not report[i]['start_valley']) or ((i==len(out)-1 or out[i+1]['l']!=u['r']) and not report[i]['end_valley'])
    return out,report
