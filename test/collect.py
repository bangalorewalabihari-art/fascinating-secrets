"""Fetches the finished clips of test/live/clips.json from the cloud store into work/raw. Asks for missing ones to be made
when no clip run is going. Writes ready=1 when everything is there. FILL=1: still pictures stand in for missing clips."""
import json, os, subprocess, zipfile, time
R = os.environ['GITHUB_REPOSITORY']; O = 'work/raw'; os.makedirs(O, exist_ok=True)
gh = lambda *a: subprocess.run(['gh', *a], capture_output=True, check=True).stdout
api = lambda u: json.loads(gh('api', f'repos/{R}/actions/{u}'))
need = list(json.load(open('test/live/clips.json'))); miss = []
for n in need:
    for a in (f'{n}_704', f'{n}_hd2', n, f'{n}_576', f'{n}_mid'):
        f = [x for x in api(f'artifacts?name={a}&per_page=20')['artifacts'] if not x['expired']]
        if not f: continue
        z = f'{O}/{a}.zip'; open(z, 'wb').write(gh('api', f"repos/{R}/actions/artifacts/{f[0]['id']}/zip"))
        with zipfile.ZipFile(z) as q: open(f'{O}/{n}.mp4', 'wb').write(q.read([i for i in q.namelist() if i.endswith('.mp4')][0]))
        print(n, '<-', a); break
    else: miss.append(n)
print('missing:', *miss)
fill = os.environ.get('FILL') == '1'
if miss and fill:
    for n in miss: subprocess.run(['ffmpeg', '-v', 'error', '-y', '-loop', '1', '-r', '24', '-t', '3', '-i', f'test/live/{n}.jpg', '-vf', 'scale=704:1280', '-pix_fmt', 'yuv420p', f'{O}/{n}.mp4'], check=True)
elif miss:
    runs = api('workflows/live.yml/runs?per_page=30')['workflow_runs']; day = time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime(time.time() - 86400))
    busy = [r['id'] for r in runs if r['status'] != 'completed']; made = [r for r in runs if r['created_at'] > day]
    if busy: print('still being made:', busy)
    elif len(made) >= 12: raise SystemExit('12 clip runs in one day and still missing: look at the logs')
    else: gh('workflow', 'run', 'live.yml', '-f', 'names=' + ' '.join(miss)); print('asked for them again')
open(os.environ['GITHUB_OUTPUT'], 'a').write(f'ready={int(not miss or fill)}\n')
