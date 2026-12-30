"""Gemini (this project's own free key): asks for one JSON object, checks it, moves on to the next model when one is busy or used up."""
import http.client,base64,json,re,time,urllib.error,urllib.request
from common import env,post
MODELS=[m.strip() for m in env('MAKER_MODELS','gemini-3.8-flash,gemini-3.7-flash,gemini-3.6-flash,gemini-3.5-flash,gemini-4-hydrogen,gemini-4-helium').split(',')]   # never a "lite" model for scripts
SPENT=set()
RESERVE=['@cf/meta/llama-4-scout-17b-16e-instruct','@cf/mistralai/mistral-small-3.1-24b-instruct']   # free on our Cloudflare account; only for looking at pictures, their Hindi is too weak
def reserve(prompt,check,images,errs):
    """when Gemini is used up for today, pictures are looked at by a model on Cloudflare"""
    for m in RESERVE:
        extra=' Answer with the JSON object only.'
        for _ in range(2):
            c=[dict(type='text',text=prompt+extra)]+[dict(type='image_url',image_url=dict(url='data:image/jpeg;base64,'+base64.b64encode(i).decode())) for i in images]
            s,r=post(f'https://api.cloudflare.com/client/v4/accounts/{env("CLOUDFLARE_ACCOUNT_ID")}/ai/v1/chat/completions',json.dumps(dict(model=m,messages=[dict(role='user',content=c)],max_tokens=1500,temperature=.1)).encode(),{'Authorization':'Bearer '+env('CLOUDFLARE_API_TOKEN'),'Content-Type':'application/json'},timeout=120,tries=3)
            if s!=200:errs.append(f'{m} {s}');break
            try:
                t=json.loads(r)['choices'][0]['message']['content'];j=t if isinstance(t,dict) else json.loads(t[t.index('{'):t.rindex('}')+1]);bad=check(j) if check else None
                if not bad:print('  ',m,'ok (reserve)',flush=True);return j
            except (KeyError,IndexError,TypeError,ValueError,AttributeError) as e:bad=type(e).__name__
            errs.append(f'{m}: {bad}');extra=f' Answer with the JSON object only. Your last answer was rejected: {bad}.'
def ask(prompt,check=None,temp=.7,rounds=3,images=()):
    if not env('GEMINI_API_KEY'):raise RuntimeError('GEMINI_API_KEY is missing')
    errs=[]
    for i,m in enumerate(MODELS*rounds):
        if m in SPENT:continue
        if i and i%len(MODELS)==0:time.sleep(45)
        extra=''
        for _ in range(3):
            b={'contents':[{'role':'user','parts':[{'text':prompt+extra}]+[{'inlineData':{'mimeType':'image/jpeg','data':base64.b64encode(i).decode()}} for i in images]}],'generationConfig':{'responseMimeType':'application/json','temperature':temp}}
            try:
                r=json.load(urllib.request.urlopen(urllib.request.Request(f'https://generativelanguage.googleapis.com/v1beta/models/{m}:generateContent',data=json.dumps(b).encode(),headers={'Content-Type':'application/json','x-goog-api-key':env('GEMINI_API_KEY')}),timeout=240))
                j=json.loads(''.join(p.get('text','') for p in r['candidates'][0]['content']['parts'] if not p.get('thought')))
                if isinstance(j,list) and len(j)==1:j=j[0]
                bad=check(j) if check else None
                x=re.search(r'(?:^|[\s"(])([\u0900-\u0903\u093a-\u094f\u0962\u0963][\u0900-\u097f]*)',json.dumps(j,ensure_ascii=False))
                if not bad and x:bad=f'the Hindi word {x[1]} is broken: it starts with a vowel sign'
                if not bad:print('  ',m,'ok',flush=True);return j
                errs.append(f'{m}: {bad}');print('  ',m,'rejected:',str(bad)[:300],flush=True);extra=f'\n\nYour last answer was rejected: {bad}. Fix exactly that and give the complete answer again.'
            except urllib.error.HTTPError as e:
                w=e.read().decode('utf8','ignore');errs.append(f'{m} {e.code}')
                if e.code==429 and 'PerDay' not in w and 'PerMinute' in w:time.sleep(40);continue
                if e.code in(400,401,403,404,429):SPENT.add(m)
                break
            except (OSError,http.client.HTTPException) as e:errs.append(f'{m} {type(e).__name__}');break
            except (KeyError,IndexError,TypeError,ValueError,AttributeError) as e:errs.append(f'{m} {type(e).__name__}');extra='\n\nYour last answer did not have the asked JSON shape. Answer again with every field.'
    j=reserve(prompt,check,images,errs) if images else None
    if j:return j
    raise RuntimeError('no usable answer: '+' | '.join(errs)[-900:])
