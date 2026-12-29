"""Makes and checks the pictures of plan.json. python maker/shots.py <reel folder> [names]      About 107 neurons a picture, 10,000 a day are free."""
import sys,os,io
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)));from common import *
from concurrent.futures import ThreadPoolExecutor
from PIL import Image
from ai import ask
from pics import ST,E1,E0
LIMIT=int(os.environ.get('PICTURES','75'));made=0
def make(prompt,refs,seed,path):
    global made
    if made>=LIMIT:raise RuntimeError(f'the limit of {LIMIT} pictures is reached')
    made+=1;b=picture(prompt,refs,seed);Image.open(io.BytesIO(b)).convert('RGB').save(path,quality=95)
def look(D,L,cast):
    """a second pair of eyes, five pictures at a time. Returns {name: what is wrong}"""
    bad={}
    for k in range(0,len(L),5):
        G=L[k:k+5];I=[]
        for s in G:f=io.BytesIO();Image.open(f'{D}/shots/{s["n"]}.jpg').resize((480,840)).save(f,'JPEG',quality=85);I.append(f.getvalue())
        ok=lambda r:None if [x.get('name') for x in r.get('pictures',[])]==[s['n'] for s in G] else 'one entry per picture, same order and names'
        r=ask('Check these pictures of an animated film, in this order:\n'+'\n'.join(f'{s["n"]}: {s["pic"]}' for s in G)+f'\nPeople who return: {json.dumps(cast,ensure_ascii=False)}\nReturn JSON {{"pictures":[{{"name":"...","ok":true,"why":"","head_top":0.25}}]}}. head_top = how far down the top of the highest head is (0 = upper edge, 1 = lower edge, null without people). ok=false only for a clear fault a viewer would notice: a third arm or hand, melted face, readable or garbled writing, black bars, wrong number of main people, people who look like copies of each other, the main thing missing, clothes of a wrong place or time, a woman in a turban, wounds.',ok,.1,images=I)
        for x,s in zip(r['pictures'],G):
            if not x['ok']:bad[s['n']]=x['why']
            elif (s.get('g') or {}).get('type')=='plate' and isinstance(x.get('head_top'),(int,float)) and x['head_top']<.17:bad[s['n']]='the head is too high for the plate'
    return bad
def main(D,names=()):
    P=load(D+'/plan.json');C=P.get('cast',{})
    for d in('shots','cast'):os.makedirs(f'{D}/{d}',exist_ok=True)
    for k,v in C.items():
        if not os.path.exists(f'{D}/cast/{k}.png'):make(ST+f'Portrait of {v}. Seen from the chest up, looking at the viewer, simple softly blurred background, face in the upper middle.'+E1,(),11,f'{D}/cast/{k}.png')
    S=[s for s in P['scenes'] if s.get('pic')]+[dict(n='cover',pic=P['cover']['pic'],cast=P['cover'].get('cast'))];S=[s for s in S if not names or s['n'] in names]
    def one(s,seed):
        r=s.get('cast') or '';w='' if not r else 'The person from the reference picture. ' if len(r)==1 else 'First reference picture: '+C[r[0]]+'. Second reference picture: '+C[r[1]]+'. '
        top=' There is much empty background above the heads, all heads are below the upper quarter of the picture.' if (s.get('g') or {}).get('type')=='plate' else ' The face is in the middle of the picture.' if s['n']=='cover' else ''
        make(ST+w+s['pic']+top+E1,[f'{D}/cast/{x}.png' for x in r],seed,f'{D}/shots/{s["n"]}.jpg')
    with ThreadPoolExecutor(4) as X:list(X.map(lambda s:one(s,7),[s for s in S if names or not os.path.exists(f'{D}/shots/{s["n"]}.jpg')]))
    todo=S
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
