// Clock of Fascinating Secrets. GitHub's own schedule starts late or not at all, so this 5-minute Cloudflare cron starts the jobs:
// post 20:00 IST with reserves 20:40, 21:30 and 22:30 (post.py posts at most one reel a day and obeys AUTO_POST), tick every 3 hours.
const REPO = 'bangalorewalabihari-art/fascinating-secrets';
const POST = ['20:00', '20:40', '21:30', '22:30'], TICK = ['00:30', '03:30', '06:30', '09:30', '12:30', '15:30', '18:30', '21:45'];
export function due(ms) {
  const d = new Date(ms + 330 * 60000), m = d.getUTCHours() * 60 + d.getUTCMinutes();
  const hit = L => L.some(t => { const [h, n] = t.split(':').map(Number), x = m - h * 60 - n; return x >= 0 && x < 5; });
  return [hit(POST) && 'post.yml', hit(TICK) && 'tick.yml'].filter(Boolean);
}
async function start(env, wf) {
  for (let a = 0; a < 3; a++) {
    const r = await fetch(`https://api.github.com/repos/${REPO}/actions/workflows/${wf}/dispatches`, { method: 'POST', body: JSON.stringify({ ref: 'main' }),
      headers: { authorization: `Bearer ${env.GH_DISPATCH_TOKEN}`, accept: 'application/vnd.github+json', 'user-agent': 'fs-timer' } }).catch(() => ({ ok: false, status: 0 }));
    console.log(wf, r.status); if (r.ok) return; await new Promise(x => setTimeout(x, 4000));
  }
}
export default {
  async scheduled(e, env, ctx) { if (env.GH_DISPATCH_TOKEN) for (const wf of due(e.scheduledTime)) ctx.waitUntil(start(env, wf)); },
  async fetch() { return new Response('ok'); },
};
