"""Plans what is seen in a reel: clips, second looks, graphics, cover. python maker/plan.py <reel folder>   (script.json + times.json -> plan.json)"""
import sys,os,re,json
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)));from common import *;import caps,film
from ai import ask
from align import plain
CLIPS=(16,24)                                                          # one wave of cloud machines
_land=None
def wet(p):
    """is this point of the map in the sea?"""
    global _land
    _land=_land or json.load(open(ROOT+'/maker/land.json'));x,y=p
    for f in _land:
        c=False
        for (a,b),(d,e) in zip(f,f[1:]+f[:1]):
            if (b>y)!=(e>y) and x<(d-a)*(y-b)/(e-b)+a:c=not c
        if c:return False
    return True
def route(g):
    W=g['way']
    if not 4<=len(W)<=16:return 'the way needs 4 to 16 points'
    P=[(a[0]+(b[0]-a[0])*k/12,a[1]+(b[1]-a[1])*k/12) for a,b in zip(W,W[1:]) for k in range(12)];dry=[p for p in P[4:-4] if not wet(p)]
    if len(dry)>len(P)*.12:return f'the ship sails over land near {[round(v,1) for v in dry[len(dry)//2]]}, give sea points only'
    X=[p[0] for p in W];Y=[p[1] for p in W];g.update(lon0=min(X)-7,lon1=max(X)+9,lat0=min(Y)-10,lat1=max(Y)+8,zoom=1.15,c='#19d3ff',go=.3,sail=1.9)
def fix(j,S,color):
    """the plan of the AI in the form film.py reads"""
    C='#0a86c8';O=[]
    for s in j['scenes']:
        s={k:v for k,v in s.items() if v not in(None,'',[],{})};g=s.get('g')
        if g:
            if g['type']!='route':g['c']=C
            if g['type']=='plate':g['y']=100
        if s.get('use') and not s.get('crop'):s['crop']=[.22,.3,.56]
        O.append(s)
    return dict(id=S['id'],color=color,key=j['key'],cast=j.get('cast',{}),scenes=O,cover=j['cover'],search=j['search'],marks=j['marks'],music_from=58)
def good(g):
    """does this graphic fit on the screen?"""
    t,txt=g.get('type'),lambda k:str(g.get(k) or '');num=lambda v:isinstance(v,(int,float)) and not isinstance(v,bool)
    if t=='plate':return 0<len(txt('top'))<=16 and 0<len(txt('unit'))<=26
    if t=='count':return num(g.get('to')) and g['to']>=20 and 0<len(txt('unit'))<=14 and len(txt('top'))<=24
    if t=='bars':v=g.get('v');return isinstance(v,list) and len(v)==2 and all(isinstance(x,dict) and num(x.get('n')) and x['n']>0 and len(str(x.get('t','')))<=11 and len(str(x.get('l','')))<=17 for x in v)
    if t=='route':
        try:return bool(g.get('from') and g.get('dest')) and not route(g)
        except (KeyError,TypeError,IndexError,ValueError,ZeroDivisionError):return False
