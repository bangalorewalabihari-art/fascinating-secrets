"""Keeps two finished reels in stock: begins the next one, takes up one that stopped, finds new questions in time. Runs every few hours, costs a minute."""
import json,os,time
from run import gh,J,R
from stock import state
KEEP=2
def write_ahead():
    """once a day, after Gemini's new day has begun (08:00 UTC), the next script is written"""
    try:
        t=time.gmtime();day=time.strftime('%Y-%m-%d',t);X=json.loads(gh('run','list','-R',R,'--workflow','script.yml','-L','5','--json','createdAt'))
        if t.tm_hour>=8 and not any(x['createdAt'][:10]==day for x in X):gh('workflow','run','script.yml','-R',R);print('script writer started')
    except Exception as e:print('script writer not started:',str(e)[:200])
def main():
    write_ahead()
    r=[x for x in json.loads(gh('run','list','-R',R,'--workflow','make.yml','-L','20','--json','status,displayTitle,createdAt,conclusion'))]
    if any(x['status']!='completed' for x in r):print('a reel is being made');return
    F,O,N=state();print('finished',F,'open',O,'new',len(N))
    if len(N)+len(O)<3:
        import topics
        try:topics.main()
        except Exception as e:print('no new questions today:',str(e)[:300])
        F,O,N=state()
    if len(F)>=KEEP:print('enough in stock');return
    day=time.strftime('%Y-%m-%d',time.gmtime());n=lambda i:sum(x['displayTitle'].startswith(f'reel {i} ') and x['createdAt'][:10]==day and x['conclusion']!='success' for x in r)
    C=[i for i in O+N if n(i)<3]                                         # a reel that failed three times today makes room for the next question
    if C:gh('workflow','run','make.yml','-R',R,'-f','id='+C[0]);print('started reel',C[0])
if __name__=='__main__':main()
