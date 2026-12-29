"""One time on the laptop: connects the YouTube channel. Prints Google's consent address; the key goes straight into .env, it is never printed."""
import http.server,json,os,re,secrets,sys,urllib.parse as U,urllib.request as R
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)));from common import *
BACK='http://127.0.0.1:8765';STATE=secrets.token_urlsafe(16)
def main():
    I,S=env('YT_CLIENT_ID'),env('YT_CLIENT_SECRET')
    if not I or not S:sys.exit('YT_CLIENT_ID / YT_CLIENT_SECRET missing in .env')
    done=[]
    class H(http.server.BaseHTTPRequestHandler):
        def log_message(s,*a):pass
        def do_GET(s):
            q=dict(U.parse_qsl(U.urlparse(s.path).query));t='waiting'
            if q.get('code') and q.get('state')==STATE:
                try:
                    j=json.load(R.urlopen(R.Request('https://oauth2.googleapis.com/token',U.urlencode(dict(code=q['code'],client_id=I,client_secret=S,redirect_uri=BACK,grant_type='authorization_code')).encode())))
                    c=json.load(R.urlopen(R.Request('https://www.googleapis.com/youtube/v3/channels?part=snippet&mine=true',headers={'Authorization':'Bearer '+j['access_token']})))
                    c=[(x['id'],x['snippet']['title']) for x in c.get('items',[])];p=os.path.join(ROOT,'.env');x=open(p,encoding='utf-8-sig').read()
                    x=re.sub(r'(?m)^YT_REFRESH_TOKEN=.*\n?','',x).rstrip()+'\nYT_REFRESH_TOKEN='+j['refresh_token']+'\n';open(p,'w',encoding='utf8',newline='\n').write(x);t='Connected: '+str(c);done.append(1)
                except Exception as e:t='Failed: '+type(e).__name__;done.append(0)
                print(t,flush=True)
            elif q.get('error'):t='Refused: '+q['error'];print(t,flush=True);done.append(0)
            s.send_response(200);s.send_header('Content-Type','text/html; charset=utf-8');s.end_headers();s.wfile.write(f'<h2>{t}</h2>'.encode())
    print('https://accounts.google.com/o/oauth2/v2/auth?'+U.urlencode(dict(client_id=I,redirect_uri=BACK,response_type='code',access_type='offline',prompt='consent select_account',state=STATE,scope='https://www.googleapis.com/auth/youtube.upload https://www.googleapis.com/auth/youtube.readonly')),flush=True)
    w=http.server.HTTPServer(('127.0.0.1',8765),H)
    while not done:w.handle_request()
main()
