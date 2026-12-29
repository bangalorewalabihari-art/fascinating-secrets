"""Posts the next finished reel: Facebook, Instagram, YouTube. python maker/post.py [dry]
Each page is written down in posted.json the moment it is public, so nothing is ever posted twice; a page that failed is tried again at the next slot.
Switch: repository variable AUTO_POST=on. Once a day (Indian date)."""
import sys,os,json,http.client,time,datetime,subprocess,urllib.parse,urllib.request,urllib.error
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)));from common import env,save
from run import J,get,sh
V='v26.0';G='https://graph.facebook.com/'+V;DRY='dry' in sys.argv
class Public(Exception):"""perhaps public already: never try again by itself"""
def call(u,data=None,h=None,method=None,timeout=120,raw=False):
    if isinstance(data,dict):data=json.dumps(data).encode();h={'Content-Type':'application/json',**(h or {})}
    try:
        with urllib.request.urlopen(urllib.request.Request(u,data=data,headers=h or {},method=method),timeout=timeout) as r:b=r.read();return r.status,(json.loads(b) if b else {}),r.headers
    except urllib.error.HTTPError as e:
        b=e.read()
        try:return e.code,json.loads(b),e.headers
        except ValueError:return e.code,{'raw':b[:300].decode('utf8','replace')},e.headers
    except (OSError,http.client.HTTPException) as e:return 0,{'net':type(e).__name__},{}
dur=lambda f:float(subprocess.run(['ffprobe','-v','error','-show_entries','format=duration','-of','csv=p=0',f],check=True,capture_output=True,text=True).stdout)
def q(**k):return '?'+urllib.parse.urlencode(k)
short=lambda b:json.dumps(b,ensure_ascii=False)[:300]
def form(fields,name,data,mime):
    b='x7Kq2ReelBoundary';o=b''
    for k,v in fields.items():o+=f'--{b}\r\nContent-Disposition: form-data; name="{k}"\r\n\r\n{v}\r\n'.encode()
    return o+f'--{b}\r\nContent-Disposition: form-data; name="source"; filename="{name}"\r\nContent-Type: {mime}\r\n\r\n'.encode()+data+f'\r\n--{b}--\r\n'.encode(),{'Content-Type':'multipart/form-data; boundary='+b}
def facebook(P,v,cover):
    t,page=env('FB_PAGE_ACCESS_TOKEN'),env('FB_PAGE_ID');s,b,_=call(f'{G}/{page}/video_reels',dict(upload_phase='start',access_token=t))
    if not b.get('video_id'):raise RuntimeError('start: '+short(b))
    i=b['video_id'];s,b,_=call(f'https://rupload.facebook.com/video-upload/{V}/{i}',v,{'Authorization':'OAuth '+t,'offset':'0','file_size':str(len(v)),'Content-Type':'application/octet-stream'},timeout=600)
    if not b.get('success'):raise RuntimeError('upload: '+short(b))
    s,b,_=call(f'{G}/{page}/video_reels',dict(upload_phase='finish',video_id=i,video_state='DRAFT' if DRY else 'PUBLISHED',title=P['title'][:100],description=P['text'],is_ai_generated=True,access_token=t))
    if not b.get('success'):raise Public('finish: '+short(b))
    if DRY:return 'draft '+i
    d,h=form({'is_preferred':'true','access_token':t},'cover.jpg',cover,'image/jpeg')
    for k in range(30):
        time.sleep(10);s,b,_=call(f'{G}/{i}'+q(fields='status,permalink_url',access_token=t));x=b.get('status') or {}
        if x.get('video_status') in('ready','error') or (x.get('publishing_phase') or {}).get('status')=='complete':break
    s,c,_=call(f'{G}/{i}/thumbnails',d,h);print('facebook cover',s);l=b.get('permalink_url') or f'/reel/{i}';return l if l.startswith('http') else 'https://www.facebook.com'+l
def brisk(src,length):
    """Instagram shows reels up to 90 s to new people: a longer one runs a little faster there, the voice keeps its pitch"""
    if length<=89:return src,length
    k=min(length/88.6,1.15)                                             # never faster than that; Instagram takes longer ones too
    o=src.replace('.mp4','_ig.mp4');sh('ffmpeg','-v','error','-y','-i',src,'-filter_complex',f'[0:v]setpts=PTS/{k:.5f},fps=30[v];[0:a]atempo={k:.5f}[a]','-map','[v]','-map','[a]','-c:v','libx264','-preset','medium','-crf','19','-maxrate','14M','-bufsize','28M','-pix_fmt','yuv420p','-c:a','aac','-b:a','192k','-movflags','+faststart',o)
    return o,dur(o)
def link(i,f):
    """Instagram's direct upload refuses big files (ProcessingFailedError), a public link works: the copy waits in the reel's own release"""
    from run import gh,R
    n='instagram.mp4';o=os.path.join(os.path.dirname(f),n)
    if os.path.abspath(o)!=os.path.abspath(f):
        import shutil;shutil.copy(f,o)
    gh('release','upload',f'work-{i}','-R',R,o,'--clobber');return f'https://github.com/{R}/releases/download/work-{i}/{n}'
