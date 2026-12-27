"""Ajay's voice for one reel, checked by ear (Whisper), powerful mix, music under it. python maker/voice.py <reel folder>
Reads <reel>/reel.json, writes voice.wav, bed.wav (voice + music) and times.json (line and word times)."""
import sys,os,re,json,subprocess,numpy as np,soundfile as sf
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)));from common import *;from align import align,ratio,wrong_numbers,nz
SR=48000;CPU=int(os.environ.get('THREADS',os.cpu_count() or 4))
# mood: takes (expressivity, speed), longest pause inside the line, pause after it, tempo
MOOD={'hook':([(2,1.1),(1,1.1)],.18,.32,1),'story':([(1,1.1),(2,1.05)],.30,.32,1),'fact':([(1,1.1),(1,1.05)],.22,.28,1),'twist':([(2,1.1),(1,1.05)],.26,.36,1),'grave':([(-1,.95),(0,1.0)],.42,.5,.86),'ask':([(1,1.1),(2,1.05)],.20,.3,1)}
EXTRA=[(1,1.0),(0,1.05),(0,1.0)]                                   # further tries when no take is clear enough
GOOD,LEAST=.86,.68
_w=None
def hear(x,words=False):
    global _w
    from faster_whisper import WhisperModel
    _w=_w or WhisperModel('large-v3-turbo',device='cpu',compute_type='int8',cpu_threads=CPU)
    z=np.concatenate([np.zeros(4800,np.float32),x,np.zeros(8000,np.float32)]);G=list(_w.transcribe(z,language='hi',beam_size=1,condition_on_previous_text=False,word_timestamps=words)[0])
    return [[w.word.strip(),w.start-.3,w.end-.3] for g in G for w in g.words] if words else ' '.join(g.text.strip() for g in G)
def to16(x):
    n=len(x)//3*3;return np.convolve(x[:n],np.ones(3)/3,'same')[1::3].astype(np.float32)
