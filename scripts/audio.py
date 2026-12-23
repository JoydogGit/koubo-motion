from pathlib import Path
import sys,json
job=Path(sys.argv[1])
src=json.loads((job/'in/source.json').read_text('utf8'))['source']
track=json.loads((job/'engine/timeline.json').read_text('utf8'))
duration=len(track['motion'])/24

import numpy as np, scipy.signal as sig,scipy.ndimage as ndi, soundfile as sf, subprocess as sp
sr=48000
N=round(duration*sr)
time=np.arange(N)/sr
pi=np.pi; twopi=2*pi
def filt(x,cut,mode='low',order=2):
    return sig.sosfilt(sig.butter(order,cut,btype=mode,fs=sr,output='sos'),x,axis=0)
def db(x):return np.power(10.,np.asarray(x)/20)
def rms(x):return np.sqrt(np.mean(x*x))
def norm(x,g):return x*(db(g)/max(1e-8,rms(x)))
def limit(x,peak):
    env=ndi.maximum_filter1d(np.max(np.abs(x),axis=1),size=1040)
    gain=np.minimum(1,db(peak)/(env+1.e-7))
    for _ in range(3):gain=ndi.uniform_filter1d(gain,310)
    return x*gain[:,None]
def save(s,x):sf.write(job/'cache'/(s+'.wav'),x,sr,subtype='FLOAT')
def voice():
    raw=sp.check_output(['ffmpeg','-v','error','-i',src,'-vn','-ac','1','-ar',str(sr),'-f','f32le','-'])
    x=np.frombuffer(raw,dtype='<f4')
    x=filt(x,92,'high',3).astype('f')
    x=np.pad(x,(0,max(0,max(v[1] for v in track['clips'])*2000-len(x))))
    def st(y):return sig.stft(y,sr,nperseg=1536,noverlap=1152)[2]
    noise=np.percentile(abs(st(x[track["clips"][0][0]*2000:track["clips"][0][0]*2000+10*sr])),6,axis=1)[:,None]
    clips=[]
    ranges=[]
    for start,end,_ in track["clips"]:
        if ranges and ranges[-1][1]==start:ranges[-1][1]=end
        else:ranges.append([start,end])
    for start,end in ranges:
        a=start*2000;b=end*2000
        z=st(x[a:b]);v=abs(z)
        mask=np.maximum(.24,1-1.24*noise/(v+1.e-7))
        mask=ndi.gaussian_filter(mask,(1.65,1.3))
        w=sig.istft(z*mask,sr,nperseg=1536,noverlap=1152)[1][:b-a]
        w-=.11*filt(w,[260,590],'band')
        w+=.095*filt(w,[1800,5100],'band')
        env=ndi.uniform_filter1d(w*w,2256).clip(1.e-10)**.5
        w=w*np.interp(env,db([-60,-42,-35,-28,-16]),[.11,.28,.60,.99,1.])
        w=norm(w,-17.3)
        fade=np.sin(np.linspace(0,pi/2,600))**2
        w[:600]*=fade;w[-600:]*=fade[::-1]
        if end in track.get('soft_out',[]) and len(w)>3200:
            w[-2880:]*=np.r_[np.cos(np.linspace(0,pi/2,1680))**2,np.zeros(1200)]
        clips.append(w)
    d=np.concatenate(clips)
    env=ndi.uniform_filter1d(d*d,round(.12*sr)).clip(1.e-9)**.5
    gain=np.clip((.123/(env+.0001))**.43,.59,1.28)
    d=norm(d*ndi.uniform_filter1d(gain,3600),-17)
    d[-2400:]*=np.linspace(1,0,2400)
    return d[:,None]*np.ones((1,2))
rng=np.random.default_rng(137)
def tvec(sec):return np.arange(round(sec*sr))/sr
def hit(bus,at,wave,level,pan=0):
    q=round(at*sr);k=min(len(wave),N-q)
    if k<1:return
    v=wave[:k]*level
    bus[q:q+k,0]+=v*np.sqrt(1-pan);bus[q:q+k,1]+=v*np.sqrt(1+pan)
def hz(k):return 440*2**((k-69)/12)
def keys(m,d=2.3):
    t=tvec(d); f=hz(m)
    y=np.zeros(len(t))
    for h,l,tail in [(1,.92,1.34),(2,.32,.6),(3,.18,.36),(4,.055,.22),(5,.048,.12),(7,.032,.072)]:
        ph=t*twopi*f*h*(1+.00019*h*h)
        y+=l*np.exp(-t/tail)*(.54*np.sin(ph)+.46*np.sin(ph*1.00168+.04))
    y+=filt(rng.normal(size=t.shape),3600)*np.exp(-t/.014)*.13
    return y*(1-np.exp(-t/.004))*np.minimum(1,(d-t)/.21)
def string(m):
    t=tvec(3.98);f=hz(m)
    y=np.sin(twopi*t*f+.06*np.sin(29*t))
    y+=.44*np.sin(twopi*t*f*1.004+.05*np.sin(23*t))
    y+=.23*np.sin(twopi*t*f*2.003)
    return y*np.sin(np.pi*np.clip((t+.02)/4,0,1))**1.2
def beat():
    t=tvec(.34)
    return (np.sin(twopi*(67*t+2.8*(1-np.exp(-t/.024))))+.18*np.sin(twopi*134*t))*np.exp(-t/.083)*(1-np.exp(-t/.002))*np.minimum(1,(.34-t)/.02)
def space(y,amt):
    t=tvec(1.84);v=y.copy()
    for c in [0,1]:
        w=filt(rng.normal(size=len(t)),[210,4400],'band')*np.exp(-t*3.52)*np.minimum(1,t/.15)
        w/=np.linalg.norm(w)
        v[:,c]+=amt*sig.oaconvolve(y[:,c],w)[:N]
    return v
