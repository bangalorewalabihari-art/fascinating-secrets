"""Plans what is seen: shots, big words, key words. python maker/scenes.py <work folder>   (needs script.json and times.json there, writes reel.json)"""
import sys,os,re
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)));from common import *;import caps
from ai import ask
from align import plain
FX='wind lamp fire sparks confetti rain heat roll shake fog nodust soft land'.split()
MOVE={'in':((1.05,1.22),0),'out':((1.22,1.05),0),'hero':((1.05,1.25),0),'left':((1.16,1.14),.05),'right':((1.16,1.14),-.05)}
def full(j,S,T,color):
    """the plan of the AI -> reel.json"""
    B=[{k:v for k,v in dict(line=b['line'],at=b.get('at'),text=b['text'],y=b.get('place','top'),size=230 if len(b['text'])<=10 else 200 if len(b['text'])<=16 else 175,sound=b.get('sound','pop'),dark=b.get('dark',False)).items() if v not in(None,False)} for b in j['big']];Q=[]
    for s in j['shots']:
        z,d=MOVE[s['move']];x,y=s.get('focus',[.5,.45]);x,y=min(max(x,.3),.7),min(max(y,.3),.65);c=[.5,.5] if s['move']!='out' else [x,y];e=[x,y] if s['move']!='out' else [.5,.5]
        if d:c,e=[.5+d,y],[.5-d,y]
        Q.append({k:v for k,v in dict(name=s['name'],line=s['line'],at=s.get('at'),picture=s['picture'],refs=s.get('cast',''),zoom=list(z),to=e,fx=' '.join(s.get('fx',[])),people=bool(s.get('people')),close=bool(s.get('close'))).items() if v is not None}|{'from':c})
    return dict(id=S['id'],title=S['title'],color=color,music_from=58,say=S.get('say',{}),hear=S.get('hear',{}),lines=S['lines'],key=j['key'],cast=j['cast'],big=B,shots=Q,thumb=j['thumb'])
def main(D):
    S,T=load(D+'/script.json'),load(D+'/times.json');n=round(T['dur']/2.55);used=[load(f'{ROOT}/reels/{x}/reel.json',{}).get('color') for x in sorted(os.listdir(ROOT+'/reels'),key=lambda x:int(x) if x.isdigit() else 0) if x!=str(S['id'])]
    color=next(c for c in caps.PAL if c not in used[-3:]);old=load(ROOT+'/reels/1/reel.json');ex=json.dumps([dict(name=s['name'],line=s['line'],at=s.get('at'),picture=s['picture']) for s in old['shots'][5:14]],ensure_ascii=False)
    W='\n'.join(f'{i}. ({T["starts"][i-1]:.1f} s to {T["ends"][i-1]:.1f} s) '+' '.join(f'{w}[{t:.1f}]' for w,t in L) for i,L in enumerate(T['words'],1))
    def ok(j):
        e=[]
        if abs(len(j.get('shots',[]))-n)>5:e.append(f'{len(j.get("shots",[]))} shots, about {n} are needed')
        for s in j['shots']:
            if s.get('move') not in MOVE:e.append(f'{s["name"]}: move must be one of {list(MOVE)}')
            if [f for f in s.get('fx',[]) if f not in FX and not re.fullmatch(r'sea\.\d\d',f)]:e.append(f'{s["name"]}: unknown fx {s["fx"]}')
            if not re.fullmatch('[a-z0-9]{2,12}',s['name']):e.append(f'{s["name"]}: name must be one short lower-case word')
            if any(c not in j['cast'] for c in s.get('cast','')) or len(s.get('cast',''))>2:e.append(f'{s["name"]}: cast letters must exist, two at most')
            if len(s['picture'].split())<14:e.append(f'{s["name"]}: describe the picture with 20 to 60 words')
            if re.search(r'\b(map|flag|disney|pixar|logo|sign|text|letters)\b',re.sub(r'no [a-z, ]+','',s['picture'].lower())):e.append(f'{s["name"]}: no map, flag, sign, writing, logo or studio name in a picture')
        if not 10<=len(j.get('big',[]))<=18:e.append('10 to 18 big words are needed')
        for b in j['big']:
            if len(b['text'])>18 or b.get('place','top') not in('top','mid') or b.get('sound','pop') not in('pop','boom','chime','click','none'):e.append(f'big "{b["text"]}": at most 18 characters, place top/mid, sound pop/boom/chime/click/none')
        A={plain(w) for L in T['words'] for w,_ in L}
        if [k for k in j.get('key',[]) if plain(k) not in A] or not 15<=len(j.get('key',[]))<=45:e.append('key needs 15 to 45 single words exactly as in the script')
        if not e:
            save(D+'/reel.json',full(j,S,T,color))
            try:caps.main(D)
            except (ValueError,KeyError,IndexError) as x:e.append(str(x)[:500])
        return '; '.join(e[:8]) or None
    j=ask(f'''Plan the pictures of a vertical Hindi explainer reel. Script with the second at which every word is spoken:
{W}

Return JSON {{
"cast":{{"H":"the main person who carries the story, exact look for a portrait: age, face, hair, clothes of that place and time"}},
"shots":[{{"name":"ship","line":2,"at":"जहाज़","picture":"20 to 60 English words: who, doing what, where, when, light, how close","cast":"H","move":"in","focus":[0.5,0.42],"fx":["sea.60"],"people":true,"close":false}}],
"big":[{{"line":2,"at":"ग्यारह","text":"11,000 KM","place":"top","sound":"pop","dark":false}}],
"key":["words of the script that get the colour"],
"thumb":{{"picture":"the one most striking picture, a face with a strong feeling in the lower two thirds","cast":"H","words":["3 to 4 Hindi words"],"big":"the one word that is largest"}}}}

Rules for shots:
- About {n} shots, each 1.5 to 4.5 seconds, a new one whenever a new thing is said. The first starts at line 1 without "at". "at" = the word (exactly as in the script) on which the cut comes; "word#2" if it is the second time in that line; no "at" = start of the line.
- The picture shows exactly what is being said at that moment. Vary: close face, hands with an object, wide place, crowd, seen from behind.
- cast: one letter per returning person, two in one picture at most. Repeat their main look in the picture text too. 1 to 3 people in the cast.
- Clothes and faces must fit the people, place and time of the story. Never turban and full beard on everybody, never a turban on a woman. Say it positively ("bareheaded, short black hair, moustache"). Say exact numbers of people and children.
- A landscape or object picture must not mention people at all. No readable writing, maps, flags, logos, brands, real famous faces (show them from behind), gods, blood, weapons aimed at people.
- move: in, out, hero (slow push to a face), left, right. close = true only for one person's face, large, looking at the viewer with open eyes (at most 5 shots).
- fx: {', '.join(FX)}, and sea.NN when water begins NN percent from the top. Leave it empty when nothing fits.
Rules for big: 10 to 18, numbers as digits, names and the turning word, Devanagari or everyday English, at most 18 characters, only what is spoken at that word. dark = true for one grave word at most; sound boom for the strongest one, chime for the twist, else pop. Place mid only when the top of the picture holds a face.
An approved example of shots (another subject): {ex}''',ok,.6)
    print(len(j['shots']),'shots,',len(j['big']),'big words, colour',color)
if __name__=='__main__':main(sys.argv[1])
