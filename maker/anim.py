"""One living shot from one picture. python maker/anim.py <reel folder> name [name ...]   (env STILL=1: one test frame per shot)
<reel>/shots.json = {"end": seconds, "shots": [{"name","start","zoom":[from,to],"from":[x,y],"to":[x,y],"fx":"wind sea.60 soft land ...","people":true,"blink":seconds}]}
fx: wind (leaves), sea.NN (water from this height down; soft = half as strong, land = only far parts), roll/roll2 (ship), fire, lamp, sparks, confetti, rain, heat, shake, shake1, nodust"""
import sys,os,math,json,subprocess,cv2,numpy as np
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)));from eyes import eyes
TH=int(os.environ.get('TH','1'));cv2.setNumThreads(TH);W,H,FPS=1080,1920,30;ST=os.environ.get('STILL')
DIR=sys.argv[1];J=json.load(open(DIR+'/shots.json',encoding='utf8'));S,END=J['shots'],J['end'];os.makedirs(DIR+'/clips',exist_ok=True)
_est=None
def depth(b):
    global _est
    import torch;from PIL import Image;from transformers import pipeline;torch.set_num_threads(max(1,TH))
    _est=_est or pipeline("depth-estimation",model="depth-anything/Depth-Anything-V2-Small-hf",device=-1);s=cv2.resize(b,None,fx=700/b.shape[0],fy=700/b.shape[0],interpolation=cv2.INTER_AREA);d=np.array(_est(Image.fromarray(s[:,:,::-1]))["depth"],np.float32);a,z=np.percentile(d,2),np.percentile(d,98);return np.clip((d-a)/max(z-a,1e-3),0,1)
