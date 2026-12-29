"""Clips + plan + voice -> final.mp4. python maker/film.py <reel folder> <folder with clips> [scene names]
plan.json: scenes in order; each hangs on a word ("line" + "at"). pic/move = own clip, use = second look at another clip (crop=[x,y,size]), g = graphic over it, lips = word from which the lips follow the voice."""
import sys,os,shutil
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)));from common import *;import mg,caps
from concurrent.futures import ThreadPoolExecutor
CPU=os.cpu_count() or 4;COVER=.5                                      # the cover stands at the very end: Instagram takes it from there, the opening stays free
def dur(p):return float(subprocess.run(['ffprobe','-v','error','-show_entries','format=duration','-of','csv=p=0',p],capture_output=True,text=True,check=True).stdout)
def cuts(P,T):
    S=[dict(s) for s in P['scenes']]
    for i,s in enumerate(S):s['a']=0 if i==0 else T['starts'][s['line']-1]-.1 if not s.get('at') else caps.when(T,dict(line=s['line'],at=s['at']))
    for s,z in zip(S,[s['a'] for s in S[1:]]+[T['dur']]):s['z']=z
    bad=[f"{s['n']} {s['z']-s['a']:.1f}" for s in S if not 1.0<=s['z']-s['a']<=6.2]
    if bad:raise ValueError('scene lengths out of 1.0 to 6.2 s: '+', '.join(bad))
    F=[round(s['a']*30) for s in S]+[round(T['dur']*30)]                   # whole frames, so that nothing drifts from the voice
    for s,a,b in zip(S,F,F[1:]):s['L']=(b-a)/30
    return S
def base(s,src,out):
    """the clip in full size, a little slower when the line is longer than the clip"""
    d=dur(src);k=max(1,(s['L']+.05)/d);c=s.get('crop');cr=f'crop=iw*{c[2]}:ih*{c[2]}:iw*{c[0]}:ih*{c[1]},' if c else ''
    ff('-i',src,'-vf',cr+f'setpts={k:.4f}*PTS,'+('fps=30,' if s.get('lips') else 'minterpolate=fps=30:mi_mode=mci:mc_mode=aobmc:vsbmc=1,')+'scale=1080:1920:force_original_aspect_ratio=increase:flags=lanczos,crop=1080:1920,cas=0.45,setsar=1,tpad=stop_mode=clone:stop_duration=1','-t',f"{s['L']:.4f}",'-an','-c:v','libx264','-crf','14','-preset','fast','-pix_fmt','yuv420p',out)
def scene(s,C,O):
    out=f"{O}/{s['n']}.mp4";g=s.get('g')
    if g and g['type']=='route':mg.render(g,s['L'],out,parts=2);return
    b=f"{O}/{s['n']}_b.mp4";base(s,f"{C}/{s.get('use') or s['n']}.mp4",b)
    if g:mg.render(g,s['L'],out,under=b,parts=2)
    else:os.replace(b,out)
def lipsound(D,P,T,n,out):
    """silence until the person begins to speak, then the voice"""
    s=next(s for s in cuts(P,T) if s['n']==n);q=caps.when(T,dict(line=s['line'],at=s['lips'])) if isinstance(s['lips'],str) else s['a']
    ff('-ss',q,'-to',s['z'],'-i',D+'/voice.wav','-af',f"aresample=16000,aformat=channel_layouts=mono,adelay={int((q-s['a'])*1000)}:all=1",'-ar',16000,'-ac',1,out)
def bed(D,dur_,frm=58):
    ff('-i',D+'/voice.wav','-stream_loop',-1,'-ss',frm,'-i',ROOT+'/assets/music.mp3','-filter_complex',f'[0:a]aformat=channel_layouts=stereo,asplit=2[v][k];[1:a]aresample=48000,aformat=channel_layouts=stereo,atrim=0:{dur_},loudnorm=I=-28.5:TP=-8:LRA=7,aresample=48000,afade=t=in:d=0.3,afade=t=out:st={dur_-1.3}:d=1.3[m];[m][k]sidechaincompress=threshold=0.08:ratio=1.5:attack=60:release=600[d];[v][d]amix=inputs=2:duration=first:normalize=0,loudnorm=I=-14:TP=-1.5:LRA=11,aresample=48000[a]','-map','[a]',D+'/bed.wav')
