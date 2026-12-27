"""python maker/split.py <reel> <machines> <this one>: the scene names of this machine, so that all have about the same number of seconds."""
import sys,json
J=json.load(open(sys.argv[1]+'/shots.json',encoding='utf8'));S=J['shots'];k,me=int(sys.argv[2]),int(sys.argv[3])
L=[(b-a['start'],a['name']) for a,b in zip(S,[s['start'] for s in S[1:]]+[J['end']])];B=[[0,[]] for _ in range(k)]
for d,n in sorted(L,reverse=True):b=min(B,key=lambda b:b[0]);b[0]+=d;b[1].append(n)
print('\n'.join(B[me][1]))
