"""Motion graphics drawn by code: number with gold bars (count), two amounts (bars), ship on a map (route).
render(spec,seconds,out,under=clip): out.mp4, laid over the moving clip when one is given. spec: {"type":..,"c":colour,...}, see mg.html."""
import sys,os,json,subprocess,shutil,tempfile
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)));from common import *
from concurrent.futures import ThreadPoolExecutor
FPS=30
def land(a,cut=1.2):
    """the coast lines (Natural Earth, public domain) inside the map window"""
    O=[]
    for f in json.load(open(f'{ROOT}/maker/land.json')):
        if max(p[0] for p in f)>a['lon0']-8 and min(p[0] for p in f)<a['lon1']+8 and max(p[1] for p in f)>a['lat0']-8 and min(p[1] for p in f)<a['lat1']+8:O.append(f)
    return O
def earth(a,d):
    """the map window cut from the relief picture of the earth (Natural Earth, public domain)"""
    from PIL import Image,ImageEnhance
    im=Image.open(f'{ROOT}/maker/earth.jpg');k=im.width/360;b=[max(-180,a['lon0']-25),max(-88,a['lat0']-40),min(180,a['lon1']+25),min(88,a['lat1']+38)]
    c=im.crop([int(v) for v in ((b[0]+180)*k,(90-b[3])*k,(b[2]+180)*k,(90-b[1])*k)]);c=c.resize((c.width*8//5,c.height*8//5),Image.LANCZOS);ImageEnhance.Contrast(ImageEnhance.Color(c).enhance(1.45)).enhance(1.12).save(d+'/e.jpg',quality=90)
    return dict(box=b,img='file:///'+(d+'/e.jpg').replace('\\','/').lstrip('/'))
def frames(spec,dur,d,part,parts):
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        b=p.chromium.launch(channel='chrome',args=['--allow-file-access-from-files']);g=b.new_page(viewport={'width':1080,'height':1920});g.goto('file:///'+os.path.abspath(f'{ROOT}/maker/mg.html').replace('\\','/').lstrip('/'));g.evaluate('([t,d,a])=>go(t,d,a)',[spec['type'],dur,spec])
        n=round(dur*FPS);full=spec['type']=='route'
        for i in range(n*part//parts,n*(part+1)//parts):g.evaluate('t=>at(t)',i/FPS);g.screenshot(path=f'{d}/{i:04d}.'+('jpg' if full else 'png'),**(dict(type='jpeg',quality=95) if full else dict(omit_background=True)))
        b.close()
def render(spec,dur,out,under=None,start=0,parts=3):
    d=tempfile.mkdtemp()
    if spec['type']=='route':spec=dict(spec,land=land(spec),**earth(spec,d))
    s=os.path.join(d,'s.json');json.dump(spec,open(s,'w'))
    P=[subprocess.Popen([sys.executable,os.path.abspath(__file__),s,str(dur),d,str(i),str(parts)]) for i in range(parts)]
    if any([p.wait() for p in P]):raise RuntimeError('motion graphic failed')
    x='jpg' if spec['type']=='route' else 'png';q=['-framerate',str(FPS),'-i',f'{d}/%04d.{x}']
    a=['ffmpeg','-v','error','-y']+(['-ss',str(start),'-i',under]+q+['-filter_complex',f'[0]fps={FPS},scale=1080:1920:flags=lanczos,setsar=1[a];[a][1]overlay=shortest=1'] if under else q)
    subprocess.run(a+['-t',str(dur),'-an','-c:v','libx264','-crf','15','-preset','fast','-pix_fmt','yuv420p',out],check=True);shutil.rmtree(d)
if __name__=='__main__':frames(json.load(open(sys.argv[1])),float(sys.argv[2]),sys.argv[3],int(sys.argv[4]),int(sys.argv[5]))
