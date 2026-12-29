"""Shared helpers: keys, JSON files, Deepgram voice, FLUX.2 pictures on Cloudflare."""
import base64,http.client,io,json,os,subprocess,time,urllib.error,urllib.request,uuid
HERE=os.path.dirname(os.path.abspath(__file__));ROOT=os.path.dirname(HERE)
def env(k,d=''):
    if os.environ.get(k):return os.environ[k].strip().lstrip('\ufeff')
    f=ROOT+'/.env'
    if os.path.exists(f):
        for l in open(f,encoding='utf-8-sig'):
            if l.startswith(k+'='):return l.split('=',1)[1].strip()
    return d
def load(p,d=None):
    try:return json.load(open(p,encoding='utf8'))
    except FileNotFoundError:return d
def save(p,x):
    with open(p+'.tmp','w',encoding='utf8') as f:json.dump(x,f,ensure_ascii=False,indent=1)
    os.replace(p+'.tmp',p)
def ff(*a):subprocess.run(['ffmpeg','-y','-v','error',*map(str,a)],check=True)
def post(u,data,h,timeout=90,tries=4):
    """POST; waits and tries again only when the service is busy. Returns (status, body)."""
    for a in range(tries):
        try:
            with urllib.request.urlopen(urllib.request.Request(u,data=data,headers={'User-Agent':'curl/8',**h}),timeout=timeout) as r:return r.status,r.read()
        except urllib.error.HTTPError as e:
            c,b=e.code,e.read()
            if c not in(408,429,500,502,503,504):return c,b
        except (OSError,http.client.HTTPException) as e:c,b=0,type(e).__name__.encode()      # also a connection that breaks in the middle of an answer
        if a+1<tries:time.sleep(5*(a+1))
    return c,b
def speak(text,path,speed,expr):
    s,b=post(f'https://api.deepgram.com/v2/speak?model=flux-ajay-hi&encoding=linear16&container=wav&sample_rate=48000&speed={speed}&expressivity={expr}',json.dumps({'text':text}).encode(),{'Authorization':'Token '+env('DEEPGRAM_API_KEY'),'Content-Type':'application/json'})
    if s!=200:raise RuntimeError(f'voice service answered {s}: '+b[:200].decode('utf8','replace'))
    open(path,'wb').write(b)
def picture(prompt,refs=(),seed=7,w=768,h=1344):
    """One picture as bytes. refs = picture paths, sent at most 510 px (the model's limit)."""
    from PIL import Image
    b=uuid.uuid4().hex;o=b''
    for k,v in(('prompt',prompt),('width',w),('height',h),('seed',seed)):o+=f'--{b}\r\nContent-Disposition: form-data; name="{k}"\r\n\r\n{v}\r\n'.encode()
    for i,p in enumerate(refs):
        im=Image.open(p).convert('RGB');im.thumbnail((510,510));f=io.BytesIO();im.save(f,'PNG');o+=f'--{b}\r\nContent-Disposition: form-data; name="input_image_{i}"; filename="{i}.png"\r\nContent-Type: image/png\r\n\r\n'.encode()+f.getvalue()+b'\r\n'
    s,r=post(f"https://api.cloudflare.com/client/v4/accounts/{env('CLOUDFLARE_ACCOUNT_ID')}/ai/run/@cf/black-forest-labs/flux-2-klein-4b",o+f'--{b}--\r\n'.encode(),{'Authorization':'Bearer '+env('CLOUDFLARE_API_TOKEN'),'Content-Type':'multipart/form-data; boundary='+b})
    if s!=200:raise RuntimeError(f'picture service answered {s}: '+r[:250].decode('utf8','replace'))
    return base64.b64decode(json.loads(r)['result']['image'])
