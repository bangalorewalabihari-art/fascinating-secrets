"""On the laptop: puts the text of the clipboard into .env under a name, never prints it. python maker/keep.py NAME <regex the value must match>"""
import os,re,subprocess,sys
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)));from common import ROOT
n,rx=sys.argv[1:3];v=subprocess.run(['powershell','-NoProfile','-Command','Get-Clipboard -Raw'],capture_output=True,text=True).stdout.strip()
if not re.fullmatch(rx,v):sys.exit(f'the clipboard does not hold {n} ({len(v)} characters)')
p=ROOT+'/.env';t=open(p,encoding='utf-8-sig').read();t=re.sub(rf'(?m)^{n}=.*\n?','',t).rstrip()+f'\n{n}={v}\n';open(p,'w',encoding='utf8',newline='\n').write(t)
subprocess.run(['powershell','-NoProfile','-Command',"Set-Clipboard -Value ' '"]);print(n,'kept,',len(v),'characters')
