"""A new reel in the cloud: script (a checked one from reels/<id>, else written now) -> voice -> plan -> pictures -> release work-<id>.
What is finished when a try stops is kept in the release draft-<id>; the next try goes on from there and spends nothing twice."""
import sys,os,shutil,subprocess,zipfile
from run import sh,gh,J,R,ROOT
def restore(i,D):
    try:gh('release','download',f'draft-{i}','-p','draft.zip','-D','work','--clobber','-R',R)
    except subprocess.CalledProcessError:return
    with zipfile.ZipFile('work/draft.zip') as z:z.extractall(D)
    os.makedirs(f'reels/{i}',exist_ok=True)
    for f in os.listdir(D+'/src') if os.path.isdir(D+'/src') else []:
        if not os.path.exists(f'reels/{i}/{f}'):shutil.copy(f'{D}/src/{f}',f'reels/{i}/{f}')
    print('going on from the last try:',*sorted(os.listdir(D)),flush=True)
def keep(i,D):
    os.makedirs(D+'/src',exist_ok=True)
    for f in('facts.json','script.json'):
        if os.path.exists(f'reels/{i}/{f}'):shutil.copy(f'reels/{i}/{f}',f'{D}/src/{f}')
    with zipfile.ZipFile('work/draft.zip','w',zipfile.ZIP_STORED) as z:
        for a,_,F in os.walk(D):
            for f in F:p=os.path.join(a,f);z.write(p,os.path.relpath(p,D))
    if subprocess.run(['gh','release','view',f'draft-{i}','-R',R],capture_output=True).returncode:gh('release','create',f'draft-{i}','-R',R,'--prerelease','--title',f'unfinished work of reel {i}','--notes','Kept by begin.py for the next try')
    gh('release','upload',f'draft-{i}','work/draft.zip','--clobber','-R',R);print('kept for the next try',flush=True)
def steps(i,D):
    from common import save
    f=f'reels/{i}/script.json'
    if not os.path.exists(f):sh(sys.executable,'maker/script.py',i)
    if J(D+'/script.json') not in(None,J(f)):                             # the script was changed since: everything new
        shutil.rmtree(D);os.makedirs(D)
    shutil.copy(f,D+'/script.json');S=J(f);save(D+'/reel.json',dict(id=int(i),lines=S['lines'],say=S.get('say',{}),hear=S.get('hear',{}),music_from=58))
    if not(os.path.exists(D+'/times.json') and os.path.exists(D+'/voice.wav')):sh(sys.executable,'maker/voice.py',D)
    g=f'reels/{i}/plan.json'
    if not os.path.exists(D+'/plan.json'):shutil.copy(g,D+'/plan.json') if os.path.exists(g) else sh(sys.executable,'maker/plan.py',D)
    sh(sys.executable,'maker/shots.py',D)
def main(i):
    print('new reel',i,flush=True);sh('bash','-c','sudo apt-get update -qq; sudo apt-get install -y -qq ffmpeg >/dev/null 2>&1; pip install -q numpy==1.26.4 soundfile pillow faster-whisper==1.2.1')
    sh('bash','-c','openssl enc -d -aes-256-cbc -pbkdf2 -iter 200000 -pass env:PACK_KEY -in secure/pack.enc | tar -xf - ./assets')
    D=f'work/{i}';os.makedirs(D,exist_ok=True);restore(i,D)
    try:steps(i,D)
    except BaseException:keep(i,D);raise
    sh('ffmpeg','-v','error','-y','-i',D+'/voice.wav',D+'/voice.flac');P=J(D+'/plan.json')
    with zipfile.ZipFile('work/pack.zip','w',zipfile.ZIP_STORED) as z:
        for x in('script.json','times.json','plan.json','voice.flac','shots/cover.jpg',*(f"shots/{s['n']}.jpg" for s in P['scenes'] if s.get('pic'))):z.write(f'{D}/{x}',x)
    from PIL import Image
    N=[s['n'] for s in P['scenes'] if s.get('pic')]+['cover'];W=Image.new('RGB',(6*240,(len(N)+5)//6*420))
    for k,n in enumerate(N):W.paste(Image.open(f'{D}/shots/{n}.jpg').resize((240,420)),(k%6*240,k//6*420))
    W.save('work/pictures.jpg',quality=88);gh('release','create',f'work-{i}','-R',R,'--prerelease','--title',f'work files of reel {i}','--notes','Work files, made by make.yml','work/pack.zip','work/pictures.jpg')
    subprocess.run(['gh','release','delete',f'draft-{i}','-y','--cleanup-tag','-R',R],capture_output=True)
