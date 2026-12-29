"""New questions for topics.json: what people in India search and watch in our field, chosen and worded by Gemini, never one we had."""
import sys,os
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)));from common import *
from ai import ask
import viral
def main(n=6):
    L=load(ROOT+'/topics.json');T=viral.topics();H=viral.hot();had=[t['q'] for t in L]+['गिरमिटिया मज़दूर कौन थे?']
    if len(T)+len(H)<8:raise RuntimeError('search reading gave too little')
    def ok(j):
        Q=j.get('questions',[])
        if len(Q)!=n or any(not isinstance(x,str) or not 20<=len(x)<=75 or not x.endswith('?') for x in Q):return f'exactly {n} Hindi questions of 20 to 75 characters, each ending with ?'
        if any(viral.BAD.search(x) for x in Q):return 'no party politics, religion quarrels or crime'
        for x in Q:
            for h in had:
                a,b=viral.core(x),viral.core(h)
                if a and len(a&b)/min(len(a),len(b) or 1)>.6:return f'"{x}" is too close to "{h}"'
    j=ask('You choose subjects for a Hindi channel of 3D explainer reels: "Indians, money and the world" (history, countries, curious facts).\nWhat people search now, with views of the last month: '+'; '.join(f"{t['q']} ({t['month']})" for t in T[:45])+'\nWhat runs fast this week: '+'; '.join(h['t'][:90] for h in H[:20])+f'\nAlready made: {"; ".join(had)}\nReturn JSON {{"questions":["..."]}} with {n} questions in easy Hindi (Devanagari), each a surprising "why / how / where from" that an ordinary Indian wants answered at once, provable from Wikipedia, government and news pages, with a story of people in it. Strongest first. No party politics, no religion quarrel, no living politician, no crime, no health or money advice, no copy of a title above.',ok,.8)
    i=max(t['id'] for t in L);L+=[dict(id=i+k+1,q=x,auto=True) for k,x in enumerate(j['questions'])]
    open(ROOT+'/topics.json','w',encoding='utf8').write('[\n'+',\n'.join(' '+json.dumps(t,ensure_ascii=False) for t in L)+'\n]\n');print('new questions:',*j['questions'],sep='\n ')
    if os.environ.get('GITHUB_ACTIONS'):subprocess.run(['bash','-c','git config user.name reel-bot; git config user.email reel-bot@users.noreply.github.com; git add topics.json; git commit -qm "new questions"; for k in 1 2 3 4 5; do git pull -q --rebase && git push -q && break; sleep 5; done'],check=True)
if __name__=='__main__':main()
