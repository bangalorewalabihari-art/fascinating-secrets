"""A new reel in the cloud: script (a checked one from reels/<id>, else written now) -> voice -> plan -> pictures -> release work-<id>."""
import sys,os,shutil,zipfile
from run import sh,gh,J,R,ROOT
def main(i):
    from common import save
    print('new reel',i,flush=True);sh('bash','-c','sudo apt-get update -qq; sudo apt-get install -y -qq ffmpeg >/dev/null 2>&1; pip install -q numpy==1.26.4 soundfile pillow faster-whisper==1.2.1')
    sh('bash','-c','openssl enc -d -aes-256-cbc -pbkdf2 -iter 200000 -pass env:PACK_KEY -in secure/pack.enc | tar -xf - ./assets')
    f=f'reels/{i}/script.json';D=f'work/{i}';os.makedirs(D,exist_ok=True)
    if not os.path.exists(f):sh(sys.executable,'maker/script.py',i)
    shutil.copy(f,D+'/script.json');S=J(f);save(D+'/reel.json',dict(id=int(i),lines=S['lines'],say=S.get('say',{}),hear=S.get('hear',{}),music_from=58))
    sh(sys.executable,'maker/voice.py',D);g=f'reels/{i}/plan.json';shutil.copy(g,D+'/plan.json') if os.path.exists(g) else sh(sys.executable,'maker/plan.py',D);sh(sys.executable,'maker/shots.py',D)
    sh('ffmpeg','-v','error','-y','-i',D+'/voice.wav',D+'/voice.flac');P=J(D+'/plan.json')
    with zipfile.ZipFile('work/pack.zip','w',zipfile.ZIP_STORED) as z:
        for x in('script.json','times.json','plan.json','voice.flac','shots/cover.jpg',*(f"shots/{s['n']}.jpg" for s in P['scenes'] if s.get('pic'))):z.write(f'{D}/{x}',x)
    from PIL import Image
    N=[s['n'] for s in P['scenes'] if s.get('pic')]+['cover'];W=Image.new('RGB',(6*240,(len(N)+5)//6*420))
    for k,n in enumerate(N):W.paste(Image.open(f'{D}/shots/{n}.jpg').resize((240,420)),(k%6*240,k//6*420))
    W.save('work/pictures.jpg',quality=88);gh('release','create',f'work-{i}','-R',R,'--prerelease','--title',f'work files of reel {i}','--notes','Work files, made by make.yml','work/pack.zip','work/pictures.jpg')
