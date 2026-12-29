"""Viral agent of Fascinating Secrets. Free, no key, no AI guessing: only what people in India really type and what really gets views.
  python -X utf8 agent/viral.py post "गिरमिटिया मजदूर" "girmitiya" "#girmitiya" "#fiji"   -> description (searched questions) + hashtags for one reel
  python -X utf8 agent/viral.py topics                               -> next topics, best first (agent/topics.json)
Sources: Google + YouTube autocomplete (India), YouTube search (views and age), YouTube hashtag pages (how many videos)."""
import datetime, json, os, re, sys, time, urllib.parse, urllib.request
from concurrent.futures import ThreadPoolExecutor
HERE = os.path.dirname(os.path.abspath(__file__)); UA = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/140', 'Accept-Language': 'en'}
quote = urllib.parse.quote
ASK = re.compile(r'क्यों|क्यूं|कैसे|कौन|कितन|किसे|किसने|कहाँ|कहां|क्या|\b(kyu|kyun|kyon|kaise|kaun|kitn\w|kise|kisne|kahan|kya|why|how|who|what)\b', re.I)
BAD = re.compile(r'\b(bjp|congress|modi|rahul gandhi|sex|porn|xxx|rape|suicide|hindu|muslim|kill)\b|मोदी|भाजपा|कांग्रेस|हिंदू|मुस्लिम|सेक्स|लड़की|हत्या|class ?\d+|कक्षा|mcq|in english|speech|निबंध|पाठ|songs?|movie|games?|status|news', re.I)
SPAM = {'shorts', 'short', 'viral', 'trending', 'ytshorts', 'youtubeshorts', 'shortvideo', 'viralshorts', 'shortsfeed', 'trendingshorts', 'viralvideo', 'shortsvideo', 'reels', 'explore', 'fyp', 'youtube', 'video', 'subscribe', 'like', 'motivation', 'ssc', 'upsc', 'gk', 'gs', 'bseb'}

BROAD = {'facts', 'history', 'indianhistory', 'hindifacts', 'factsinhindi', 'didyouknow', 'india', 'amazingfacts', 'knowledge', 'explained'}      # true for every reel of the niche


def get(u, tries=3):
    for i in range(tries):
        try: return urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=20).read().decode('utf8', 'ignore')
        except Exception: time.sleep(1.5 * (i + 1))
    return ''


def typed(q, yt=True):
    """What people in India type after these words, most typed first."""
    x = get('https://suggestqueries.google.com/complete/search?client=firefox&hl=hi&gl=IN' + ('&ds=yt' if yt else '') + '&q=' + quote(q))
    try: return [re.sub(r'\s+', ' ', s).strip() for s in json.loads(x)[1]]
    except Exception: return []


def num(s):
    m = re.search(r'([\d.,]+)\s*(thousand|million|billion|lakh|crore|[KMB])?', s or '', re.I)
    return int(float(m[1].replace(',', '')) * {'t': 1e3, 'k': 1e3, 'm': 1e6, 'b': 1e9, 'l': 1e5, 'c': 1e7, '': 1}[(m[2] or '')[:1].lower()]) if m and m[1].strip('.,') else 0


def days(s):
    m = re.search(r'(\d+)\s*(hour|day|week|month|year|h|d|w|mo|y)', s or ''); u = {'h': 0, 'd': 1, 'w': 7, 'y': 365}
    return None if not m else max(1, int(m[1]) * (30 if m[2][:2] == 'mo' else u[m[2][0]]))


def videos(q, month=False, sp=''):
    """Videos and Shorts of a search: title, views, age in days. month = only those of the last month; sp = another YouTube filter."""
    m = re.search(r'var ytInitialData = (\{.*?\});</script>', get('https://www.youtube.com/results?hl=en&gl=IN&search_query=' + quote(q) + ('&sp=' + (sp or 'EgIIBA%3D%3D') if month or sp else '')), re.S); out = []
    if not m: return []

    def walk(o):
        if isinstance(o, list): [walk(x) for x in o]
        elif isinstance(o, dict):
            if 'videoRenderer' in o:
                v = o['videoRenderer']; out.append(dict(t=''.join(r['text'] for r in v['title'].get('runs', [])), v=num((v.get('viewCountText') or {}).get('simpleText')), d=days((v.get('publishedTimeText') or {}).get('simpleText')), s=False))
            elif 'shortsLockupViewModel' in o:
                a = o['shortsLockupViewModel'].get('accessibilityText', ''); r = re.match(r'(.*), ([\d.,]+ ?\w*) views?, (.*?ago)', a, re.S)
                if r: out.append(dict(t=r[1], v=num(r[2]), d=days(r[3]), s=True))
            else: [walk(x) for x in o.values()]
    walk(json.loads(m[1])); return out


