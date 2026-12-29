"""Makes and checks the pictures. python maker/pics.py <work folder> [names]    About 107 neurons a picture, 10,000 a day are free."""
import sys,os,io
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)));from common import *
from concurrent.futures import ThreadPoolExecutor
from PIL import Image
from ai import ask
ST="High-end 3D animated feature film still, stylized realistic characters with big expressive glossy eyes, soft skin with subsurface scattering, finely groomed individual hair strands, richly detailed woven cotton cloth, physically based materials, cinematic lighting with warm key light and cool rim light, shallow depth of field, volumetric light, global illumination, vertical 9:16 composition. "
E1=' Everyone has exactly two arms. The picture fills the whole frame. No text, no letters.';E0=' The picture fills the whole frame. No text, no letters.'
LIMIT=int(os.environ.get('PICTURES','80'));made=0
def make(prompt,refs,seed,path):
    global made
    if made>=LIMIT:raise RuntimeError(f'the limit of {LIMIT} pictures is reached')
    made+=1;b=picture(prompt,refs,seed);Image.open(io.BytesIO(b)).convert('RGB').save(path)
def look(D,L,cast):
    """a second pair of eyes: six pictures at a time. Returns {name: what is wrong}"""
    bad={}
    for k in range(0,len(L),6):
        G=L[k:k+6];I=[]
        for s in G:f=io.BytesIO();Image.open(f'{D}/shots/{s["name"]}.png').resize((480,840)).save(f,'JPEG',quality=85);I.append(f.getvalue())
        ok=lambda r:None if [x.get('name') for x in r.get('pictures',[])]==[s['name'] for s in G] else 'one entry per picture, same order and names'
        r=ask('Check these pictures of an animated film, in this order:\n'+'\n'.join(f'{s["name"]}: {s["picture"]}' for s in G)+f'\nPeople who return: {json.dumps(cast,ensure_ascii=False)}\nReturn JSON {{"pictures":[{{"name":"...","ok":true,"why":""}}]}}. ok=false only for a clear fault a viewer would notice: a third arm or hand, melted face, readable or garbled writing, black bars, wrong number of main people, the main thing missing, a small thing that floats or sticks to a face instead of being held, clothes of a wrong place or time, a woman in a turban, wounds.',ok,.1,images=I)
        bad.update({x['name']:x['why'] for x in r['pictures'] if not x['ok']})
    return bad
def main(D,names=()):
    J=load(D+'/reel.json');os.makedirs(D+'/shots',exist_ok=True);os.makedirs(D+'/cast',exist_ok=True);C=J['cast']
    for k,v in C.items():
        if not os.path.exists(f'{D}/cast/{k}.png'):make(ST+f'Portrait of {v}. Seen from the chest up, looking at the viewer, simple softly blurred background of the place, face in the upper middle.'+E1,(),11,f'{D}/cast/{k}.png')
    T=dict(name='cover',picture=J['thumb']['picture'],refs=J['thumb'].get('cast',''),people=True);S=[s for s in J['shots']+[T] if not names or s['name'] in names]
    def one(s,seed):
        r=s.get('refs','');w='' if not r else 'The person from the reference picture. ' if len(r)==1 else 'First reference picture: '+C[r[0]]+'. Second reference picture: '+C[r[1]]+'. ';make(ST+w+s['picture']+(E1 if s.get('people') else E0),[f'{D}/cast/{x}.png' for x in r],seed,f'{D}/shots/{s["name"]}.png')
    with ThreadPoolExecutor(4) as X:list(X.map(lambda s:one(s,7),[s for s in S if names or not os.path.exists(f'{D}/shots/{s["name"]}.png')]))
    todo=S
    for seed in(21,34):
        bad=look(D,todo,C);print(len(todo)-len(bad),'good,',len(bad),'to make again:',bad)
        if not bad:break
        todo=[s for s in todo if s['name'] in bad]
        with ThreadPoolExecutor(4) as X:list(X.map(lambda s:one(s,seed),todo))
    else:
        bad=look(D,todo,C)
        if len(bad)>2:raise RuntimeError('pictures still faulty: '+str(bad))
        if bad:print('small faults left:',bad)
    for s in S:
        if s.get('close'):w,h=Image.open(f'{D}/shots/{s["name"]}.png').size;make('Same picture, exactly the same person, pose, clothes, light and background. Only change: the eyes are gently closed, eyelids down.',[f'{D}/shots/{s["name"]}.png'],7,f'{D}/shots/{s["name"]}_shut.png')
    print(made,'pictures made')
if __name__=='__main__':main(sys.argv[1],sys.argv[2:])