env_=lambda x:np.sqrt((x[:len(x)//480*480].reshape(-1,480)**2).mean(1)+1e-12)
def pitch(x):
    F=[x[k:k+960] for k in range(0,len(x)-960,320)];e=np.array([np.sqrt((f**2).mean()) for f in F]);o=[]
    for f,v in zip(F,e):
        if v<e.max()*.15:continue
        f=f-f.mean();c=np.fft.irfft(np.abs(np.fft.rfft(f,2048))**2)[:240];c=c/c[0]/(1-np.arange(240)/960);k=50+int(np.argmax(c[50:230]))
        if c[k]>.55:o.append(16000/k)
    if len(o)<8:return 0
    s=12*np.log2(np.array(o)/np.median(o));return float(np.percentile(s,90)-np.percentile(s,10))
def takes(D,J):
    """the clearest and liveliest take of every line; new tries when Whisper cannot follow it"""
    names={**J.get('hear',{}),**J.get('say',{})};os.makedirs(D+'/takes',exist_ok=True);P=[]
    def text(i):
        t=J['lines'][i]['text']
        for a,b in J.get('say',{}).items():t=t.replace(a,b)
        return t
    def rec(j):
        i,k,(x,v)=j;p=f'{D}/takes/{i}_{k}.wav'
        if not os.path.exists(p):speak(text(i),p,v,x)
        return i,p
    jobs=[(i,k,s) for i,l in enumerate(J['lines']) for k,s in enumerate(MOOD[l['mood']][0])]
    F={}
    for i,p in ThreadPoolExecutor(3).map(rec,jobs):F.setdefault(i,[]).append(p)
    for i,l in enumerate(J['lines']):
        best=[];k=len(F[i])
        def judge(p):
            x=to16(sf.read(p,dtype='float32')[0]);h=hear(x);r=ratio(l['text'],h,names);b=wrong_numbers(l['text'],h);best.append((r-.25*bool(b)+min(pitch(x),12)*.004,r-.25*bool(b),p,h))
        for p in F[i]:judge(p)
        for s in EXTRA:
            if max(b[1] for b in best)>=GOOD:break
            judge(rec((i,k,s))[1]);k+=1
        b=max(best);print(f'{i:2} {l["mood"]:5} {os.path.basename(b[2])} clear {b[1]:.2f} of {len(best)} takes | {b[3][:110]}',flush=True)
        if b[1]<LEAST:raise RuntimeError(f'line {i+1} is not clear in any take ({b[1]:.2f}): {b[3]}')
        P.append(b[2])
    return P
def tidy(x,cap):
    e=env_(x);on=e>max(e.max()*.02,1e-4);i=np.where(on)[0];a,b=max(0,i[0]-2),min(len(e),i[-1]+6);out=[];q=a
    while q<b:
        r=q
        while r<b and on[r]==on[q]:r+=1
        s=x[q*480:r*480]
        if not on[q] and (r-q)*.01>cap:h=int(cap*SR/2);s=np.concatenate([s[:h],s[-h:]])
        out.append(s);q=r
    y=np.concatenate(out);f=int(.006*SR);y[:f]*=np.linspace(0,1,f);f=int(.03*SR);y[-f:]*=np.linspace(1,0,f);return y
def tempo(D,x,k):sf.write(D+'/_a.wav',x,SR);ff('-i',D+'/_a.wav','-af',f'atempo={k:.4f}',D+'/_b.wav');return sf.read(D+'/_b.wav',dtype='float32')[0]
def rate(t,p):e=env_(p);return len(re.findall(r'[\u0900-\u097fA-Za-z]',t))/((e>e.max()*.02).sum()*.01)      # speaking time only
CHAIN='highpass=f=65,equalizer=f=135:t=q:w=1:g=3,equalizer=f=350:t=q:w=1.2:g=-1.5,equalizer=f=3000:t=q:w=1.3:g=2.5,acompressor=threshold=-22dB:ratio=3:attack=8:release=120:makeup=4,loudnorm=I=-15:TP=-1.5:LRA=7'
def build(D,J,files):
    L=J['lines'];T=[l['text'] for l in L];M=[MOOD[l['mood']] for l in L];P=[tidy(sf.read(f,dtype='float32')[0],m[1]) for f,m in zip(files,M)]
    R=[rate(t,p) for t,p in zip(T,P)];goal=np.median(R)*1.04
    P=[tempo(D,p,min(1.15,max(.88,goal*m[3]/r))) for p,m,r in zip(P,M,R)];P=[p*(.09/np.sqrt((p[np.abs(p)>.01]**2).mean())) for p in P]
    x=[np.zeros(int(.12*SR))];st=[]
    for i,p in enumerate(P):
        g=0 if i+1==len(P) else max(M[i][2],.42 if L[i+1]['mood'] in('twist','grave') else 0);st.append(sum(map(len,x))/SR);x+=[p,np.zeros(int(g*SR))]
    x.append(np.zeros(int(1.4*SR)));dur=sum(map(len,x))/SR;sf.write(D+'/joined.wav',np.concatenate(x).astype(np.float32),SR)
    ff('-i',D+'/joined.wav','-af',CHAIN,'-ar',SR,'-ac',1,D+'/voice.wav')
    ff('-i',D+'/voice.wav','-stream_loop',-1,'-ss',J.get('music_from',58),'-i',ROOT+'/assets/music.mp3','-filter_complex',f'[0:a]aformat=channel_layouts=stereo,asplit=2[v][k];[1:a]aresample=48000,aformat=channel_layouts=stereo,atrim=0:{dur},loudnorm=I=-28.5:TP=-8:LRA=7,aresample=48000,afade=t=in:d=0.3,afade=t=out:st={dur-1.3}:d=1.3[m];[m][k]sidechaincompress=threshold=0.08:ratio=1.5:attack=60:release=600[d];[v][d]amix=inputs=2:duration=first:normalize=0,loudnorm=I=-14:TP=-1.5:LRA=11,aresample=48000[a]','-map','[a]',D+'/bed.wav')
    return st,[s+len(p)/SR for s,p in zip(st,P)],dur,[round(rate(t,p),1) for t,p in zip(T,P)]
def check(D,R):
    """hiss in the pauses, holes, speed: a voice that fails is never used"""
    y=sf.read(D+'/voice.wav')[0];n=960;F=y[:len(y)//n*n].reshape(-1,n);rm=np.sqrt((F**2).mean(1));S=np.abs(np.fft.rfft(F*np.hanning(n)))/n*2;fr=np.fft.rfftfreq(n,1/SR);h=20*np.log10(np.sqrt((S[:,fr>3000]**2).sum(1)/2)+1e-9);q=rm<rm.max()*.01
    s=np.where(rm>rm.max()*.02)[0];hole=float(np.diff(s).max()*.02);hiss=float(np.median(h[q])) if q.any() else -99
    print('hiss in the pauses %.0f dB, longest pause %.2f s, letters a second %.1f to %.1f'%(hiss,hole,min(R),max(R)))
    if hiss>-60:raise RuntimeError('the pauses hiss')
    if hole>1.0:raise RuntimeError('a hole in the voice')
def times(D,J,st,en,dur):
    names={**J.get('hear',{}),**J.get('say',{})};ff('-i',D+'/voice.wav','-ar',16000,D+'/voice16.wav');x=sf.read(D+'/voice16.wav',dtype='float32')[0];W=[];H=[]
    for i,l in enumerate(J['lines']):
        a,b=st[i],en[i];w=[[t,max(a,min(b,a+s)),max(a,min(b,a+e))] for t,s,e in hear(x[int(a*16000):int((b+.05)*16000)],True)];A,t,hit=align(l['text'],w,a,b,names);W.append([[p,round(q,2)] for p,q in zip(A,t)]);H.append(hit)
    print('words found:',' '.join('%.0f%%'%(h*100) for h in H))
    if min(H)<.5:raise RuntimeError(f'the words of line {H.index(min(H))+1} could not be timed')
    save(D+'/times.json',dict(starts=[round(s,3) for s in st],ends=[round(s,3) for s in en],dur=round(dur,3),words=W))
if __name__=='__main__':
    D=sys.argv[1];J=load(D+'/reel.json');st,en,dur,R=build(D,J,takes(D,J));print('length %.1f s'%dur);check(D,R);times(D,J,st,en,dur)
