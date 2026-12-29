"""The steps of make.yml. python maker/run.py prepare | clip <name> | finish      env ID, ROUND
The release work-<id> keeps: pack.zip (script, times, plan, pictures, voice), clip_<name>.mp4, final.mp4, cover.jpg, post.json."""
import sys,os,json,subprocess,shutil,zipfile
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)));os.chdir(ROOT);R=os.environ.get('GITHUB_REPOSITORY','bangalorewalabihari-art/fascinating-secrets')
def sh(*a,**k):return subprocess.run([str(x) for x in a],check=True,**k)
def gh(*a):return subprocess.run(['gh',*a],check=True,capture_output=True,text=True,encoding='utf8').stdout
def out(**k):
    with open(os.environ.get('GITHUB_OUTPUT',os.devnull),'a',encoding='utf8') as f:
        for a,b in k.items():f.write(f'{a}={b}\n')
def J(p,d=None):
    try:return json.load(open(p,encoding='utf8'))
    except FileNotFoundError:return d
def assets(i):
    """names of the files kept for reel i, None = not begun"""
    try:return [a['name'] for a in json.loads(gh('release','view',f'work-{i}','-R',R,'--json','assets'))['assets']]
    except subprocess.CalledProcessError as e:
        if 'not found' in (e.stderr or ''):return None
        raise
def put(i,*f):gh('release','upload',f'work-{i}',*f,'--clobber','-R',R)
def get(i,pattern,d):
    os.makedirs(d,exist_ok=True);gh('release','download',f'work-{i}','-p',pattern,'-D',d,'--clobber','-R',R)
def unpack(i):
    get(i,'pack.zip','work');D=f'work/{i}'
    with zipfile.ZipFile('work/pack.zip') as z:z.extractall(D)
    return D
def movers(P):return [s['n'] for s in P['scenes'] if s.get('pic')]
def prepare():
    i=os.environ.get('ID','').strip()
    if not i:
        import stock;i=stock.next_id()
    i=str(int(i));A=assets(i)
    if A is None or 'pack.zip' not in A:
        import begin;begin.main(i);A=assets(i)
    D=unpack(i);todo=[n for n in movers(J(D+'/plan.json')) if f'clip_{n}.mp4' not in A]
    if 'final.mp4' in A:todo=[]
    print('reel',i,'clips to make:',*todo);out(id=i,m=json.dumps(todo or ['none']),n=len(todo))
def clip(n):
    i=os.environ['ID'];D=unpack(i);s=next(s for s in J(D+'/plan.json')['scenes'] if s['n']==n)
    sh('bash','maker/clip.sh',f'{D}/shots/{n}.jpg',s['move'],f'clip_{n}.mp4',6+int(os.environ.get('ROUND') or 1));put(i,f'clip_{n}.mp4')
if __name__=='__main__':
    if os.environ.get('ENV_FILE') and not os.path.exists('.env'):open('.env','w',encoding='utf8').write(os.environ['ENV_FILE'].replace('\r',''))
    if sys.argv[1]=='finish':
        import finish;finish.main(os.environ['ID'],int(os.environ.get('ROUND') or 1))
    else:{'prepare':prepare,'clip':clip}[sys.argv[1]](*sys.argv[2:])
