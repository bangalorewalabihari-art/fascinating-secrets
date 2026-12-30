"""Writes one script a day ahead with the free Gemini, so that ten always wait in reels/<id>. Started by tick.py once a day after Gemini's new day has begun."""
import os,subprocess,sys
from run import ROOT
from stock import state
KEEP=10
def main():
    has=lambda i:os.path.exists(f'{ROOT}/reels/{i}/script.json');_,_,N=state()
    if sum(map(has,N))>=KEEP:print('enough scripts');return
    if all(map(has,N)):
        import topics;topics.main();_,_,N=state()
    done=None
    for i in [i for i in N if not has(i)][:2]:                           # one subject may have too few sources: then the next one
        r=subprocess.run([sys.executable,'maker/script.py',i],cwd=ROOT).returncode
        if not r and has(i):done=i;break
    subprocess.run(['bash','-c','git config user.name reel-bot; git config user.email reel-bot@users.noreply.github.com; git add reels; git diff --cached --quiet && exit 0; git commit -qm "script written ahead"; for k in 1 2 3 4 5; do git pull -q --rebase && git push -q && exit 0; sleep 5; done; exit 1'],cwd=ROOT,check=True)
    if not done:raise SystemExit('no script was finished today, tomorrow again')
    print('script ready for topic',done)
if __name__=='__main__':main()
