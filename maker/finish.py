"""Last step in the cloud: are all clips there and good? -> colour, lips, cover, film, checks, text -> release work-<id>."""
import sys,os,re,subprocess,time,shutil
from concurrent.futures import ThreadPoolExecutor
from run import sh,gh,J,assets,put,get,unpack,movers,out,R
ROUNDS=3
def again(i,rnd,why):
    print('another round:',why,flush=True);gh('workflow','run','make.yml','-R',R,'-f',f'id={i}','-f',f'round={rnd+1}')
def judge(D,P,names):
    """a second pair of eyes looks at five moments of every new clip. Returns {name: fault}"""
    from ai import ask
    I={};bad={};N=[n for n in names if n not in (J(D+'/seen.json',[]) or [])]
    for n in N:
        f=f'{D}/{n}_j.jpg';sh('ffmpeg','-v','error','-y','-i',f'{D}/ok/{n}.mp4','-vf','fps=5/3,scale=300:-1,tile=5x1','-frames:v','1',f);I[n]=open(f,'rb').read()
    for k in range(0,len(N),5):
        G=N[k:k+5];pic={s['n']:s['pic'] if s['pic']!='made' else s['move'] for s in P['scenes'] if s.get('pic')}
        ok=lambda r:None if [x.get('name') for x in r.get('clips',[])]==G else 'one entry per clip, same order and names'
        try:r=ask('Each picture shows five moments of one short clip of an animated film, left to right. In this order:\n'+'\n'.join(f'{n}: {pic[n]}' for n in G)+'\nReturn JSON {"clips":[{"name":"...","ok":true,"why":""}]}. ok=false only for a heavy fault that every viewer would see at once: a face or body that melts or changes into another person, extra heads or arms, the picture falling apart, or black frames. Small blur, simple hands and slow movement are fine.',ok,.1,images=[I[n] for n in G])
        except RuntimeError as e:print('clips could not be judged:',str(e)[:200]);return bad
        bad.update({x['name']:x['why'] for x in r['clips'] if not x['ok']})
    return bad
def still(D,n):
    """after all rounds: a slow camera move over the picture, so that the reel never waits for one clip"""
    print('still picture for',n);sh('ffmpeg','-v','error','-y','-loop','1','-i',f'{D}/shots/{n}.jpg','-vf',"scale=1408:-2,zoompan=z='1+0.0016*on':x='iw/2-(iw/zoom/2)':y='ih*.45-(ih/zoom*.45)':d=1:s=704x1280:fps=24",'-t','3.04','-c:v','libx264','-crf','14','-pix_fmt','yuv420p',f'{D}/raw/{n}.mp4')
def check(D,T):
    f=D+'/final.mp4';e=subprocess.run(['ffmpeg','-hide_banner','-nostats','-i',f,'-vf','blackdetect=d=0.15:pix_th=0.08,freezedetect=n=0.0008:d=0.9','-af','ebur128=peak=true','-f','null','-'],capture_output=True,text=True).stderr
    p=subprocess.run(['ffprobe','-v','error','-show_entries','stream=codec_type,width,height,r_frame_rate,duration','-of','csv=p=0',f],capture_output=True,text=True).stdout;d=float(subprocess.run(['ffprobe','-v','error','-show_entries','format=duration','-of','csv=p=0',f],capture_output=True,text=True).stdout)
    s=e[e.rfind('Summary'):];L=float(re.search(r'I:\s+(-?[\d.]+)',s)[1]);K=float(re.search(r'Peak:\s+(-?[\d.]+)',s)[1]);bad=[]
    if '1080,1920' not in p or 'audio' not in p:bad.append('wrong size or no sound')
    if abs(d-T['dur'])>.25:bad.append(f'length {d:.2f} instead of {T["dur"]:.2f}')
    if not -15.5<L<-12.5 or K>-.8:bad.append(f'loudness {L} LUFS, peak {K}')
    if 'black_start' in e:bad.append('black: '+' '.join(re.findall(r'black_start:[\d.]+',e)))
    fr=[float(x) for x in re.findall(r'freeze_start: ([\d.]+)',e)]
    if [x for x in fr if x<T['dur']-1.2]:bad.append(f'frozen at {fr}')
    print(f'final {d:.2f} s, {L} LUFS, peak {K} dBFS, faults: {bad or "none"}',flush=True);return bad