yy,xx=np.mgrid[0:H,0:W].astype(np.float32);hh,hw=H//4,W//4
def shot(n):
    i=[s['name'] for s in S].index(n);q=S[i];t0=q['start'];t1=S[i+1]['start'] if i+1<len(S) else END;N=round(t1*FPS)-round(t0*FPS)
    img=cv2.imread(f'{DIR}/up/{n}.png');IH,IW=img.shape[:2];(z0,z1),c0,c1,fx=q['zoom'],q['from'],q['to'],q.get('fx','');rng=np.random.default_rng(i)
    D=cv2.resize(depth(img),(IW,IH),interpolation=cv2.INTER_CUBIC);D=cv2.GaussianBlur(cv2.dilate(D,np.ones((19,19),np.uint8)),(0,0),13).astype(np.float32)
    hsv=cv2.cvtColor(img,cv2.COLOR_BGR2HSV);G=cv2.GaussianBlur(((hsv[...,0]>30)&(hsv[...,0]<88)&(hsv[...,1]>55)).astype(np.float32),(0,0),22) if 'wind' in fx else None
    warm=cv2.GaussianBlur(((hsv[...,0]<30)&(hsv[...,1]>70)&(hsv[...,2]>200)).astype(np.float32),(0,0),30) if 'fire' in fx or 'lamp' in fx else None
    sh=cv2.imread(f'{DIR}/up/{n}_shut.png') if os.path.exists(f'{DIR}/up/{n}_shut.png') else None;E_=eyes(img,sh) if sh is not None else [];cl=q.get('blink') or min(1.0,N/FPS*.45)
    def lids(q):
        if q<=0 or not E_:return img
        o=img.copy()
        for x0,x1,y0,y1 in E_:
            x0,x1,y0,y1=map(int,(x0,x1,y0,y1));h,w=y1-y0,x1-x0;gy=np.linspace(0,1,h)[:,None];gx=np.linspace(-1,1,w)[None]
            m=np.clip((.1+1.0*q-gy)/.10+.5,0,1)*np.clip(gy/.18,0,1)*np.clip((1-gy)/.14,0,1)*np.clip((1-np.abs(gx))/.16,0,1);m=(m[...,None]).astype(np.float32);o[y0:y1,x0:x1]=(img[y0:y1,x0:x1]*(1-m)+sh[y0:y1,x0:x1]*m).astype(np.uint8)
        return o
    def blink(t):
        u=t-cl
        return u/.10 if 0<=u<.10 else 1 if .10<=u<.15 else 1-(u-.15)/.14 if .15<=u<.29 else 0
    sea=float('0'+fx.split('sea')[1][:3]) if 'sea' in fx else None;AMP=36*(1 if i%2 else -1);base=IW/W;ppl=q.get('people',False);land='land' in fx;soft=.5 if 'soft' in fx else 1
    P={'dust':50,'sparks':90,'confetti':150,'rain':260,'fire':60}[k:=next((k for k in('sparks','confetti','rain','fire') if k in fx),'dust')];px,py,pz,pp=rng.random(P),rng.random(P),rng.random(P)**1.4,rng.random(P)*6.28
    cols=[(60,60,235),(40,190,250),(90,200,80),(235,140,50),(220,90,200)]
    if ST:R=[N//2]
    else:
        R=range(N);enc=subprocess.Popen(['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','bgr24','-s',f'{W}x{H}','-r','30','-i','-','-vf','unsharp=5:5:0.3,scale=out_color_matrix=bt709,format=yuv420p,setparams=color_primaries=bt709:color_trc=bt709:colorspace=bt709:range=tv','-c:v','libx264','-preset','veryfast','-crf','15','-threads',str(max(1,TH)),f'{DIR}/clips/{n}.mp4'],stdin=subprocess.PIPE)
    for f in R:
        t=f/FPS;u=f/max(1,N-1);e=.4*u+.6*u*u*(3-2*u);z=z0*(z1/z0)**e;punch=.05*math.exp(-t*9);z*=1+punch
        cx=(c0[0]+(c1[0]-c0[0])*e)*IW+2.5*math.sin(t*1.3+i);cy=(c0[1]+(c1[1]-c0[1])*e)*IH+2.2*math.sin(t*1.9+i);r=.004*math.sin(t*1.1+i)
        if 'roll2' in fx:r=.014*math.sin(t*1.7);cy+=7*math.sin(t*1.9)
        elif 'roll' in fx:r=.03*math.sin(t*1.25);cy+=16*math.sin(t*1.6)
        if 'shake1' in fx:a=22*math.exp(-abs(t-.72)*7)*(t>.69);cx+=a*math.sin(t*70);cy+=a*math.sin(t*83)
        elif 'shake' in fx:a=20*math.exp(-t*5);cx+=a*math.sin(t*70);cy+=a*math.sin(t*83)
        X=(xx-W/2)*base/z;Y=(yy-H/2)*base/z;c,s=math.cos(r),math.sin(r);X,Y=X*c-Y*s,X*s+Y*c;a,b=W/2*base/z,H/2*base/z;cx=min(max(cx,a+22),IW-a-22);cy=min(max(cy,b+8),IH-b-8);X+=cx;Y+=cy
        d=cv2.remap(D,X,Y,cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE)-.5;v=(e-.5)*2;X-=d*AMP*v;Y-=(Y-cy)*d*.05*(e if z1>z0 else 1-e)
        if ppl:q=np.clip(d*2,0,1)*np.clip((.95-Y/IH)*3,0,1);Y+=q*5*np.sin(t*2.1+X/IW*3);X+=q*3.6*np.sin(t*1.2+X/IW*2)
        if G is not None:g=cv2.remap(G,X,Y,cv2.INTER_LINEAR);X+=g*(8*np.sin(t*2+Y/190)+4*np.sin(t*3.7+X/120))
        if 'heat' in fx:q=np.clip((.55-np.abs(Y/IH-.5))*2,0,1)*np.clip(.6-(d+.5),0,1);X+=q*4*np.sin(Y/17+t*7)
        if sea is not None:
            w_=np.clip((Y/IH-sea)*9,0,1)*(np.clip(.62-(d+.5),0,1)*1.6 if land else 1);k2=soft
            X+=w_*k2*(12*np.sin(Y/58+t*2.3)+6*np.sin(X/90+t*1.7));Y+=w_*k2*(13*np.sin(X/125+t*2+Y/170)+5*np.sin(X/47-t*2.9))
        F=cv2.remap(lids(blink(t)),X,Y,cv2.INTER_CUBIC,borderMode=cv2.BORDER_REFLECT).astype(np.float32)
        if warm is not None:F*=1+cv2.remap(warm,X,Y,cv2.INTER_LINEAR)[...,None]*(.10+.16*math.sin(t*9)+.1*math.sin(t*15.7+1))
        if k=='confetti':
            for x,y,q,w in zip((px+.03*np.sin(t*2+pp))%1*W,(py+t*(.10+.16*pz))%1*H*.75,pz,pp):
                L=7+13*q;an=t*4+w;cv2.fillPoly(F,[np.int32(cv2.boxPoints(((float(x),float(y)),(L,max(2,abs(L*.6*math.sin(an)))),an*40)))],cols[int(w*10)%5],cv2.LINE_AA)
        elif k=='rain':
            L=np.zeros((H//2,W//2),np.float32)
            for x,y,q in zip(px*W/2,(py+t*(1.6+pz))%1*H/2,pz):cv2.line(L,(int(x),int(y)),(int(x-3-4*q),int(y+22+34*q)),float(.18+.25*q),1,cv2.LINE_AA)
            F+=cv2.resize(L,(W,H))[...,None]*np.array([225,205,190],np.float32)
        else:
            L=np.zeros((hh,hw),np.float32)
            if k=='dust':Xp,Yp,B=(px+.03*np.sin(t*.8+pp))%1*hw,(py-t*.03*(.4+pz))%1*hh,.4+.6*np.sin(t*2.6+pp*3)
            elif k=='fire':Xp,Yp,B=(.5+(px-.5)*.5+.03*np.sin(t*2+pp))*hw,(.82-(py+t*(.12+.2*pz))%1*.7)*hh,.5+.5*np.sin(t*5+pp*3)
            else:q=(.05+t*(.25+.6*pz))*np.exp(-t*.25);Xp,Yp,B=(.5+np.cos(pp)*q)*hw,(.42+np.sin(pp)*q*.6+.10*t*t)*hh,np.clip(1.2-t*.55,0,1)*np.ones(P)
            for x,y,q,b in zip(Xp,Yp,pz,B):
                if b>0:cv2.circle(L,(int(x),int(y)),int(q*1.8),float(b*(.75 if k=='dust' else 1)),-1,cv2.LINE_AA)
            L=cv2.resize(cv2.GaussianBlur(L,(0,0),1.1),(W,H))[...,None]*np.array([95,180,255],np.float32)*(0 if 'roll' in fx or 'nodust' in fx else .6 if k=='dust' else 1.2);F=255-(255-F)*(255-np.clip(L,0,255))/255
        if t<.07 and i:F+=(1-t/.07)*26                     # a tiny flash on every cut
        F=np.clip(F,0,255).astype(np.uint8)
        if ST:cv2.imwrite(f'{DIR}/clips/{n}.jpg',cv2.resize(F,(330,586),interpolation=cv2.INTER_AREA))
        else:enc.stdin.write(F.tobytes())
    if not ST:enc.stdin.close();enc.wait();assert enc.returncode==0
    print(n,N,'eyes',len(E_),flush=True)
for n in sys.argv[2:]:shot(n)