def words(s): return {w for w in re.findall(r'[\w\u0900-\u097f]+', s.lower()) if len(w) > 2 and not ASK.fullmatch(w)}


def tag_size(t):
    m = re.search(r'([\d.,]+[KMB]?) videos', get('https://www.youtube.com/hashtag/' + quote(t), 2)); return num(m[1]) if m else 0


def clean(q): return re.sub(r'\s+', ' ', q.replace('मजदूर', 'मज़दूर')).strip(' ?') + '?'


def post(names):
    """names: the subject in Hindi and in Roman letters. Only questions people type; only hashtags that videos with views on this subject carry."""
    L = []
    for n in names:
        for y in (True, False): L += [(i, s) for i, s in enumerate(typed(n, y))]
    C = {}
    for i, s in L:
        if ASK.search(s) and not BAD.search(s) and re.search('[\u0900-\u097f]', s) and not re.search('[a-z]', s, re.I): C[s] = C.get(s, 0) + 10 - i
    Q = []
    for s in sorted(C, key=lambda s: -C[s]):                      # two questions that do not ask the same thing
        k = lambda x: next((g for g, r in (('mean', 'किसे क|क्या है|अर्थ|तात्पर्य|समझते'), ('who', 'कौन'), ('why', 'क्यों'), ('how', 'कैसे'), ('num', 'कितन')) if re.search(r, x)), x)
        if k(s) not in [k(x) for x in Q]: Q.append(s)
        if len(Q) == 2: break
    V = [v for q in names for m in (True, False) for v in videos(q, m)]; T = {}; seen = set(); subject = set().union(*map(words, names))
    for v in V:
        if v['t'] in seen or not subject & words(v['t']): continue
        seen.add(v['t'])
        for h in {x.lower() for x in re.findall(r'#([\w\u0900-\u097f]+)', v['t'])} - SPAM: T.setdefault(h, []).append(v['v'])
    good = sorted(((h, len(x), sum(x)) for h, x in T.items() if len(x) >= 2), key=lambda x: -x[2])[:14]
    with ThreadPoolExecutor(5) as ex: size = list(ex.map(lambda g: tag_size(g[0]), good))
    return dict(questions=[clean(s) for s in Q], typed=[s for s in sorted(C, key=lambda s: -C[s])][:8], tags=[dict(tag=g[0], videos=g[1], views=g[2], all=z) for g, z in zip(good, size)], read=len(seen))


# the owner's niche: 3D stories that explain "Indians, money and the world", history and curious facts about countries. Nothing else counts.
FIELD = ['विदेश में भारतीय', 'भारतीय मूल के लोग', 'अंग्रेजों का राज भारत', 'ईस्ट इंडिया कंपनी', 'भारत का इतिहास रोचक', 'इतिहास की अनसुनी कहानी', 'दुनिया के देश रोचक तथ्य', 'देश इतना अमीर कैसे', 'अजीब देश की कहानी', 'पैसे का इतिहास', 'रुपया और डॉलर की कहानी', 'सोने का इतिहास', 'दुबई की कहानी', 'रोचक तथ्य देश', 'indian history facts hindi shorts', 'british india history hindi shorts', 'country facts hindi shorts', 'geography facts hindi shorts', 'indians abroad story hindi', 'richest country hindi facts', 'money history hindi', 'untold history india hindi', '#indianhistory hindi', '#hindifacts देश', '#geography hindi', '#explained hindi history', '3d animation history hindi']
NICHE = re.compile('इतिहास|अंग्रेज|अंग्रेज़|ब्रिटिश|गुलाम|ग़ुलाम|आज़ादी|आजादी|कंपनी|राजा|साम्राज्य|मुगल|विदेश|प्रवासी|मज़दूर|मजदूर|अमीर|गरीब|ग़रीब|कंगाल|पैसा|पैसे|रुपय|रुपए|डॉलर|नोट|सिक्क|सोना|सोने का|हीरा|हीरे|कोहिनूर|तेल|कर्ज|कर्ज़|देश|द्वीप|टापू|नक्शा|सीमा|पासपोर्ट|जहाज|जहाज़|समुद्र|शहर|गाँव|गांव|भारतीय|दुबई|सऊदी|अमेरिका|चीन|जापान|रूस|कनाडा|लंदन|नेपाल|भूटान|श्रीलंका|सिंगापुर|मलेशिया|मॉरीशस|फिजी|स्विट्जरलैंड|' + r'\b(history|british|britain|empire|coloni\w+|money|rich|richest|poor|dollar|rupee|gold|diamond|country|countries|island|passport|border|geography|indians?|dubai|saudi|qatar|usa|china|japan|russia|canada|london|singapore|fiji|mauritius)\b'.replace('|\\b', '\\b'), re.I)
OFF = re.compile(r'\bgk\b|gkin|gkq|quiz|सवाल|question|\blive\b|ep(isode)?[ .-]?\d|recipe|रेसिपी|बर्फी|भजन|राधा|कृष्ण|krishna|mahadev|महादेव|radhe|satguru|गुरु|cricket|क्रिकेट|ipl|song|गाना|dance|comedy|कॉमेडी|funny|motivat|राशिफल|horror|भूत|cartoon|free ?fire|bgmi|vlog|व्लॉग|rate today|आज का भाव|share market|trading|ट्रेडिंग|बिजनेस आइडिया|business idea', re.I)
def mine(s): return bool(NICHE.search(s)) and not OFF.search(s) and not BAD.search(s)