def instagram(P,src,length,rid):
    f,length=brisk(src,length);url=link(rid,f)
    t,ig=env('FB_PAGE_ACCESS_TOKEN'),env('IG_USER_ID');err=''
    for a in range(5):                                                  # a fresh container each time, never after publishing
        if a:print('instagram again:',err[:200]);time.sleep(30)
        s,b,_=call(f'{G}/{ig}/media',dict(media_type='REELS',video_url=url,caption=P['text'][:2200],share_to_feed=True,thumb_offset=int((length-.25)*1000),access_token=t));i=b.get('id')
        if not i:err='container: '+short(b);continue
        st=''
        for k in range(50):
            time.sleep(12);z=call(f'{G}/{i}'+q(fields='status_code,status',access_token=t))[1];st=z.get('status_code','')
            if st in('FINISHED','ERROR','EXPIRED'):break
        if st!='FINISHED':err='processing '+short(z);continue
        if DRY:return 'accepted, not published'
        s,b,_=call(f'{G}/{ig}/media_publish',dict(creation_id=i,access_token=t))
        if not b.get('id'):raise Public('publish: '+short(b))
        return call(f"{G}/{b['id']}"+q(fields='permalink',access_token=t))[1].get('permalink') or 'https://www.instagram.com/'
    raise RuntimeError(err)
def ytoken():
    s,b,_=call('https://oauth2.googleapis.com/token',urllib.parse.urlencode(dict(client_id=env('YT_CLIENT_ID'),client_secret=env('YT_CLIENT_SECRET'),refresh_token=env('YT_REFRESH_TOKEN'),grant_type='refresh_token')).encode(),{'Content-Type':'application/x-www-form-urlencoded'})
    if not b.get('access_token'):raise RuntimeError('youtube token: '+short(b))
    return b['access_token']
def youtube(P,v,cover):
    a={'Authorization':'Bearer '+ytoken()};tags=[w.lstrip('#') for w in P['text'].split() if w.startswith('#')]
    m=dict(snippet=dict(title=P['title'].replace('<','').replace('>','')[:100],description=P['text'],tags=tags,categoryId='27',defaultLanguage='hi',defaultAudioLanguage='hi'),status=dict(privacyStatus='private' if DRY else 'public',selfDeclaredMadeForKids=False,containsSyntheticMedia=True))
    if DRY:return 'key works'
    s,b,h=call('https://www.googleapis.com/upload/youtube/v3/videos?uploadType=resumable&part=snippet,status',m,{**a,'X-Upload-Content-Type':'video/mp4','X-Upload-Content-Length':str(len(v))})
    if not h.get('location'):raise RuntimeError(f'start {s}: '+short(b))
    s,b,_=call(h['location'],v,{'Content-Type':'video/mp4'},'PUT',900)
    if not b.get('id'):
        if s==0:raise Public('upload: '+short(b))
        raise RuntimeError(f'upload {s}: '+short(b))
    s,c,_=call(f"https://www.googleapis.com/upload/youtube/v3/thumbnails/set?videoId={b['id']}",cover,{**a,'Content-Type':'image/jpeg'});print('youtube cover',s);return 'https://youtube.com/shorts/'+b['id']
def keep(L):
    save('posted.json',L)
    if os.environ.get('GITHUB_ACTIONS'):
        sh('bash','-c','git config user.name reel-bot; git config user.email reel-bot@users.noreply.github.com; git add posted.json; git diff --cached --quiet || git commit -qm "posted"; for k in 1 2 3 4 5; do git pull -q --rebase && git push -q && break; sleep 5; done')
def main():
    from stock import state
    on=env('AUTO_POST').lower()=='on';today=(datetime.datetime.now(datetime.timezone.utc)+datetime.timedelta(hours=5.5)).strftime('%Y-%m-%d');L=J('posted.json',{});half=[i for i,x in L.items() if not x.get('done')]
    if not DRY and not on:print('AUTO_POST is off: nothing posted');return
    if not half and not DRY and any(x.get('date')==today for x in L.values()):print('today\'s reel is out already');return
    F=half or state()[0]
    if not F:print('no finished reel in stock');return
    i=F[0];D=f'work/post{i}';[get(i,x,D) for x in('final.mp4','cover.jpg','post.json')];P=J(D+'/post.json');v=open(D+'/final.mp4','rb').read();cover=open(D+'/cover.jpg','rb').read();length=dur(D+'/final.mp4')
    x={} if DRY else L.setdefault(i,dict(title=P['title'],date=today));print('reel',i,P['title'],f'{length:.1f} s, {len(v)/1e6:.0f} MB',flush=True);W=[]
    for k,f in (('facebook',lambda:facebook(P,v,cover)),('instagram',lambda:instagram(P,D+'/final.mp4',length,i)),('youtube',lambda:youtube(P,v,cover))):
        if str(x.get(k,'')).startswith(('http','?')):continue
        try:x[k]=f();print(k,x[k],flush=True)
        except Public as e:x[k]='? '+str(e)[:200];W.append(k);print(k,'unclear, not tried again:',e)
        except Exception as e:x[k]='failed '+type(e).__name__+' '+str(e)[:200];W.append(k);x['tries']=x.get('tries',0)+1;print(k,'failed:',str(e)[:300])
        if not DRY:keep(L)
    if not DRY:
        if all(str(x.get(k,'')).startswith(('http','?')) for k in('facebook','instagram','youtube')) or x.get('tries',0)>=6:x['done']=True
        keep(L)
    if W:raise SystemExit('trouble with '+', '.join(W))
if __name__=='__main__':main()