def main(i,rnd):
    P0=None;D=unpack(i);A=assets(i);P=J(D+'/plan.json');N=movers(P)
    if 'final.mp4' in A and os.environ.get('AGAIN')!='1':print('already finished');return
    miss=[n for n in N if f'clip_{n}.mp4' not in A]
    if miss and rnd<ROUNDS:again(i,rnd,f'missing {miss}');return
    lips=[s['n'] for s in P['scenes'] if s.get('lips')];sh('bash','maker/tools.sh',*(['lips'] if lips else []))
    os.makedirs(D+'/raw',exist_ok=True);os.makedirs(D+'/ok',exist_ok=True);get(i,'clip_*.mp4',D+'/raw')
    for n in N:
        if os.path.exists(f'{D}/raw/clip_{n}.mp4'):os.replace(f'{D}/raw/clip_{n}.mp4',f'{D}/raw/{n}.mp4')
    t=time.time();have=[n for n in N if n not in miss]                    # the colour first: the raw clips have blue patches that tone.py takes away, the judge must not see them
    with ThreadPoolExecutor(4) as E:list(E.map(lambda n:sh(sys.executable,'maker/tone.py',f'{D}/raw/{n}.mp4',f'{D}/ok/{n}.mp4'),have))
    print(f'colour {time.time()-t:.0f} s',flush=True);bad=judge(D,P,have);print('clips judged, faulty:',bad or 'none',flush=True)
    if bad and rnd==1:
        for n in bad:gh('release','delete-asset',f'work-{i}',f'clip_{n}.mp4','-y','-R',R)
        again(i,rnd,f'faulty {list(bad)}');return
    if len(miss)>4:raise SystemExit(f'too many clips missing after {rnd} rounds: {miss}')
    for n in list(bad)[:max(0,4-len(miss))]:miss.append(n)                # still faulty after a second try: its picture with a camera move is better
    for n in miss:still(D,n);shutil.copy(f'{D}/raw/{n}.mp4',f'{D}/ok/{n}.mp4')
    sh('bash','-c','openssl enc -d -aes-256-cbc -pbkdf2 -iter 200000 -pass env:PACK_KEY -in secure/pack.enc | tar -xf - ./assets')
    sh('ffmpeg','-v','error','-y','-i',D+'/voice.flac',D+'/voice.wav')
    import film,cover;T=J(D+'/times.json')
    for n in lips:
        t=time.time();film.lipsound(D,P,T,n,D+'/say.wav')
        try:sh(sys.executable,'maker/lips.py',f'{D}/ok/{n}.mp4',D+'/say.wav',D+'/l.mp4',env=dict(os.environ,MUSETALK=os.path.abspath('mt')));os.replace(D+'/l.mp4',f'{D}/ok/{n}.mp4');print(f'lips {n} {time.time()-t:.0f} s',flush=True)
        except subprocess.CalledProcessError:print('lips failed for',n,'- the clip stays as it is')
    cover.main(D);t=time.time();film.main(D,D+'/ok');print(f'film {time.time()-t:.0f} s',flush=True)
    faults=check(D,T);sh('ffmpeg','-v','error','-y','-i',D+'/final.mp4','-vf','fps=1,scale=216:-1,tile=10x10','-frames:v','1',D+'/sheet.jpg')
    if faults:put(i,D+'/sheet.jpg');raise SystemExit('not good enough to post: '+'; '.join(faults))
    import viral;from common import save;S=J(D+'/script.json');q=S['q'];text=viral.describe(P['search'],P['marks'],q);save(D+'/post.json',dict(id=int(i),title=S['title'],text=text,ready=True,stills=miss));print(S['title']+'\n'+text)
    put(i,D+'/sheet.jpg',D+'/cover.jpg',D+'/post.json',D+'/final.mp4')
