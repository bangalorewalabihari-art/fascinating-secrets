"""Finds when every word of the APPROVED text is spoken, from what Whisper heard. The text on screen is always ours, never Whisper's."""
import re,difflib
from hindi import say
def plain(w):return re.sub(r'^[^\w\u0900-\u097f]+|[^\w\u0900-\u097f]+$','',w)
def nz(t,names={}):
    """spelling differences that sound the same are made equal; English words get their Hindi spelling"""
    t=t.lower()
    for a,b in names.items():t=t.replace(a.lower(),b)
    for a,b in(('़',''),('ँ','ं'),('ी','ि'),('ू','ु')):t=t.replace(a,b)
    return re.sub('[^\u0900-\u097fa-z0-9]','',t)
def digits(t):
    """11 ,000 -> ग्यारह हज़ार"""
    t=re.sub(r'(?<=\d)\s*,\s*(?=\d{2,3})','',t);return re.sub(r'\d+',lambda m:say(int(m[0])) if int(m[0])<10**7 else m[0],t)
def ratio(text,heard,names={}):return difflib.SequenceMatcher(None,nz(text,names),nz(digits(heard),names),autojunk=False).ratio()
def wrong_numbers(text,heard):
    """numbers Whisper wrote as digits that are not in our text (ग्यारह हज़ार heard as 14,000)"""
    T={nz(w) for w in text.split()};return [d for d in re.findall(r'\d+',re.sub(r'(?<=\d)\s*,\s*(?=\d{2,3})','',heard)) if int(d)<10**7 and str(int(d)) not in text and any(nz(w) not in T for w in say(int(d)).split())]
def align(text,heard,start,end,names={}):
    """text; heard = [[word,start,end],...]. Returns (words, start time of each word, share of words found)."""
    A=text.split();B=[(nz(digits(w),names),s,e) for w,s,e in heard];n,m=len(A),len(B);sc=[[0]*(m+1) for _ in range(n+1)];bk={};R=[[difflib.SequenceMatcher(None,nz(a,names),b[0]).ratio() for b in B] for a in A]
    for a in range(n):
        for b in range(m):
            r=R[a][b];sc[a+1][b+1],bk[a+1,b+1]=max([(sc[a][b]+(r if r>.5 else -.1),'d'),(sc[a][b+1],'u'),(sc[a+1][b],'l')],key=lambda x:x[0])
    t=[None]*n;a,b=n,m
    while a and b:
        k=bk[a,b]
        if k=='d':
            if R[a-1][b-1]>.5:t[a-1]=B[b-1][1]
            a-=1;b-=1
        elif k=='u':a-=1
        else:b-=1
    hit=sum(x is not None for x in t);t[0]=start;K=[(j,x) for j,x in enumerate(t) if x is not None]+[(n,end)];ln=[len(nz(w,names))+1 for w in A]
    for (p,x),(q,y) in zip(K,K[1:]):
        w=sum(ln[p:q]);c=0
        for j in range(p,q):t[j]=x+(y-x)*c/w;c+=ln[j]
    return A,t,hit/n
def find(words,at):
    """'Fiji' or 'Fiji#2' (second time it is said in the line) -> its place in the line"""
    if at in(None,'',0):return 0
    at,_,k=str(at).partition('#');I=[i for i,w in enumerate(words) if plain(w)==plain(at)]
    if len(I)<int(k or 1):raise ValueError(f'"{at}" is not in the line: '+' '.join(words))
    return I[int(k or 1)-1]