SWAP=[(r'maps?','old parchment'),(r'flags?','plain cloth banner'),(r'newspaper','folded paper'),(r'letters','folded papers'),(r'signboard|sign','plain wooden board'),(r'screen','plain board'),(r'logo','plain mark'),(r'disney|pixar','')]
def mend(j,A):
    """small slips of the AI are put right here, only real faults go back to it"""
    for s in [s for s in j.get('scenes') or [] if isinstance(s,dict)]+[j.get('cover') if isinstance(j.get('cover'),dict) else {}]:
        if s.get('pic'):
            for a,b in SWAP:s['pic']=re.sub(rf'\b({a})\b',b,str(s['pic']),flags=re.I)
    Q=[s for s in j.get('scenes') or [] if isinstance(s,dict)];j['scenes']=Q;M={}
    for i,s in enumerate(Q):
        o=str(s.get('n'));n=re.sub('[^a-z0-9]','',o.lower())[:12]
        if len(n)<2 or n in M.values():n=f'{n[:9]}x{i}'
        M.setdefault(o,n);s['n']=n
    weak=lambda s:len(str(s['pic']).split())<25 or len(str(s.get('move') or '').split())<15
    P=[s for s in Q if s.get('pic')]
    while len(P)>CLIPS[0] and (len(P)>CLIPS[1] or any(weak(s) for s in P[1:])):     # too many clips or one described too thinly: it becomes a second look at the clip before it
        w=next((s for s in P[1:] if weak(s)),None) or next((s for s in reversed(P[1:]) if not s.get('g')),P[-1])
        for k in('pic','move','cast'):w.pop(k,None)
        P.remove(w)
    pics=[s['n'] for s in P];last=None
    for s in Q:
        if s.get('pic'):last=s['n'];s.pop('use',None)
        elif s.get('use'):s['use']=M.get(str(s['use']),s['use'])
        g=s.get('g')
        if g and (not isinstance(g,dict) or not good(g) or g['type'] in('count','bars') and s.get('pic')):
            s.pop('g');g=None
        if not s.get('pic') and (g or {}).get('type')!='route' and s.get('use') not in pics and pics:s['use']=last or pics[0]
        if s.get('use'):
            c=s.get('crop');c=[float(x) for x in c] if isinstance(c,list) and len(c)==3 and all(isinstance(x,(int,float)) for x in c) else [.22,.3,.56]
            z=min(.6,max(.45,c[2]));s['crop']=[round(min(1-z,max(0,c[0])),3),round(min(1-z,max(0,c[1])),3),round(z,3)]
    C=j['cast']=j.get('cast') if isinstance(j.get('cast'),dict) else {}
    for s in Q:
        if s.get('cast'):s['cast']=''.join(dict.fromkeys(c for c in str(s['cast']) if c in C))[:2] or None
    j['key']=list(dict.fromkeys(w for k in j.get('key') or [] for w in str(k).split() if plain(w) in A))[:45]
    c=j.get('cover')
    if isinstance(c,dict) and c.get('strip') and not(isinstance(c['strip'],list) and len(c['strip'])==3 and len(''.join(map(str,c['strip'])))<=26):c['strip']=None
    j['marks']=[m for m in (re.sub('[^a-z0-9]','',str(m).lower()) for m in j.get('marks') or []) if 3<=len(m)<=20][:2];j['search']=(j.get('search') or [])[:3]