def trending():
    """Hashtags on the videos of our field that gain views fastest in India right now: videos of the last 7 days only, views per day."""
    with ThreadPoolExecutor(4) as ex: A = list(ex.map(lambda q: videos(q, sp='EgIIAw%3D%3D'), FIELD))
    T, seen = {}, set()
    for v in sum(A, []):
        if v['t'] in seen or not v['d'] or v['d'] > 8 or not mine(v['t']): continue
        seen.add(v['t'])
        for h in {x.lower() for x in re.findall(r'#([\w\u0900-\u097f]+)', v['t'])}: T.setdefault(h, []).append((v['v'] / v['d'], v['t']))
    R = [dict(tag=h, videos=len(x), per_day=round(sum(min(a, 20000) for a, _ in x)), top=max(x)[1][:80], general=h in SPAM) for h, x in T.items() if len(x) >= 3 and not BAD.search(h)]
    return len(seen), sorted(R, key=lambda x: -x['per_day'])


# the field "Indians, money and the world"; the agent finds the questions itself, these are only the first words
PLACE = 'दुबई सऊदी कतर कुवैत ओमान बहरीन कनाडा अमेरिका लंदन ऑस्ट्रेलिया सिंगापुर मलेशिया मॉरीशस फिजी सूरीनाम नेपाल भूटान श्रीलंका जापान चीन रूस स्विट्जरलैंड नॉर्वे'.split()
SEED = [f'{p} {w}' for p in PLACE for w in ('इतना अमीर', 'में भारतीय', 'क्यों', 'कैसे')] + ['भारतीय पासपोर्ट', 'भारतीय विदेश क्यों', 'भारत का सोना', 'कोहिनूर', 'डॉलर इतना', 'रुपया क्यों', 'सोना इतना महंगा क्यों', 'पेट्रोल कैसे', 'दुनिया का सबसे अमीर देश', 'दुनिया का सबसे छोटा देश', 'समुद्र के नीचे', 'भारत से अलग', 'अंग्रेज भारत से', 'ईस्ट इंडिया कंपनी कैसे', 'नोट कैसे', 'हवाई जहाज कैसे', 'जहाज कैसे', 'सूरत हीरा', 'केरल के लोग', 'बिहार के लोग', 'गुजराती अमेरिका', 'पंजाबी कनाडा']
# subjects of the creator whose format we follow, never his: and what we have made already
NEVER = re.compile('नौरू|nauru|इकामा|iqama|कुवैत 1990|bcci|सिंधु जल|शहद|गिरमिटिया|गिरमिट')


HOWTO = re.compile('बनाते|बनाएं|बनाये|बनाया जाता|जाने|जाएं|चलाएं|करते|करें|दिखत|जा सकते|जाते|भरें|निकलता|रहते|होते|पिया|नाम जप|खरीद|बुक|अप्लाई|वीजा|visa|salary|सैलरी|भाव|रेट|बाढ़|जल रहा|डूब|भूकंप|युद्ध|हमला')
COMMON = set('है हैं था थे थी का की के को में से पर ने और यह वह ये भी इतना इतनी इतने सबसे बना बने बनता बनती बनी हुआ हुई हुए अलग लोग लोगों देश दुनिया भारत भारतीय गया रहा रही होता जाता सा सी बड़ा'.split())
def core(s): return {w for w in words(s) if w not in COMMON and not ASK.search(w)}


