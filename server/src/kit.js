// 2 Jan 2027 (Mak): the Share kit — opportunities are shared BY HAND on Facebook, Telegram, TikTok (page: docs/kit/, editors only).
// Here: 1. /s/opp-… — a link of its own for each opportunity, with its picture; 2. how many people came from which channel; 3. what was posted already.
// Counting keeps only numbers (opportunity, channel, day): no person, no address, no cookie.
import { deskOver } from "./desk.js";
export const CHANNELS = ["fb", "gr", "tg", "tt", "pt"];      // Facebook Page · Facebook groups · Telegram · TikTok · a partner's page
const ID = /^opp-[a-z0-9-]{3,56}$/, DESIGN = 1;
const today = () => new Date(Date.now() + 7 * 3600e3).toISOString().slice(0, 10);      // the day in Cambodia
const KM = (s) => String(s).replace(/\d/g, (d) => "០១២៣៤៥៦៧៨៩"[d]);
const MON = ["មករា", "កុម្ភៈ", "មីនា", "មេសា", "ឧសភា", "មិថុនា", "កក្កដា", "សីហា", "កញ្ញា", "តុលា", "វិច្ឆិកា", "ធ្នូ"];

// one opportunity as READERS see it now (file + what people wrote at the Desk); null = waits, hidden, closed or unknown
export async function kitItem(env, site, id, siteJSON) {
  if (!ID.test(id)) return null;
  const [file, mark, over] = await Promise.all([siteJSON(env.KIT_SITE || site, "opportunities.json"),
    env.DB.prepare("SELECT m.state, m.sum_km, t.title_km FROM pub_marks m LEFT JOIN pub_titles t ON t.pub = m.pub WHERE m.pub = ?").bind(id).first(), deskOver(env, false)]);
  const base = ((file && file.items) || []).find((x) => x.id === id), d = over.find((x) => x.id === id);
  if (!base && !(d && d.own)) return null;
  const p = { ...base, ...(d ? d.data : {}) }, st = mark ? mark.state : "draft";
  if (!(st === "ok" || (p.public && st !== "hide")) || (p.closes && Date.parse(p.closes) <= Date.now())) return null;
  return { ...p, id, title_km: (mark && mark.title_km) || p.title_km, sum_km: (mark && mark.sum_km) || p.sum_km };
}
export function kitWords(p) {
  const d = p.closes ? new Date(Date.parse(p.closes) + 7 * 3600e3).toISOString().slice(0, 10).split("-") : null;      // the day in Cambodia, not the organisation's day
  return { title: `${p.title_km} · ${p.org}`, desc: [d && `ផុតកំណត់៖ ថ្ងៃទី${KM(+d[2])} ខែ${MON[d[1] - 1]} ឆ្នាំ${KM(d[0])}`, p.amount_km, p.who_km].filter(Boolean).join(" · ") };
}
export async function kitPicture(env, id) { return (await env.DB.prepare("SELECT v FROM kit_cards WHERE id = ?").bind(id).first())?.v || 0; }
// a person (never a preview robot) opened a shared link
export const kitCount = (env, id, ch) => env.DB.prepare("INSERT INTO kit_hits (id, ch, day, n) VALUES (?, ?, ?, 1) ON CONFLICT(id, ch, day) DO UPDATE SET n = n + 1").bind(id, CHANNELS.includes(ch) ? ch : "other", today()).run();

export async function serveKitCard(req, env, id) {
  const o = ID.test(id) && env.MEDIA ? await env.MEDIA.get(`kit/${id}.jpg`) : null;
  if (!o) return new Response("not found", { status: 404 });
  return new Response(req.method === "HEAD" ? null : o.body, { headers: { "Content-Type": "image/jpeg", "Content-Length": String(o.size), "Cache-Control": "public, max-age=86400", "X-Content-Type-Options": "nosniff" } });
}

// editors only (checked by the caller)
export async function kitRoute(req, env, me, m, p, { json, fail, item }) {
  if (m === "GET" && p === "/api/kit") {
    const since = new Date(Date.now() + 7 * 3600e3 - 6 * 864e5).toISOString().slice(0, 10);
    const [h, q, c] = await env.DB.batch([
      env.DB.prepare("SELECT id, ch, SUM(n) AS n, SUM(CASE WHEN day >= ? THEN n ELSE 0 END) AS week FROM kit_hits GROUP BY id, ch").bind(since),
      env.DB.prepare("SELECT id, ch, at FROM kit_posts"), env.DB.prepare("SELECT id, v, sig FROM kit_cards")]);
    return json({ hits: h.results, posts: q.results, cards: c.results, design: DESIGN }, 200, { "Cache-Control": "no-store" });
  }
  const mm = p.match(/^\/api\/kit\/(opp-[a-z0-9-]{3,56}|opps)\/(posted|card)$/);
  if (!mm || m !== "POST") throw fail("not found", 404);
  const [, id, what] = mm;
  if (what === "posted") {
    const b = await req.json().catch(() => ({}));
    if (!CHANNELS.includes(b.ch)) throw fail("unknown channel");
    if (b.on) await env.DB.prepare("INSERT INTO kit_posts (id, ch, at, by_user) VALUES (?, ?, ?, ?) ON CONFLICT(id, ch) DO UPDATE SET at = excluded.at, by_user = excluded.by_user").bind(id, b.ch, Math.floor(Date.now() / 1000), me.id).run();
    else await env.DB.prepare("DELETE FROM kit_posts WHERE id = ? AND ch = ?").bind(id, b.ch).run();
    return json({ ok: true });
  }
  // the preview picture, drawn by the editor's browser from the facts on the page (it has the Khmer letters)
  if (!env.MEDIA) throw fail("storage is not ready", 503);
  if (!(await item(id))) throw fail("only an opportunity that readers can see", 409);
  const buf = new Uint8Array(await req.arrayBuffer());
  if (buf.length < 2000 || buf.length > 700000 || buf[0] !== 0xff || buf[1] !== 0xd8 || buf[2] !== 0xff) throw fail("the picture must be a JPEG of 2–700 kB");
  await env.MEDIA.put(`kit/${id}.jpg`, buf, { httpMetadata: { contentType: "image/jpeg" } });
  const v = Math.floor(Date.now() / 1000), sig = String(new URL(req.url).searchParams.get("sig") || "").slice(0, 40);
  await env.DB.prepare("INSERT INTO kit_cards (id, v, sig) VALUES (?, ?, ?) ON CONFLICT(id) DO UPDATE SET v = excluded.v, sig = excluded.sig").bind(id, v, sig).run();
  return json({ ok: true, v });
}