def main(D):
    S,T=load(D+'/script.json'),load(D+'/times.json');used=[load(f'{ROOT}/reels/{x}/plan.json',{}).get('color') for x in sorted((x for x in os.listdir(ROOT+'/reels') if x.isdigit()),key=int) if int(x)<int(S['id'])];L=list(caps.PAL);color=L[(int(S['id'])-2)%len(L)]
    n=round(T['dur']/3);ex=load(ROOT+'/reels/2/plan.json');A={plain(w) for l in T['words'] for w,_ in l}
    W='\n'.join(f'{i}. ({T["starts"][i-1]:.1f} to {T["ends"][i-1]:.1f} s) '+' '.join(f'{w}[{t:.1f}]' for w,t in l) for i,l in enumerate(T['words'],1))
    def ok(j):
        mend(j,A)
        e=[];Q=j.get('scenes',[]);N=[s.get('n') for s in Q];pics=[s for s in Q if s.get('pic')];G=[s['g'] for s in Q if s.get('g')]
        if len(set(N))<len(N) or any(not re.fullmatch('[a-z0-9]{2,12}',x or '') for x in N):e.append('every scene needs its own short lower-case name "n"')
        if abs(len(Q)-n)>4:e.append(f'{len(Q)} scenes, about {n} are needed')
        if not CLIPS[0]<=len(pics)<=CLIPS[1]:e.append(f'{len(pics)} scenes with "pic", {CLIPS[0]} to {CLIPS[1]} are needed; make the others second looks with "use"')
        for s in Q:
            g=s.get('g') or {}
            if bool(s.get('pic'))+bool(s.get('use'))+(g.get('type')=='route')!=1:e.append(f'{s["n"]}: give exactly one of pic, use or a route graphic')
            if s.get('pic') and (len(s['pic'].split())<25 or len((s.get('move') or '').split())<15):e.append(f'{s["n"]}: pic needs 30 to 70 words, move 20 to 50 words')
            if s.get('pic') and re.search(r'\b(map|flags?|disney|pixar|logo|sign|signboard|letters|newspaper|screen)\b',re.sub(r'\b(no|without) [a-z, ]+','',s['pic'].lower())):e.append(f'{s["n"]}: no map, flag, sign, writing, screen, logo or studio name in a picture')
            if s.get('use') and (s['use'] not in [p['n'] for p in pics] or not (isinstance(s.get('crop'),list) and len(s['crop'])==3 and .45<=s['crop'][2]<=.7 and s['crop'][0]+s['crop'][2]<=1 and s['crop'][1]+s['crop'][2]<=1)):e.append(f'{s["n"]}: use must name a scene with pic, crop = [left, top, size], size .45 to .7, inside the picture')
            if any(c not in(j.get('cast') or {}) for c in s.get('cast') or '') or len(s.get('cast') or '')>2:e.append(f'{s["n"]}: cast letters must exist, two at most')
            t=g.get('type')
            if g and t not in('plate','count','bars','route'):e.append(f'{s["n"]}: unknown graphic')
            if t=='plate' and (not g.get('top') or not g.get('unit') or len(g['top'])>16 or len(g['unit'])>26):e.append(f'{s["n"]}: plate: top at most 16, unit at most 26 characters')
            if t=='count' and (not isinstance(g.get('to'),(int,float)) or g['to']<20 or not g.get('unit') or len(g['unit'])>14 or len(g.get('top') or '')>24):e.append(f'{s["n"]}: count: number "to" of at least 20, short unit and top')
            if t=='bars' and not(isinstance(g.get('v'),list) and len(g['v'])==2 and all(isinstance(v.get('n'),(int,float)) and v['n']>0 and len(v.get('t',''))<=11 and len(v.get('l',''))<=17 for v in g['v'])):e.append(f'{s["n"]}: bars: exactly two v with n, t (at most 11 characters), l (at most 17)')
            if t in('count','bars') and not s.get('use'):e.append(f'{s["n"]}: count and bars belong on a second look ("use")')
            if t=='route':
                try:r=route(g) or (None if g.get('from') and g.get('dest') else 'from and dest are missing')
                except (KeyError,TypeError,IndexError):r='way must be [[longitude,latitude],...]'
                if r:e.append(f'{s["n"]}: {r}')
        if sum(g.get('type')=='route' for g in G)>2 or not 5<=len(G)<=13:e.append('6 to 13 graphics, two routes at most; keep to the lengths: plate top 16, unit 26; count unit 14, top 24; bars t 11, l 17 characters; routes only over the sea')
        for a,b in zip(Q,Q[1:]):
            if a.get('pic') and b.get('use')==a['n'] and not b.get('g') and b['crop'][2]>.62:e.append(f'{b["n"]}: a second look right after its clip must be clearly closer (size .6 or less)')
        if [k for k in j.get('key',[]) if plain(k) not in A] or not 8<=len(j.get('key',[]))<=45:e.append('key needs 12 to 45 single words exactly as in the script')
        c=j.get('cover') or {}
        if not all(c.get(k) for k in('pic','small','big','end')) or len(c.get('big',''))>11 or len(c.get('small',''))>30 or len(c.get('end',''))>20 or (c.get('strip') and (len(c['strip'])!=3 or len(''.join(c['strip']))>26)):e.append('cover: pic, small (at most 30 characters), big (one word, at most 11), end (at most 20), strip = 3 short parts or null')
        if not 2<=len(j.get('search',[]))<=3 or not 1<=len(j.get('marks',[]))<=2 or any(not re.fullmatch('[a-z0-9]{3,20}',m) for m in j.get('marks',[])):e.append('search: 2 or 3 subjects, marks: 1 or 2 lower-case latin hashtags without #')
        if not e:
            try:film.cuts(fix(j,S,color),T)
            except (ValueError,KeyError,IndexError,TypeError) as x:e.append(str(x)[:400])
        return '; '.join(e[:9]) or None
    j=ask(f'''Plan the pictures of a vertical Hindi explainer reel in 3D animated film style. The script with the second at which each word is spoken:
{W}

Return JSON {{
"cast":{{"H":"exact look of a person who comes back: age, face, hair, clothes of that place and time"}},
"scenes":[
 {{"n":"mine","line":1,"at":null,"pic":"30 to 70 English words","move":"20 to 50 English words: what moves","cast":null,"g":{{"type":"plate","top":"साल भर में","unit":"2 टन से भी कम"}}}},
 {{"n":"homes","line":2,"at":"अंदाज़न","use":"nani","crop":[0.3,0.38,0.56],"g":{{"type":"count","to":25000,"top":"भारतीय परिवारों के पास","unit":"टन सोना"}}}},
 {{"n":"way","line":3,"at":"सामने","g":{{"type":"route","from":"रोम","dest":"केरल","way":[[12.3,41.7],[15.4,37.6]]}}}},
 {{"n":"bars","line":7,"at":"एक#2","use":"cargo","crop":[0.2,0.4,0.55],"g":{{"type":"bars","top":"सोना कितना?","v":[{{"n":800,"t":"800 टन","l":"कोलार: 120 साल"}},{{"n":800,"t":"800 टन","l":"आयात: 1 साल"}}]}}}}],
"key":["words of the script that get the colour"],
"cover":{{"pic":"one person with a very strong feeling, wide eyes at the viewer, bright light, from the waist up, holding the thing the reel is about","small":"first part of the question","big":"the one word","end":"rest of the question?","strip":["before","number or name","after"]}},
"search":["the subject in Hindi as people type it","another Hindi wording","in English"],"marks":["hashtag"]}}

Rules:
- About {n} scenes, each 1.4 to 5 seconds; a cut whenever a new thing is said. The first scene starts at line 1 with "at" null. "at" = the word exactly as in the script on which the cut comes ("word#2" = its second time in that line), null = start of the line. Scenes are in order of time. Every line has at least one scene.
- {CLIPS[0]} to {CLIPS[1]} scenes have "pic" + "move": real moving clips. The rest are second looks ("use" = name of a clip, "crop" = closer part of it, best on a hand or an object) or a route.
- pic shows exactly what is said at that moment. Start with who, how many, age, hair, clothes, then what they do, where, when, the light, how close. One to three people, close to the viewer (from the waist or knees up); wide places only now and then. People in one picture must look clearly different from each other. Say things positively ("bareheaded, short black hair, moustache"). A small thing held in the hand is beside the shoulder or in front of the chest, never near the mouth or chin.
- Grown-ups must look grown-up: say it for each (broad shoulders, lined face, moustache, grey hair). Soldiers and officers are strong adult men.
- Faces and clothes fit the people, place and time. Never turban and full beard on everybody, never a turban on a woman, ordinary Indians in ordinary clothes.
- move: everybody lives: they walk, turn, lift, point, look at the viewer and speak, eyes and hands move; background moves too (smoke, water, dust, cloth). End with one slow camera move.
- No readable writing, maps, flags, logos, brands, real famous faces (from behind only), gods, blood, dying people or weapons aimed at people.
- g: 7 to 12 graphics. plate = name, place or fact, only over a "pic" scene of at least 2 seconds, its picture must have empty background above the heads. count = one big number that is spoken right then. bars = two amounts compared. count and bars only on second looks, at least 1.7 seconds. route = a ship over the SEA, longitude and latitude of 6 to 14 sea points from port to port, only when a sea trip is told, else no route. Numbers and words must be exactly those of the script, digits allowed.
- cover: the question a viewer cannot pass by. big = the subject in one word.
An approved example (another subject, copy its liveliness, not its pictures): {json.dumps([{k:v for k,v in s.items() if k in('n','line','at','pic','move')} for s in ex['scenes'] if s.get('pic') and s['pic']!='made'][2:9],ensure_ascii=False)}''',ok,.6)
    save(D+'/plan.json',fix(j,S,color));print(len(j['scenes']),'scenes,',sum(bool(s.get('pic')) for s in j['scenes']),'clips, colour',color)
if __name__=='__main__':main(sys.argv[1])
