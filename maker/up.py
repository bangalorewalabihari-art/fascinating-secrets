"""Sharpens the pictures on a plain CPU (Real-ESRGAN animevideov3, BSD-3). python maker/up.py <reel folder> [names]"""
import sys,os,glob,time,urllib.request,cv2,numpy as np,torch
from torch import nn
D=sys.argv[1];os.makedirs(D+'/up',exist_ok=True);M=os.path.expanduser('~/.cache/realesr-animevideov3.pth')
if not os.path.exists(M):os.makedirs(os.path.dirname(M),exist_ok=True);urllib.request.urlretrieve('https://github.com/xinntao/Real-ESRGAN/releases/download/v0.2.5.0/realesr-animevideov3.pth',M)
class Net(nn.Module):                                             # SRVGGNetCompact, 16 layers, x4
    def __init__(s):
        super().__init__();L=[nn.Conv2d(3,64,3,1,1),nn.PReLU(64)]
        for _ in range(16):L+=[nn.Conv2d(64,64,3,1,1),nn.PReLU(64)]
        s.body=nn.ModuleList(L+[nn.Conv2d(64,48,3,1,1)]);s.up=nn.PixelShuffle(4)
    def forward(s,x):
        o=x
        for l in s.body:o=l(o)
        return s.up(o)+nn.functional.interpolate(x,scale_factor=4,mode='nearest')
n=Net();n.load_state_dict(torch.load(M,map_location='cpu',weights_only=True)['params']);n.eval()
for p in [f'{D}/shots/{x}.png' for x in sys.argv[2:]] or sorted(glob.glob(D+'/shots/*.png')):
    t=time.time();im=cv2.imread(p);im=im[:int(im.shape[1]*1.75)]
    with torch.inference_mode():y=n(torch.from_numpy(im[:,:,::-1].copy()).permute(2,0,1)[None].float()/255)[0].clamp(0,1).permute(1,2,0).numpy()[:,:,::-1]*255
    a=cv2.resize(im,(1536,2688),interpolation=cv2.INTER_LANCZOS4);u=cv2.resize(y.round().astype(np.uint8),(1536,2688),interpolation=cv2.INTER_AREA);cv2.imwrite(f'{D}/up/'+os.path.basename(p),cv2.addWeighted(a,.45,u,.55,0));print(os.path.basename(p),im.shape,round(time.time()-t,1),'s',flush=True)
