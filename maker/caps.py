"""Captions, big words, sounds and cut times of one reel. python maker/caps.py <reel folder>
Everything hangs on a word of the script ("line" + "at"), never on typed seconds. Writes cap.ass, sfx.json, shots.json."""
import sys,os,re
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)));from common import *;from align import find,plain
from PIL import ImageFont
# key word, big word fill, big word outline (ASS order is BGR). Another set for every reel, never yellow (the owner's rule).
PAL={'cyan':('&HFFE33B&','&H00FFFFFF','&H00A8620A'),'green':('&H7CF04A&','&H00FFFFFF','&H00367A12'),'pink':('&HB47BFF&','&H00FFFFFF','&H006A1FC4'),'orange-red':('&H4C7DFF&','&H00FFFFFF','&H001E32D2'),'violet':('&HFF9AC2&','&H00FFFFFF','&H00A02C6A')}
WH='&HFFFFFF&';HIGH={'top':300,'mid':1180}
F={k:ImageFont.truetype(f'{ROOT}/fonts/{f}',100) for k,f in(('A','Mukta-ExtraBold.ttf'),('B','Khand-Bold.ttf'))}
def fit(t,font,size,room=960):
    """largest size at which the text stays inside the frame (libass size = ascent + descent)"""
    f=F[font];w=f.getlength(t)/sum(f.getmetrics())*size;return size if w<=room else int(size*room/w)
tm=lambda t:'%d:%02d:%05.2f'%(t//3600,t//60%60,t%60)
def groups(J,T):
    C=[]
    for i,W in enumerate(T['words']):
        A=[w for w,_ in W];t=[s for _,s in W];cur=[];G=[]
        for j,w in enumerate(A):
            if cur and (len(' '.join(A[k] for k in cur))+len(w)>19 or len(cur)>=4):G.append(cur);cur=[]
            cur.append(j)
            if re.search(r'[।?!,]$|\.\.\.$',w):G.append(cur);cur=[]
        if cur:G.append(cur)
        M=[]
        for g in G:                                               # no lonely flash words
            d=(t[g[-1]+1] if g[-1]+1<len(A) else T['ends'][i])-t[g[0]]
            if M and d<.42 and len(' '.join(A[k] for k in M[-1]+g))<=24:M[-1]+=g
            else:M.append(g)
        C+=[[t[g[0]],[A[k] for k in g],T['ends'][i]] for g in M]
    return C
def when(T,x):return T['words'][x['line']-1][find([w for w,_ in T['words'][x['line']-1]],x.get('at'))][1]
def main(D):
    J,T=load(D+'/reel.json'),load(D+'/times.json');Y,FILL,EDGE=PAL[J['color']];C=groups(J,T);key={plain(k) for k in J.get('key',[])}
    o=f'''[Script Info]
PlayResX: 1080
PlayResY: 1920
WrapStyle: 2
[V4+ Styles]
Format: Name,Fontname,Fontsize,PrimaryColour,OutlineColour,BackColour,Bold,BorderStyle,Outline,Shadow,Alignment,MarginL,MarginR,MarginV
Style: A,Mukta ExtraBold,132,&H00FFFFFF,&H00101010,&H80000000,0,1,8,4,2,40,40,440
Style: B,Khand Bold,210,{FILL},{EDGE},&H64000000,0,1,18,8,5,40,40,0
[Events]
Format: Layer,Start,End,Style,Text
'''
    for k,(a,w,e) in enumerate(C):
        b=min(C[k+1][0] if k+1<len(C) else e+.25,e+.35);s=fit(' '.join(w),'A',132);txt=' '.join('{\\c%s}%s{\\c%s}'%(Y,x,WH) if plain(x) in key else x for x in w)
        o+=f'Dialogue: 0,{tm(a)},{tm(b)},A,'+('{\\fs%d'%s if s<132 else '{')+'\\fscx90\\fscy90\\t(0,100,\\fscx100\\fscy100)}'+txt+'\n'
    B=sorted(([when(T,x),x] for x in J['big']),key=lambda q:q[0]);S=[]
    for k,(a,x) in enumerate(B):
        nx=B[k+1][0]-.08 if k+1<len(B) else T['dur'];b=min(nx,a+x.get('hold',1.7),T['ends'][x['line']-1]+.3);z=fit(x['text'],'B',x.get('size',210),940);y=x.get('y','top');y=HIGH.get(y,y);col='\\c&H2B2BFF&\\3c&H000000&' if x.get('dark') else ''
        if b-a<.55:raise ValueError(f'big word "{x["text"]}" would stand only {b-a:.2f} s')
        o+=f'Dialogue: 1,{tm(a)},{tm(b)},B,'+'{\\pos(540,%d)\\fs%d%s\\fscx160\\fscy160\\alpha&H90&\\t(0,130,\\fscx100\\fscy100\\alpha&H00&)\\fad(0,90)}'%(y,z,col)+x['text']+'\n'
        s=x.get('sound','pop');S+={'pop':[('pop',a,.32)],'boom':[('boom',a-.07,.75)],'chime':[('chime',a,.42)],'click':[('click',a,.4)],'none':[]}[s]
    open(D+'/cap.ass','w',encoding='utf8').write(o)
    # cuts: every shot starts on its word
    Q=[];
    for s in J['shots']:q=dict(s);q['start']=round(when(T,s),2);Q.append(q)
    Q[0]['start']=0.0;L=[b['start']-a['start'] for a,b in zip(Q,Q[1:]+[dict(start=T['dur'])])]
    if min(L)<1.0 or max(L)>6.5:raise ValueError('shot lengths %.1f to %.1f s: '%(min(L),max(L))+', '.join(f"{q['name']} {l:.1f}" for q,l in zip(Q,L) if l<1 or l>6.5))
    if len({q['name'] for q in Q})<len(Q):raise ValueError('two shots have the same name')
    save(D+'/shots.json',dict(end=T['dur'],shots=Q));last=0
    for q in Q[1:]:                                               # a soft whoosh now and then, only on a cut that opens a new line
        if q['start']-last>5 and min(abs(q['start']-s) for s in T['starts'])<.15:S.append(('whoosh',q['start']-.12,.26));last=q['start']
    save(D+'/sfx.json',sorted(S,key=lambda s:s[1]));print(len(C),'captions,',len(B),'big words,',len(Q),'shots %.1f to %.1f s,'%(min(L),max(L)),len(S),'sounds');return C,B,Q
if __name__=='__main__':main(sys.argv[1])
