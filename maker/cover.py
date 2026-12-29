"""The thumbnail: big bright face + the question in huge letters. python maker/cover.py <reel folder>
plan.json "cover": {"pic":"prompt","small":"","big":"one word","end":"","strip":["","number",""]}"""
import sys,os
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)));from common import *
def main(D):
    from playwright.sync_api import sync_playwright
    P=load(D+'/plan.json');C=dict(P['cover'],color=P['color']);u=lambda p:'file:///'+os.path.abspath(p).replace('\\','/').lstrip('/')
    with sync_playwright() as p:
        b=p.chromium.launch(channel='chrome',args=['--allow-file-access-from-files']);g=b.new_page(viewport={'width':1080,'height':1920});g.goto(u(ROOT+'/maker/cover.html'))
        g.evaluate('([c,i])=>go(c,i)',[C,u(D+'/shots/cover.jpg')]);g.wait_for_timeout(300);g.screenshot(path=D+'/cover.jpg',type='jpeg',quality=93);b.close()
if __name__=='__main__':main(sys.argv[1])