def score():
    y=np.zeros((N,2))
    bars=[
     (38,[53,57,60,64]),(34,[53,57,62,65]),(41,[53,57,60,64]),(36,[52,55,60,62]),
     (38,[53,57,60,64]),(34,[53,57,62,65]),(43,[53,58,62,69]),(33,[52,55,60,64]),
     (34,[53,57,62,65]),(36,[52,55,60,62]),(43,[53,57,58,62]),(38,[53,57,60,64])]
    B=duration/48.3
    for i,(root,ch) in enumerate(bars):
        a=i*4*B
        for j,m in enumerate([root+12,*ch[:3]]):
            hit(y,a-.0+.023*j,string(m),.105 if j else .175,(j-1.7)*.27)
        for j,m in enumerate([root+12,ch[1],ch[2],ch[3]]):
            hit(y,a+.029*j,keys(m,2.7),(.36 if j==0 else .21)*rng.uniform(.85,1.1),(j-1.7)*.21)
        if i not in [0,4,9,11]:
            for b,j,amp in [(1.5,1,.13),(2.,2,.14),(3.5,3,.087)]:
                hit(y,a+B*b+.012,keys(ch[j],1.7),amp,-.39 if b==2 else .35)
            for b in [0,2.5]:
                hit(y,a+B*b,beat(),.51 if b==0 else .24)
            for b in [1,3]:
                t=tvec(.14)
                knock=(np.sin(twopi*389*t)*np.exp(-50*t)*.3+filt(rng.normal(size=len(t)),[900,5000],'band')*np.exp(-43*t))
                hit(y,a+B*b+.012,knock,.125,.21)
            for b in [.5,1.5,2.5,3.5]:
                t=tvec(.17)
                sh=filt(rng.normal(size=len(t)),[5500,10900],'band')*np.exp(-t/.026)*(1-np.exp(-t/.009))
                hit(y,a+B*b-.008,sh,.058,-.33)
    for b,m in [(0,69),(1.5,67),(2,65),(5,64),(8,65),(9.5,64),(10,60),(16.5,69),(18,65),(20,62),(24,62),(25.5,65),(27,69),(29,67),(32,65),(33.5,64),(34,62),(39,60),(40,62),(42,65),(44,64),(46,62)]:
        hit(y,b*B+.04,keys(m,2.4),.128,.25)
    y=norm(space(y,.22),-33.)
    y*=np.interp(time,[0,.7,duration-1.25,duration],[1.2,1,1,0])[:,None]
    return y
bus=np.zeros((N,2))
def nib(at,dur,amp,pan):
    t=tvec(dur)
    speed=.66+.26*np.sin(t*14+.3)+.11*np.sin(67*t)
    friction=filt(rng.normal(size=len(t)),[1450,7150],'band')
    grain=filt(rng.normal(size=len(t)),[490,2020],'band')
    fiber=filt(rng.normal(size=len(t)),65)
    env=np.sin(pi*t/dur)**.69*(speed+.8*fiber)
    s=(friction+.7*grain)*env*(1+.12*np.cos(2*pi*112*t))
    hit(bus,at,norm(s,amp),1,pan)
def bubble(at,key,volume):
    t=tvec(.39)
    # rounded cavity and a tiny ceramic transient
    f=hz(key)
    wave=twopi*f*(t-.018*(1-np.exp(-t/.029)))
    y=(np.sin(wave)+.27*np.sin(2.01*wave-.2)*np.exp(-t*15)+.10*np.sin(3.05*wave))
    tap=filt(rng.normal(size=len(t)),[500,3700],'band')*.50*np.exp(-t/.012)
    y=(y*np.exp(-t/.051)*(1-np.exp(-t/.0024))+tap)*np.minimum(1,t/.001)
    hit(bus,at,y,volume,-.22)
    hit(bus,at+.064,keys(key+7,.62),volume*.36,.09)
def scan(at):
    t=tvec(.285)
    n=filt(rng.normal(size=len(t)),[190,1670],'band')
    wave=norm(n*np.sin(pi*t/.285)**3,-39)
    hit(bus,at,wave,1,.27)
dry=voice();music=score()
nib(.11,.33,-38,-.17)
for e in track['effects']:
    at=e['start']/24
    if e['kind']=='circle':
        nib(at,.26,-34,-.13);nib(at+.285,.16,-37,.1)
        hit(bus,at,beat(),.12)
        hit(bus,at+.03,keys(74,.68),.062)
    elif e['kind']=='hero':
        scan(max(0,at-.17));hit(bus,at,beat(),.16)
        hit(bus,at+.02,keys(81,.94),.075)
        hit(bus,at+.08,keys(88,.63),.033)
    elif e['kind']=='people':
        for i,f in enumerate(e['at']):
            scan(f/24)
            for step in range(7):
                hit(bus,f/24+.04*step,keys((81-step if i else 69+step),.21),.028)
    else:
        for i,f in enumerate(e['at']):bubble(f/24+.04,[74,77,81][i],.084)
    music*=np.interp(time-at,[-.22,0,.45],[1,.45,1])[:,None]
for q in track['cues']:
    if '*' in q['text'] and not q.get('fx'):hit(bus,q['accent']/24,keys(72,.48),.048)
fx=space(bus,.12)
fx[-9600:]*=np.linspace(1,0,9600)[:,None]
save('dialogue',dry);save('fx',fx);save('music',music)
save('master',limit(dry+music+fx,-1.95))

if (job/'settings.json').is_file():
    from review_cuts import review
    review(job)
