"""sample of reel 2: lines 2 to 5 with moving clips, lips and graphics. python test/sample.py <folder with clips>
python test/sample.py say <out.wav> = sound for the lips of Pliny: silence until he starts his quote, then the voice."""
import sys,os,subprocess;os.chdir(os.path.join(os.path.dirname(os.path.abspath(__file__)),'..'));sys.path.insert(0,'maker');from common import *;import mg,caps
from concurrent.futures import ThreadPoolExecutor
SRC=sys.argv[1];O='work/s';os.makedirs(O,exist_ok=True);T=load('work/2/times.json');W=lambda l,a:caps.when(T,dict(line=l,at=a));A0,Z=T['starts'][1]-.1,T['ends'][4]+.2;C='#0a86c8'
R=dict(type='route',c='#19d3ff',lon0=5,lon1=85,lat0=0,lat1=50,zoom=1.25,go=.35,sail=2.0,**{'from':'रोम'},dest='केरल',way=[[12.3,41.7],[15.4,37.6],[22,34.5],[29.8,31.5],[32.6,29.6],[35.8,23.8],[39.5,17.5],[43.2,12.7],[51,12.6],[62,11.5],[76.0,10.0]])
Q=[('nani',A0,W(2,'अंदाज़न'),None),('nani2',W(2,'अंदाज़न'),W(2,'दुनिया'),dict(type='count',c=C,to=25000,top='भारतीय परिवारों के पास',unit='टन सोना')),('bank',W(2,'दुनिया'),W(3,'सोचिए'),dict(type='plate',c=C,top='इनसे भी ज़्यादा',unit='10 सबसे बड़े सरकारी बैंक',y=100)),
('port',W(3,'सोचिए'),W(3,'सामने'),dict(type='plate',c=C,top='केरल',unit='2000 साल पहले')),('route',W(3,'सामने'),W(3,'और'),R),('load',W(3,'और'),W(4,'मिर्च'),None),('feast',W(4,'मिर्च'),W(4,'तभी'),None),('pepper',W(4,'तभी'),W(5,'रोम'),dict(type='plate',c=C,top='काला सोना',unit='काली मिर्च का दूसरा नाम',y=250)),
('pliny',W(5,'रोम'),W(5,'सबूत'),dict(type='plate',c=C,top='प्लिनी',unit='लेखक',y=170)),('dig',W(5,'सबूत'),Z,dict(type='plate',c=C,top='सबूत मिला!',unit='तमिलनाडु की ज़मीन में',y=120))]
CUT={'nani2':('nani','crop=iw*.56:ih*.56:iw*.3:ih*.38,')}   # second look at the same clip, closer: a number must never cover a face
def dur(p):return float(subprocess.run(['ffprobe','-v','error','-show_entries','format=duration','-of','csv=p=0',p],capture_output=True,text=True).stdout)
def one(q):
    n,a,b,g=q;L=round((b-a)*30)/30;out=f'{O}/{n}.mp4'
    if n=='route':mg.render(g,L,out,parts=2);return
    n0,cr=CUT.get(n,(n,''));s=f'{SRC}/{n0}.mp4';d=dur(s);k=max(1,(L+.05)/d);b0=f'{O}/{n}_b.mp4'                     # a little slower when the line is longer than the clip
    vf=cr+f'setpts={k:.4f}*PTS,'+('minterpolate=fps=30:mi_mode=mci:mc_mode=aobmc:vsbmc=1,' if k>1.02 or n!='pliny' else 'fps=30,')+'scale=1080:1920:force_original_aspect_ratio=increase:flags=lanczos,crop=1080:1920,cas=0.45,setsar=1'
    ff('-i',s,'-vf',vf,'-t',str(L),'-an','-c:v','libx264','-crf','14','-preset','fast','-pix_fmt','yuv420p',b0)
    if g:mg.render(g,L,out,under=b0,parts=2)
    else:os.replace(b0,out)