def hot():
    """Fastest Hindi videos of the last 7 days in our field: what is running right now."""
    with ThreadPoolExecutor(4) as ex: A = list(ex.map(lambda q: videos(q, sp='EgIIAw%3D%3D'), FIELD))
    U = {v['t']: v for v in sum(A, []) if v['d'] and v['d'] <= 8 and re.search('[\u0900-\u097f]', v['t']) and mine(v['t'])}
    return sorted((dict(t=v['t'], per_day=round(v['v'] / v['d']), views=v['v'], days=v['d']) for v in U.values()), key=lambda x: -x['per_day'])[:25]


def topics():
    with ThreadPoolExecutor(6) as ex: A = list(ex.map(typed, SEED))
    C = {}
    for L in A:
        for i, s in enumerate(L):
            if ASK.search(s) and not BAD.search(s) and not NEVER.search(s) and not HOWTO.search(s) and not OFF.search(s) and core(s) and re.search('[\u0900-\u097f]', s) and 3 <= len(s.split()) <= 11: C[s] = max(C.get(s, 0), 10 - i)
    S = sorted(C, key=lambda s: -C[s]); K = []
    for s in S:                                                   # the same question in other words counts once
        if all(len(words(s) & words(k)) / max(1, min(len(words(s)), len(words(k)))) < .75 for k in K): K.append(s)
    K = K[:70]; print(f'{sum(map(len, A))} searches read, {len(C)} questions, {len(K)} different ones checked on YouTube', flush=True)

    def look(s):
        w = core(s); R = [v for v in videos(s, True) if v['d'] and w <= words(v['t'])]
        old = [v for v in videos(s) if w <= words(v['t'])]
        R.sort(key=lambda v: -v['v']); top = R[:3]
        return dict(q=s, month=sum(v['v'] for v in top), best=top[0] if top else None, n=len(R), ever=max([v['v'] for v in old] or [0]), typed=C[s])
    with ThreadPoolExecutor(4) as ex: T = list(ex.map(look, K))
    T.sort(key=lambda t: -(t['month'] * 3 + t['ever'] ** .8)); return T


def describe(names, marks, question):
    """Text under a reel: one or two questions people really search + up to 5 hashtags (own subject first, then what runs in the niche this week)."""
    try: r = post(names)
    except Exception as e: print('search reading failed:', type(e).__name__); r = dict(questions=[], tags=[])
    try: n, R = trending()
    except Exception as e: print('trend reading failed:', type(e).__name__); R = []
    own = [m.lower().lstrip('#') for m in marks][:2]; use = own + [x['tag'] for x in R if x['tag'] in BROAD and x['tag'] not in own]
    for x in ('facts', 'history', 'hindifacts', 'india'):
        if len(use) < 5 and x not in use: use.append(x)
    return ' '.join(r['questions'] or [question]) + '\n' + ' '.join('#' + x for x in use[:5])


if __name__ == '__main__':
    if sys.argv[1:2] == ['post']:
        # '#fiji' on the command line = tag of the reel's own subject
        A = [x for x in sys.argv[2:] if x[0] != '#']; mark = [x[1:].lower() for x in sys.argv[2:] if x[0] == '#']; r = post(A); n, R = trending(); r['now'] = R[:20]; r['week_videos'] = n
        # 5 tags: up to 2 of the subject itself, then those that run fastest this week AND are true for any reel of the niche
        own = (mark or [x['tag'] for x in r['tags'] if x['tag'] in {a.lower().replace(' ', '') for a in A}])[:2]
        r['use'] = (own + [x['tag'] for x in R if x['tag'] in BROAD and x['tag'] not in own])[:5]
        r['text'] = ' '.join(r['questions']) + '\n' + ' '.join('#' + x for x in r['use'])
        json.dump(dict(r, date=str(datetime.date.today())), open(os.path.join(HERE, 'post.json'), 'w', encoding='utf8'), ensure_ascii=False, indent=1); print(r['text'])
    else:
        T, N = topics(), hot(); json.dump(dict(date=str(datetime.date.today()), niche='भारतीय, पैसा और दुनिया', hot=N, topics=T), open(os.path.join(HERE, 'topics.json'), 'w', encoding='utf8'), ensure_ascii=False, indent=1)
        print('RUNNING NOW (views a day)'); [print(f"{h['per_day']:>9,} | {h['days']} d | {h['t'][:100]}") for h in N]; print('SEARCHED: month | best ever | question')
        for t in T[:30]: print(f"{t['month']:>10,} | {t['ever']:>11,} | {t['n']:>2} | {t['q']} | {(t['best'] or {}).get('t', '')[:70]}")