def captions(P,T,out,end):
    Y=caps.PAL[P['color']][0];key={caps.plain(k) for k in P['key']};G=caps.groups(None,T)
    o='[Script Info]\nPlayResX: 1080\nPlayResY: 1920\nWrapStyle: 2\n[V4+ Styles]\nFormat: Name,Fontname,Fontsize,PrimaryColour,OutlineColour,BackColour,Bold,BorderStyle,Outline,Shadow,Alignment,MarginL,MarginR,MarginV\nStyle: A,Mukta ExtraBold,124,&H00FFFFFF,&H00101010,&H80000000,0,1,8,4,2,40,40,400\n[Events]\nFormat: Layer,Start,End,Style,Text\n'
    for k,(a,w,e) in enumerate(G):
        b=min(G[k+1][0] if k+1<len(G) else e+.25,e+.35,end);z=caps.fit(' '.join(w),'A',124)
        o+=f'Dialogue: 0,{caps.tm(a)},{caps.tm(b)},A,{{\\fs{z}\\fscx90\\fscy90\\t(0,100,\\fscx100\\fscy100)}}'+' '.join('{\\c%s}%s{\\c%s}'%(Y,x,caps.WH) if caps.plain(x) in key else x for x in w)+'\n'
    open(out,'w',encoding='utf8').write(o)
def sounds(S):
    """a soft whoosh on a cut now and then, pop under a plate, boom under a number, chime on a map"""
    V=dict(pop=.3,boom=.55,chime=.4,whoosh=.24,click=.4);O=[];last=-9
    for s in S:
        k=s.get('s') or {'plate':'pop','count':'boom','bars':'pop','route':'chime'}.get((s.get('g') or {}).get('type'))
        if k and k!='none':O.append((k,s['a']+(.1 if k=='pop' else 0),V[k]))
        if s['a']>0 and s['a']-last>2.4:O.append(('whoosh',s['a']-.1,V['whoosh']));last=s['a']
    return O
def main(D,C,names=()):
    P,T=load(D+'/plan.json'),load(D+'/times.json');S=cuts(P,T);O=D+'/film';os.makedirs(O,exist_ok=True)
    with ThreadPoolExecutor(max(2,CPU-1)) as E:list(E.map(lambda s:scene(s,C,O),[s for s in S if not names or s['n'] in names]))
    if names:return
    end=T['dur']-COVER;captions(P,T,O+'/cap.ass',end);open(O+'/list.txt','w').write(''.join(f"file '{s['n']}.mp4'\n" for s in S))
    bed(D,T['dur'],P.get('music_from',58));I=['-i',D+'/bed.wav'];F=[];X=sounds(S)
    for k,(f,t,v) in enumerate(X,1):I+=['-i',f'{ROOT}/assets/{f}.wav'];F.append(f'[{k}:a]aresample=48000,aformat=channel_layouts=stereo,volume={v},adelay={int(max(0,t)*1000)}:all=1[s{k}]')
    ff(*I,'-filter_complex',';'.join(F)+';[0:a]aresample=48000,aformat=channel_layouts=stereo[m];[m]'+''.join(f'[s{k}]' for k in range(1,len(X)+1))+f'amix=inputs={len(X)+1}:duration=first:normalize=0,loudnorm=I=-14:TP=-1.5:LRA=11,aresample=48000,alimiter=limit=0.84:level=0[a]','-map','[a]',O+'/a.wav')
    shutil.copytree(ROOT+'/fonts',O+'/fonts',dirs_exist_ok=True);shutil.copy(D+'/cover.jpg',O+'/cover.jpg')
    subprocess.run(['ffmpeg','-y','-v','error','-f','concat','-i','list.txt','-i','a.wav','-loop','1','-framerate','30','-i','cover.jpg','-filter_complex',f"[0:v]ass=cap.ass:fontsdir=fonts[v];[2:v]scale=1080:1920,setsar=1[c];[v][c]overlay=enable='gte(t,{end:.3f})':shortest=1,format=yuv420p[o]",'-map','[o]','-map','1:a','-t',f"{T['dur']:.3f}",'-c:v','libx264','-preset','medium','-crf','19','-maxrate','14M','-bufsize','28M','-pix_fmt','yuv420p','-r','30','-c:a','aac','-b:a','192k','-movflags','+faststart','final.mp4'],check=True,cwd=O)
    shutil.move(O+'/final.mp4',D+'/final.mp4')
if __name__=='__main__':main(sys.argv[1],sys.argv[2],sys.argv[3:])
