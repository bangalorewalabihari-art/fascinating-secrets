"""Last step: sounds + voice + music, then pictures + captions -> <reel>/final.mp4. python maker/join.py <reel folder>"""
import sys,os
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)));from common import *
def sound(D):
    S=load(D+'/sfx.json');I=['-i',D+'/bed.wav'];F=[]
    for k,(f,t,v) in enumerate(S,1):I+=['-i',f'{ROOT}/assets/{f}.wav'];F.append(f'[{k}:a]aresample=48000,aformat=channel_layouts=stereo,volume={v},adelay={int(max(0,t)*1000)}:all=1[s{k}]')
    F.append('[0:a]aresample=48000,aformat=channel_layouts=stereo[m];[m]'+''.join(f'[s{k}]' for k in range(1,len(S)+1))+f'amix=inputs={len(S)+1}:duration=first:normalize=0,loudnorm=I=-14:TP=-1.5:LRA=11,aresample=48000,alimiter=limit=0.84:level=0[a]')
    ff(*I,'-filter_complex',';'.join(F),'-map','[a]',D+'/final.wav')
def film(D):
    open(D+'/list.txt','w').write(''.join(f"file 'clips/{s['name']}.mp4'\n" for s in load(D+'/shots.json')['shots']))
    subprocess.run(['ffmpeg','-y','-v','error','-f','concat','-i','list.txt','-i','final.wav','-vf','ass=cap.ass:fontsdir=fonts','-c:v','libx264','-preset','medium','-crf','19','-maxrate','14M','-bufsize','28M','-pix_fmt','yuv420p','-c:a','aac','-b:a','192k','-shortest','-movflags','+faststart','final.mp4'],check=True,cwd=D)
if __name__=='__main__':
    import shutil;D=sys.argv[1];sound(D);shutil.copytree(ROOT+'/fonts',D+'/fonts',dirs_exist_ok=True)
    if '--sound' not in sys.argv:film(D)
