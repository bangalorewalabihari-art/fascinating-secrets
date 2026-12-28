"""Finds the pages a script may be based on: Wikipedia articles plus the outside pages those articles cite (government, university, news). No AI here."""
import html,json,re,time,urllib.error,urllib.parse,urllib.request
from concurrent.futures import ThreadPoolExecutor
BOT={'User-Agent':'HistoryFactBot/1.0 (educational videos)'};WEB={'User-Agent':'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/140.0 Safari/537.36','Accept-Language':'en'}
def get(u,h=WEB,timeout=20):
    try:
        with urllib.request.urlopen(urllib.request.Request(u,headers=h),timeout=timeout) as r:
            if 'html' not in r.headers.get('content-type','') and 'json' not in r.headers.get('content-type',''):return ''
            return r.read(3000000).decode('utf8','ignore')
    except Exception:return ''
def text(h):return re.sub(r'\s+',' ',html.unescape(re.sub(r'<[^>]+>',' ',re.sub(r'(?s)<(script|style|svg|noscript|nav|footer|header)\b.*?</\1>',' ',h)))).strip()
def wiki(**k):
    """Wikipedia asks for a slow pace: one call a second, and it is obeyed when it says how long to wait"""
    u='https://en.wikipedia.org/w/api.php?'+urllib.parse.urlencode(dict(format='json',redirects=1,maxlag=5,**k))
    for a in range(5):
        time.sleep(1)
        try:
            with urllib.request.urlopen(urllib.request.Request(u,headers=BOT),timeout=30) as r:j=json.load(r)
            if 'error' not in j:return j
            time.sleep(5)
        except urllib.error.HTTPError as e:
            if e.code not in(429,500,502,503,504):return {}
            time.sleep(min(70,int(e.headers.get('retry-after') or 0)+2+5*a))
        except (OSError,ValueError):time.sleep(4)
    raise RuntimeError('Wikipedia gave no answer')
host=lambda u:'.'.join(re.sub(r'^www\d?\.','',urllib.parse.urlparse(u).netloc.lower()).split('.')[-3:])
norm=lambda s:re.sub(r'[^a-z0-9]+',' ',s.lower()).strip()
BADHOST=re.compile(r'wikipedia|wikidata|wikimedia|archive\.org|google|youtube|facebook|twitter|x\.com|instagram|doi\.org|jstor|worldcat|amazon|reddit|quora|pinterest|blogspot|wordpress')
def useful(x,M,room=9000):
    """the passages of a long page that speak about the subject, in their order"""
    if len(x)<=room:return x
    W=[x[i:i+700] for i in range(0,len(x),700)];R=sorted(range(len(W)),key=lambda i:-(sum(min(W[i].lower().count(m),3) for m in M)+(.5 if re.search(r'\d',W[i]) else 0)+(1 if i==0 else 0)));keep=sorted(R[:room//700]);o='';last=-1
    for i in keep:o+=('' if i==last+1 else ' ... ')+W[i];last=i
    return o
def shingles(x):w=norm(x).split();return {' '.join(w[i:i+7]) for i in range(0,max(1,len(w)-7),3)}|{' '.join(w[i:i+7]) for i in range(1,max(1,len(w)-7),3)}|{' '.join(w[i:i+7]) for i in range(2,max(1,len(w)-7),3)}
def same(a,b):A,B=shingles(a),shingles(b);return len(A&B)>.12*min(len(A),len(B))
def collect(queries,must,most=16):
    """queries = searches, must = words of the subject. Returns {letter: {url, site, text}}"""
    T=[]
    for q in queries:
        for r in wiki(action='query',list='search',srsearch=q,srlimit=2).get('query',{}).get('search',[]):
            if r['title'] not in T:T.append(r['title'])
    P=[];L={};M=[m.lower() for m in must]
    for t in T[:9]:
        x=' '.join(v.get('extract','') for v in wiki(action='query',prop='extracts',explaintext=1,titles=t).get('query',{}).get('pages',{}).values());x=re.sub(r'\s+',' ',x)
        if len(x)<1500 or not any(m in x.lower() for m in M):continue
        P.append(dict(url='https://en.wikipedia.org/wiki/'+t.replace(' ','_'),site='wikipedia.org',text=useful(x,M)))
        for u in wiki(action='parse',page=t,prop='externallinks').get('parse',{}).get('externallinks',[]):
            u='https:'+u if u.startswith('//') else u;h=host(u)
            if u.startswith('http') and not BADHOST.search(u) and not re.search(r'\.(pdf|jpg|png|xlsx?|zip)($|\?)',u,re.I):L.setdefault(h,[]).append(u)
    rank=lambda h:(0 if re.search(r'\.gov|\.gov\.|\.edu|\.ac\.|\.int$|un\.org|worldbank|imf\.org|britannica|bbc|reuters|history|museum',h) else 1)
    hit=lambda u:-sum(m in u.lower() for m in M);C=[u for h in sorted(L,key=lambda h:(min(map(hit,L[h])),rank(h))) for u in sorted(L[h],key=hit)[:2]][:60];score=lambda x:sum(min(x.lower().count(m),12) for m in M)
    R=[dict(url=u,site=host(u),text=useful(x,M)) for u,x in zip(C,ThreadPoolExecutor(12).map(lambda u:text(get(u,timeout=12)),C)) if len(x)>1500 and score(x)>=4 and sum(m in x.lower() for m in M)>=min(3,len(M))]
    R.sort(key=lambda p:-score(p['text']));seen={};O=[]
    for p in R:
        if any(same(p['text'],o['text']) for o in O+P):continue
        seen[p['site']]=seen.get(p['site'],0)+1
        if seen[p['site']]<=2:O.append(p)
    return {chr(65+i):p for i,p in enumerate(P[:7]+O[:most-min(len(P),7)])}
def quoted(P,q):
    """the quote really stands in that page (spacing and punctuation may differ)"""
    return bool(q and q.get('src') in P and len(norm(q.get('quote','')))>14 and norm(q['quote']) in norm(P[q['src']]['text']))