if __name__=='__main__' and SRC=='say':
    a,q,z=W(5,'रोम'),W(5,'कि'),W(5,'सबूत');ff('-ss',q,'-to',z,'-i','work/2/voice.wav','-af',f'aresample=16000,aformat=channel_layouts=mono,adelay={int((q-a)*1000)}:all=1','-ar',16000,'-ac',1,sys.argv[2]);print('say',a,q,z,dur(sys.argv[2]))
elif __name__=='__main__':
    todo=[q for q in Q if len(sys.argv)<3 or q[0] in sys.argv[2:]]
    with ThreadPoolExecutor(3) as E:list(E.map(one,todo))
    J=dict(load('work/2/reel.json'));sub={'starts':T['starts'],'ends':T['ends'],'words':T['words'],'dur':T['dur']};key={'सोना','टन','रोम','केरल','मिर्च','सिक्के','तमिलनाडु','काली','प्लिनी'};Y=caps.PAL['cyan'][0]
    G=[g for g in caps.groups(J,sub) if A0<=g[0]<Z];o='[Script Info]\nPlayResX: 1080\nPlayResY: 1920\nWrapStyle: 2\n[V4+ Styles]\nFormat: Name,Fontname,Fontsize,PrimaryColour,OutlineColour,BackColour,Bold,BorderStyle,Outline,Shadow,Alignment,MarginL,MarginR,MarginV\nStyle: A,Mukta ExtraBold,124,&H00FFFFFF,&H00101010,&H80000000,0,1,8,4,2,40,40,400\n[Events]\nFormat: Layer,Start,End,Style,Text\n'
    for k,(a,w,e) in enumerate(G):
        b=min(G[k+1][0] if k+1<len(G) else e+.25,e+.35);z=caps.fit(' '.join(w),'A',124)
        o+=f'Dialogue: 0,{caps.tm(max(0,a-A0))},{caps.tm(b-A0)},A,{{\\fs{z}\\fscx90\\fscy90\\t(0,100,\\fscx100\\fscy100)}}'+' '.join('{\\c%s}%s{\\c%s}'%(Y,x,caps.WH) if caps.plain(x) in key else x for x in w)+'\n'
    open(O+'/cap.ass','w',encoding='utf8').write(o);open(O+'/list.txt','w').write(''.join(f"file '{n}.mp4'\n" for n,*_ in Q))
    S=[('whoosh',a,.24) for n,a,b,g in Q[1:]]+[('pop',W(2,'अंदाज़न')+.1,.3),('boom',W(2,'टन'),.6),('chime',W(3,'सोना'),.4),('boom',W(4,'काला'),.5),('chime',W(5,'सोने'),.4)];I=['-ss',str(A0),'-t',str(Z-A0),'-i','work/2/bed.wav'];F=[]
    for k,(f,t,v) in enumerate(S,1):I+=['-i',f'assets/{f}.wav'];F.append(f'[{k}:a]aresample=48000,aformat=channel_layouts=stereo,volume={v},adelay={int(max(0,t-A0-.1)*1000)}:all=1[s{k}]')
    ff(*I,'-filter_complex',';'.join(F)+';[0:a]aresample=48000,aformat=channel_layouts=stereo[m];[m]'+''.join(f'[s{k}]' for k in range(1,len(S)+1))+f'amix=inputs={len(S)+1}:duration=first:normalize=0,loudnorm=I=-14:TP=-1.5:LRA=11,aresample=48000[a]','-map','[a]',O+'/a.wav')
    import shutil;shutil.copytree('fonts',O+'/fonts',dirs_exist_ok=True)
    subprocess.run(['ffmpeg','-y','-v','error','-f','concat','-i','list.txt','-i','a.wav','-vf','ass=cap.ass:fontsdir=fonts','-c:v','libx264','-preset','medium','-crf','18','-pix_fmt','yuv420p','-c:a','aac','-b:a','192k','-shortest','-movflags','+faststart','sample.mp4'],check=True,cwd=O);print('sample',dur(O+'/sample.mp4'))
