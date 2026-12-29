"""What is next? State = the releases (work-<id> with final.mp4 = finished) and posted.json."""
import json,os
from run import gh,J,R
def topics():return [str(t['id']) for t in J('topics.json')]
def posted():return J('posted.json',{})
def releases():return {r['tagName'][5:] for r in json.loads(gh('release','list','-R',R,'-L','100','--json','tagName')) if r['tagName'].startswith('work-')}
def state():
    """finished = made and not posted yet, open = begun but not finished, new = not begun; all in the order of topics.json"""
    from run import assets
    P=posted();E=releases();F=[];O=[];N=[]
    for i in topics():
        if i in P and P[i].get('done'):continue
        (N if i not in E else F if 'post.json' in assets(i) else O).append(i)
    return F,O,N
def next_id():
    F,O,N=state()
    if O:return O[0]
    if not N:raise SystemExit('no topic left: topics.json needs new questions')
    return N[0]
if __name__=='__main__':print(state())
