"""Makes and checks the pictures of plan.json. python maker/shots.py <reel folder> [names]      About 107 neurons a picture, 10,000 a day are free."""
import sys,os,io,re
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)));from common import *
from concurrent.futures import ThreadPoolExecutor
from PIL import Image
from ai import ask
from pics import ST,E1,E0
GROWN=' Grown-ups are clearly grown-up: mature faces with a strong jaw, broad shoulders, tall adult bodies, normal sized heads and hats.'
NOBODY=re.compile(r'\b(no|without) (people|persons?|humans?)\b',re.I);LAND='High-end 3D animated feature film still of a landscape without any people or faces, richly detailed, physically based materials, cinematic lighting, volumetric light, global illumination, vertical 9:16 composition. '
LIMIT=int(os.environ.get('PICTURES','75'));made=0
def make(prompt,refs,seed,path):
    global made
    if made>=LIMIT:raise RuntimeError(f'the limit of {LIMIT} pictures is reached')
    made+=1;b=picture(prompt,refs,seed);Image.open(io.BytesIO(b)).convert('RGB').save(path,quality=95)
RISKY=re.compile(r'\b(battles?|wars?|fight(s|ing)?|soldiers?|guns?|muskets?|cannons?|swords?|weapons?|blood\w*|dead|dying|kill\w*|shirtless|bare[- ]?chest(ed)?|naked|young|little|girls?|boys?|child(ren)?)\b',re.I)
def draw(prompt,refs,seed,path):
    """the picture service sometimes refuses a harmless text: other seed, then without the words it may dislike. False = it stays refused"""
    for t,s in((prompt,seed),(prompt,seed+100),(RISKY.sub('',prompt),seed+200)):
        try:make(t,refs,s,path);return True
        except RuntimeError as e:
            if 'flagged' not in str(e) and '3030' not in str(e):raise
            print('  refused:',os.path.basename(path),flush=True)
    return False
def look(D,L,cast):
    """a second pair of eyes, five pictures at a time. Returns {name: what is wrong}"""
    bad={}
    for k in range(0,len(L),5):
        G=L[k:k+5];I=[]
        for s in G:f=io.BytesIO();Image.open(f'{D}/shots/{s["n"]}.jpg').resize((480,840)).save(f,'JPEG',quality=85);I.append(f.getvalue())
        ok=lambda r:None if [x.get('name') for x in r.get('pictures',[])]==[s['n'] for s in G] else 'one entry per picture, same order and names'
        r=ask('Check these pictures of an animated film, in this order:\n'+'\n'.join(f'{s["n"]}: {s["pic"]}' for s in G)+f'\nPeople who return: {json.dumps(cast,ensure_ascii=False)}\nReturn JSON {{"pictures":[{{"name":"...","ok":true,"why":"","head_top":0.25}}]}}. head_top = how far down the top of the highest head is (0 = upper edge, 1 = lower edge, null without people). ok=false only for a clear fault a viewer would notice: a third arm or hand, melted face, readable or garbled writing, black bars, wrong number of main people, people who look like copies of each other, a grown-up (officer, soldier, trader) who looks like a child, the main thing missing, clothes or things of a wrong place or time (in an old story: wristwatch, modern vest, asphalt road), a woman in a turban, wounds.',ok,.1,images=I)
        for x,s in zip(r['pictures'],G):
            if not x['ok']:bad[s['n']]=x['why']
            elif (s.get('g') or {}).get('type')=='plate' and isinstance(x.get('head_top'),(int,float)) and x['head_top']<.17:bad[s['n']]='the head is too high for the plate'
            else:save(D+'/good.json',sorted({*(load(D+'/good.json') or []),s['n']}))      # looked at and fine: a second try does not ask again
    return bad
def main(D,names=()):
    P=load(D+'/plan.json');C=P.get('cast',{})
    for d in('shots','cast'):os.makedirs(f'{D}/{d}',exist_ok=True)
    for k,v in C.items():
        if not os.path.exists(f'{D}/cast/{k}.png'):make(ST+f'Portrait of {v}. Seen from the chest up, looking at the viewer, simple softly blurred background, face in the upper middle.'+GROWN+E1,(),11,f'{D}/cast/{k}.png')
    S=[s for s in P['scenes'] if s.get('pic')]+[dict(n='cover',pic=P['cover']['pic'],cast=P['cover'].get('cast'))];S=[s for s in S if not names or s['n'] in names]
    def one(s,seed):
        r=s.get('cast') or '';w='' if not r else 'The person from the reference picture. ' if len(r)==1 else 'First reference picture: '+C[r[0]]+'. Second reference picture: '+C[r[1]]+'. '
        top=' The people are large and seen from the knees up, their heads are a little below the upper quarter of the picture, above them is empty background.' if (s.get('g') or {}).get('type')=='plate' else ' The face is in the middle of the picture.' if s['n']=='cover' else ''
        pic=s['pic']
        for c in r:pic=re.sub(rf'(?<=[a-z]) {c}\b','',pic)               # "officer B" -> "officer"
        if NOBODY.search(pic):return draw(LAND+pic+E0,(),seed,f'{D}/shots/{s["n"]}.jpg')
        return draw(ST+w+pic+top+GROWN+E1,[f'{D}/cast/{x}.png' for x in r],seed,f'{D}/shots/{s["n"]}.jpg')
    new=[s for s in S if names or not os.path.exists(f'{D}/shots/{s["n"]}.jpg')]
    with ThreadPoolExecutor(4) as X:gone={s['n'] for s,k in zip(new,X.map(lambda s:one(s,7),new)) if not k}
    if 'cover' in gone or len(gone)>4:raise RuntimeError(f'the picture service refuses {sorted(gone)}')
    if gone:                                                             # a refused picture: the scene becomes a closer look at the clip before it
        last=next(s['n'] for s in P['scenes'] if s.get('pic') and s['n'] not in gone)
        for s in P['scenes']:
            if s['n'] in gone:
                for k in('pic','move','cast','lips'):s.pop(k,None)
                s.update(use=last,crop=[.22,.3,.56])
            elif s.get('pic'):last=s['n']
            elif s.get('use') in gone:s['use']=last
        S=[s for s in S if s['n'] not in gone];save(D+'/plan.json',P);print('scenes without a picture of their own:',sorted(gone))
    seen=set() if names else set(load(D+'/good.json') or []);todo=[s for s in S if s['n'] not in seen];bad={}
    for seed in(21,34,55,None):
        bad=look(D,todo,C);print(len(todo)-len(bad),'good,',len(bad),'to make again:',bad,flush=True);todo=[s for s in todo if s['n'] in bad]
        if not bad or seed is None:break
        with ThreadPoolExecutor(4) as X:list(X.map(lambda s:one(s,seed),todo))
    left={n:w for n,w in bad.items() if 'plate' not in w}
    if len(left)>2:raise RuntimeError('pictures still faulty: '+str(left))
    high=[n for n,w in bad.items() if 'plate' in w]
    if high:                                                             # a plate never covers a face: then without it
        for s in P['scenes']:
            if s['n'] in high:s.pop('g',None)
        save(D+'/plan.json',P)
    print(made,'pictures made, small faults left:',bad or 'none')
if __name__=='__main__':main(sys.argv[1],sys.argv[2:])
