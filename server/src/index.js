// Khmer-Asian News post server: reader accounts (Telegram sign-in), posts and ផុស, moderation.
// Runs free on Cloudflare Workers + D1. Settings (wrangler.toml [vars] and secrets):
//   TELEGRAM_BOT_TOKEN (secret)  token of the sign-in bot (BotFather)
//   EDITOR_TG_IDS                Telegram user ids of editors, comma separated
//   ALLOWED_ORIGINS              sites allowed to call this server, comma separated
//   TRUST_AFTER                  approved posts before a member's posts go public at once (default 3)

const DAY = 86400;
const SESSION_DAYS = 60;
const SIGN_FRESH = 15 * 60;
const MAX_TEXT = 1000;
const POSTS_PER_DAY = 10;
const REPORTS_TO_HIDE = 3;
const TOPICS = ["economy", "invest", "travel", "useful", "people", "sport"];   // sport: readers' posts only (6 Dec)
// + topics members add (16 Dec): "x<id>" from topics_custom, while not hidden
async function topicOk(env, t) {
  if (!t) return false;
  if (TOPICS.includes(t)) return true;
  const m = /^x(\d{1,9})$/.exec(String(t));
  return !!(m && await env.DB.prepare("SELECT 1 FROM topics_custom WHERE id = ? AND hidden = 0").bind(+m[1]).first());
}
const BUILTIN_TOPIC_NAMES = ["សេដ្ឋកិច្ច", "economy", "វិនិយោគ និងពាណិជ្ជកម្ម", "invest & trade", "ទេសចរណ៍", "travel sea", "travel",
  "ការងារ និងព័ត៌មានមានប្រយោជន៍", "working abroad & useful", "មនុស្ស និងវប្បធម៌", "people & culture", "កីឡា", "sport"];
async function listTopics(env) {
  const { results } = await env.DB.prepare(`SELECT t.id, t.name, nm.name_km, nm.name_en, (SELECT COUNT(*) FROM posts p WHERE p.topic = 'x' || t.id AND p.status = 'public') AS n
      FROM topics_custom t LEFT JOIN topic_names nm ON nm.topic_id = t.id WHERE t.hidden = 0 ORDER BY n DESC, t.id ASC LIMIT 100`).all();
  // 20 Dec (Mak: «ព័ត៌មានតាមប្រធានបទ» showed too few until each topic was opened): public readers' posts per topic, every
  // topic (built-in too), counted by the feed's own rules (public, writer not banned, Page live) — not only the loaded 50
  const c = await env.DB.prepare(`SELECT p.topic, COUNT(*) AS n FROM posts p JOIN users u ON u.id = p.user_id
      LEFT JOIN post_pages pp ON pp.post_id = p.id LEFT JOIN pages pg ON pg.id = pp.page_id
      WHERE p.status = 'public' AND u.banned = 0 AND ${PAGE_OK} GROUP BY p.topic`).all();
  return json({ topics: results.map((r) => ({ id: "x" + r.id, name: r.name, ...topicNames(r), posts: r.n })),
    counts: Object.fromEntries(c.results.filter((r) => r.topic).map((r) => [r.topic, r.n])) }, 200, { "Cache-Control": "max-age=30" });
}
// 20 Dec (Mak: member topics "translated from Khmer to English and vice versa automatically"): until a translation
// exists, both languages show the name as the member wrote it
const KHMER_RX = /[\u1780-\u17FF]/;
const topicNames = (r) => ({ name_km: r.name_km || r.name, name_en: r.name_en || r.name });
async function translateTopic(env, id, name, force = false) {
  if (!env.GEMINI_API_KEY) return null;
  const had = await env.DB.prepare("SELECT by FROM topic_names WHERE topic_id = ?").bind(id).first();
  if (had && (had.by === "editor" || !force)) return null;          // the editor's names are never overwritten
  const km = KHMER_RX.test(name);
  const prompt = `You name news topics for a Khmer-English news site in Cambodia. Translate this topic name ${km ? "from Khmer into English" : "into Khmer"}.
Keep it short (1–4 words) like a section name, plain everyday ${km ? "English, Title Case" : "Khmer"}, same meaning, no quotes, no explanation.
Topic name: ${name}
Answer as JSON: {"name": "<the translation>"}`;
  const models = [env.GEMINI_MODEL || "gemini-3.6-flash", "gemini-2.5-flash"];
  for (const model of models) {
    try {
      const gen = { temperature: 0.1, responseMimeType: "application/json",
        thinkingConfig: model.startsWith("gemini-3") ? { thinkingLevel: "low" } : { thinkingBudget: 0 } };
      const r = await fetch(`${env.GEMINI_BASE || "https://generativelanguage.googleapis.com"}/v1beta/models/${model}:generateContent`, { method: "POST",
        headers: { "Content-Type": "application/json", "x-goog-api-key": env.GEMINI_API_KEY },
        body: JSON.stringify({ contents: [{ parts: [{ text: prompt }] }], generationConfig: gen }) });
      if (!r.ok) continue;
      const d = await r.json();
      const txt = d?.candidates?.[0]?.content?.parts?.map((x) => x.text || "").join("") || "";
      let out = String(JSON.parse(txt).name || "").replace(/^#+/, "").replace(/\s+/g, " ").trim();
      if ([...out].length < 2 || [...out].length > 40 || /[<>@]|https?:/.test(out) || KHMER_RX.test(out) === km) continue;
      const [nkm, nen] = km ? [name, out] : [out, name];
      await env.DB.prepare(`INSERT INTO topic_names (topic_id, name_km, name_en, by, updated) VALUES (?, ?, ?, 'ai', ?)
        ON CONFLICT(topic_id) DO UPDATE SET name_km = excluded.name_km, name_en = excluded.name_en, by = 'ai', updated = excluded.updated
        WHERE topic_names.by = 'ai'`).bind(id, nkm, nen, now()).run();
      return { name_km: nkm, name_en: nen };
    } catch (e) { console.log("topic translation", model, e); }
  }
  return null;
}
// hourly: topics that have no translation yet (created while Gemini was busy, or before 20 Dec)
async function translateMissing(env) {
  if (!env.GEMINI_API_KEY) return;
  const { results } = await env.DB.prepare(`SELECT t.id, t.name FROM topics_custom t LEFT JOIN topic_names nm ON nm.topic_id = t.id
      WHERE nm.topic_id IS NULL AND t.hidden = 0 ORDER BY t.id LIMIT 10`).all();
  for (const r of results) await translateTopic(env, r.id, r.name);
}
async function addTopic(req, env, me, ctx) {
  const b = await req.json().catch(() => ({}));
  const name = String(b.name || "").replace(/^#+/, "").replace(/\s+/g, " ").trim();
  const len = [...name].length;
  if (len < 2 || len > 30) throw fail("a topic name needs 2–30 letters");
  const low = name.toLowerCase();
  if (/https?:|www\.|\d{6,}|[<>@]/.test(low)) throw fail("a topic name cannot have links, numbers or @");
  if (anyWord(low, RED_WORDS) || anyWord(low, POLITICAL) || anyWord(low, YELLOW_WORDS)) throw fail("this topic name is not allowed", 400);
  if (BUILTIN_TOPIC_NAMES.includes(low)) throw fail("this topic already exists — pick it from the list", 409);
  const db = env.DB;
  const had = await db.prepare("SELECT id, name, hidden FROM topics_custom WHERE name_low = ?").bind(low).first();
  if (had) {
    if (had.hidden) throw fail("this topic is not available", 410);
    const nm = await db.prepare("SELECT name_km, name_en FROM topic_names WHERE topic_id = ?").bind(had.id).first();
    return json({ topic: { id: "x" + had.id, name: had.name, ...topicNames({ ...(nm || {}), name: had.name }) }, existed: true });
  }
  if (!isEditor(me, env)) {
    const d = await db.prepare("SELECT COUNT(*) AS n FROM topics_custom WHERE creator = ? AND created > ?").bind(me.id, now() - DAY).first();
    if (d.n >= 2) throw fail("limit: 2 new topics a day", 429);
  }
  const r = await db.prepare("INSERT INTO topics_custom (name, name_low, creator, created) VALUES (?, ?, ?, ?)").bind(name, low, me.id, now()).run();
  const tid = r.meta.last_row_id;
  if (ctx && env.GEMINI_API_KEY) ctx.waitUntil(translateTopic(env, tid, name).catch(() => {}));   // the other language, in the background
  return json({ topic: { id: "x" + tid, name, name_km: name, name_en: name } }, 201);
}
// Editors only (17 Dec, Mak: a Moderation button to hide or rename member topics). Mak's 2 accounts are the editors.
async function modTopicList(env) {
  const { results } = await env.DB.prepare(`SELECT t.id, t.name, t.hidden, t.created, t.creator, u.name AS by_name, u.username AS by_username,
      nm.name_km, nm.name_en, nm.by AS names_by,
      (SELECT COUNT(*) FROM posts p WHERE p.topic = 'x' || t.id AND p.status = 'public') AS n
      FROM topics_custom t LEFT JOIN users u ON u.id = t.creator LEFT JOIN topic_names nm ON nm.topic_id = t.id
      ORDER BY t.hidden ASC, n DESC, t.id DESC LIMIT 500`).all();
  return json({ topics: results.map((r) => ({ id: "x" + r.id, name: r.name, ...topicNames(r), names_by: r.names_by || null, hidden: !!r.hidden, created: r.created, posts: r.n,
    by: r.creator ? { id: r.creator, name: r.by_name || "", username: r.by_username || null } : null })) });
}
async function modTopic(req, env, id, ctx) {
  const b = await req.json().catch(() => ({}));
  const db = env.DB;
  if (!(await db.prepare("SELECT 1 FROM topics_custom WHERE id = ?").bind(id).first())) throw fail("not found", 404);
  if (b.action === "hide" || b.action === "show") await db.prepare("UPDATE topics_custom SET hidden = ? WHERE id = ?").bind(b.action === "hide" ? 1 : 0, id).run();
  else if (b.action === "rename") {
    const name = String(b.name || "").replace(/^#+/, "").replace(/\s+/g, " ").trim(), low = name.toLowerCase();
    if ([...name].length < 2 || [...name].length > 30) throw fail("a topic name needs 2–30 letters");
    if (/https?:|www\.|\d{6,}|[<>@]/.test(low)) throw fail("a topic name cannot have links, numbers or @");
    if (BUILTIN_TOPIC_NAMES.includes(low)) throw fail("this name is a built-in topic", 409);
    const same = await db.prepare("SELECT id FROM topics_custom WHERE name_low = ? AND id != ?").bind(low, id).first();
    if (same) throw fail("another topic already has this name", 409);
    await db.prepare("UPDATE topics_custom SET name = ?, name_low = ? WHERE id = ?").bind(name, low, id).run();
    await db.prepare("DELETE FROM topic_names WHERE topic_id = ? AND by = 'ai'").bind(id).run();   // translate the new name
    await translateTopic(env, id, name).catch(() => {});
  } else if (b.action === "names") {          // 20 Dec: the editor writes the Khmer and English names (they win over AI)
    const clean = (v) => String(v || "").replace(/^#+/, "").replace(/\s+/g, " ").trim();
    const km = clean(b.name_km), en = clean(b.name_en);
    for (const v of [km, en]) {
      if ([...v].length < 2 || [...v].length > 40) throw fail("each name needs 2–40 letters");
      if (/https?:|www\.|[<>@]/.test(v.toLowerCase())) throw fail("a topic name cannot have links or @");
    }
    await db.prepare(`INSERT INTO topic_names (topic_id, name_km, name_en, by, updated) VALUES (?, ?, ?, 'editor', ?)
      ON CONFLICT(topic_id) DO UPDATE SET name_km = excluded.name_km, name_en = excluded.name_en, by = 'editor', updated = excluded.updated`).bind(id, km, en, now()).run();
  } else if (b.action === "retranslate") {    // back to the automatic translation
    await db.prepare("DELETE FROM topic_names WHERE topic_id = ?").bind(id).run();
    const t = await db.prepare("SELECT name FROM topics_custom WHERE id = ?").bind(id).first();
    await translateTopic(env, id, t.name).catch(() => {});
  } else throw fail("unknown action");
  return modTopicList(env);
}

// Held for review even from trusted members (same spirit as the comment rules on the site).
const POLITICAL = ["គណបក្ស", "បក្សប្រឆាំង", "បោះឆ្នោត", "បេក្ខជន", "បាតុកម្ម", "យុទ្ធនាការឃោសនា",
  "cpp", "candlelight party", "opposition party", "election", "elections", "election candidate", "party candidate", "protest", "protests",
  "ruling party", "political party"];   // 20 Dec (audit #9): not "candidate" (a job) nor "candlelight" (a dinner) alone
const PHONE = /(?:\+?855|\b0)[\s.-]?\d{2}[\s.-]?\d{3}[\s.-]?\d{3,4}\b|\b\d{3}[\s.-]?\d{3}[\s.-]?\d{3,4}\b/;
const URL_IN_TEXT = /https?:\/\/|www\.|t\.me\/|\b[a-z0-9-]+\.(?:com|net|org|kh|me|ly|io|xyz)\b/i;

// ---------- Page traffic light (Mak, 12 Dec) ----------
// RED = clearly against the community rules → frozen at once for the editor. YELLOW = needs a second look → waits for
// another owner/admin of the same Page (or the editor when one person runs the Page). Everything else is GREEN → live.
// Free word rules for now (no AI cost); edit these lists to tune them.
import { WEB_DAY, WEB_FRESH, askWeb, webNothing, webRange, webRules, webTidy, webUsed } from "./askweb.js";
import { askServices } from "./askservices.js";
import { ASK_OFFICE, ASK_WHERE, askFacts, askPlace, askPlaceNamePrompt, askPlaceNames, askOsm, askOsmFact } from "./askplaces.js";
import { ASK_PERSON, askNamePrompt, askNames, askKnownPeople, askSamePerson, askPeople, askPersonPrompt } from "./askpeople.js";
import { askCare } from "./askhealth.js";
import { askForecast, askHotline, oneCite, tidyKhmer, keepChecked } from "./askfocus.js";
import { aboutChunk, isAbout, isTemple, templeChunk, khmerLetters, ABOUT_RULES } from "./askabout.js";
import { srcText, FORMAT, ASK_TOPICS, ASK_OFFICIAL, ASK_MAKE, askIsSmall, ASK_NEWS, askCore, askTopicsOf, askPick, askPrompt, askCites } from "./asklib.js";
import { linkCard, safeUrl } from "./linkcard.js";
import { kitCount, kitItem, kitPicture, kitRoute, kitWords, serveKitCard } from "./kit.js";
import { deskRoute, deskOver, deskBefore } from "./desk.js";      // 31 Dec: the Desk (content kept by people)
export const RED_WORDS = [
  // gambling and betting (never on the site)
  "casino", "betting", "sportsbook", "slot game", "online slot", "baccarat", "ភ្នាល់", "កាស៊ីណូ", "ល្បែងស៊ីសង", "បាការ៉ា",
  // scam promises
  "guaranteed profit", "double your money", "100% profit", "risk-free investment", "ចំណេញធានា", "ចំណេញ ១០០%", "លុយកើនទ្វេដង",
  // adult content
  "porn", "xxx", "sex video", "nude", "អាសអាភាស", "វីដេអូសិច",
  // threats and hate
  "i will kill", "kill them all", "សម្លាប់ចោល",
];
const YELLOW_WORDS = [
  // money transfers and accounts
  "transfer money", "send money", "account number", "aba pay", "aba:", "acleda:", "wing money", "ផ្ទេរប្រាក់", "ផ្ញើលុយ", "លេខគណនី",
  // drugs, weapons, crime
  "drug", "meth", "yaba", "weapon", "gun", "ថ្នាំញៀន", "គ្រឿងញៀន", "អាវុធ", "កាំភ្លើង",
];
// 16 Dec (audit): WHOLE words for English ("gun" not in "begun", "meth" not in "method"); Khmer has no spaces → as written
const wordHit = (t, w) => /[\u1780-\u17FF]/.test(w) ? t.includes(w)
  : new RegExp("(?<![a-z0-9])" + w.replace(/[.*+?^${}()|[\]\\]/g, "\\$&") + "(?![a-z0-9])").test(t);
const anyWord = (t, list) => list.find((w) => wordHit(t, w));
const host = (u) => { try { return new URL(u).hostname.replace(/^(www|m|mobile|web)\./, ""); } catch { return ""; } };
export function pageLight(post, page) {
  const t = (post.text || "").toLowerCase();
  const red = anyWord(t, RED_WORDS);
  if (red) return { light: "red", why: `red: "${red}"` };
  if (anyWord(t, POLITICAL)) return { light: "yellow", why: "political words" };   // 20 Dec: whole words ("selection", "Protestant" are fine)
  const y = anyWord(t, YELLOW_WORDS);
  if (y) return { light: "yellow", why: `"${y}"` };
  if (PHONE.test(post.text || "")) return { light: "yellow", why: "phone number" };
  // links: the Page's own website and shared posts from social networks are fine; other websites get a second look
  const own = host(page.site);
  const other = (u) => { const h = host(u); return h && h !== own && !h.endsWith("." + own); };
  if (post.link && post.platform === "web" && other(post.link)) return { light: "yellow", why: "link to another website" };
  const inText = (post.text || "").match(/https?:\/\/\S+/g) || [];
  if (inText.some((u) => other(u) && !platformOf(u)?.match(/^(telegram|youtube|tiktok|facebook|instagram|bluesky|x|threads|linkedin|whatsapp)$/))) return { light: "yellow", why: "link to another website" };
  return { light: "green", why: null };
}
async function pageTeam(env, pageId) {
  const pg = await env.DB.prepare("SELECT owner FROM pages WHERE id = ?").bind(pageId).first();
  const a = await env.DB.prepare("SELECT COUNT(*) AS n FROM page_admins WHERE page_id = ?").bind(pageId).first();
  return (pg && pg.owner ? 1 : 0) + a.n;
}
// held_why for a Page post: "page check: …" (another admin of the Page decides), "yellow: …" (the editor, when one
// person runs the Page) or "red: …" (the editor)
async function pageHold(env, post, page) {
  const l = pageLight(post, page);
  if (l.light === "green") return null;
  if (l.light === "red") return l.why;
  return ((await pageTeam(env, page.id)) > 1 ? "page check: " : "yellow: ") + l.why;
}
// the editor removed a post made as a Page: a strike; the 3rd within 30 days pauses the Page (owner told)
const STRIKES_TO_PAUSE = 3, STRIKE_DAYS = 30;
async function pageStrike(env, postId) {
  const pp = await env.DB.prepare("SELECT pp.page_id, pg.owner, pg.name_km FROM post_pages pp JOIN pages pg ON pg.id = pp.page_id WHERE pp.post_id = ?").bind(postId).first();
  if (!pp) return;
  await env.DB.prepare("INSERT OR IGNORE INTO page_strikes (page_id, post_id, created) VALUES (?, ?, ?)").bind(pp.page_id, postId, now()).run();
  const n = await env.DB.prepare("SELECT COUNT(*) AS n FROM page_strikes WHERE page_id = ? AND created > ?").bind(pp.page_id, now() - STRIKE_DAYS * DAY).first();
  if (n.n >= STRIKES_TO_PAUSE) {
    const ins = await env.DB.prepare("INSERT OR IGNORE INTO page_freeze (page_id, why, created) VALUES (?, ?, ?)").bind(pp.page_id, `${n.n} posts removed in ${STRIKE_DAYS} days`, now()).run();
    if (ins.meta.changes && pp.owner) await notify(env, pp.owner, "page_paused", null, null, pp.name_km);
  } else if (pp.owner) await notify(env, pp.owner, "page_strike", null, null, `${pp.name_km} · ${n.n}/${STRIKES_TO_PAUSE}`);
}
/* 🔴 RED (16 Dec, Mak: Red = the account/Page is in trouble): the editor gets a Telegram message AT ONCE; a Page with
   2 RED posts within 7 days is paused automatically (cannot post or comment) until the editor looks. Banning stays the
   editor's decision (Moderation → Pages / Members): a word list can be wrong. */
const RED_TO_PAUSE = 2, RED_DAYS = 7;
async function pageRed(env, page, postId, why) {
  if (page.owner) await notify(env, page.owner, "page_red", null, "u" + postId, page.name_km);
  const n = await env.DB.prepare(`SELECT COUNT(*) AS n FROM posts p JOIN post_pages pp ON pp.post_id = p.id
      WHERE pp.page_id = ? AND p.held_why LIKE 'red:%' AND p.created > ?`).bind(page.id, now() - RED_DAYS * DAY).first();
  let paused = false;
  if (n.n >= RED_TO_PAUSE) {
    const ins = await env.DB.prepare("INSERT OR IGNORE INTO page_freeze (page_id, why, created) VALUES (?, ?, ?)")
      .bind(page.id, `${n.n} red posts in ${RED_DAYS} days`, now()).run();
    paused = !!(ins.meta && ins.meta.changes);
    if (paused && page.owner) await notify(env, page.owner, "page_paused", null, null, page.name_km);
  }
  const site = env.SITE_URL || "https://taprom.com/";
  const text = `Khmer-Asian News — 🔴 RED post frozen\nPage: ${page.name_km} (@${page.handle || page.id})\nWhy: ${why}\n` +
    (paused ? `⏸ The Page is now PAUSED (${n.n} red posts in ${RED_DAYS} days). Resume or ban it in Moderation → Pages.\n` : "") +
    `Open: ${site}#mod`;
  for (const chat of String(env.EDITOR_TG_IDS || "").split(",").map((x) => x.trim()).filter(Boolean)) await tgSend(env, chat, text).catch(() => false);
}
// tell the other owner/admins of the Page that a post waits for their check
async function pageTeamNote(env, page, writer, story) {
  const ids = [page.owner, ...(await env.DB.prepare("SELECT user_id FROM page_admins WHERE page_id = ?").bind(page.id).all()).results.map((r) => r.user_id)];
  for (const u of new Set(ids)) if (u && u !== writer) await notify(env, u, "page_check", writer, story, page.name_km);
}
async function pageFrozen(env, pageId) {
  return env.DB.prepare("SELECT why FROM page_freeze WHERE page_id = ?").bind(pageId).first();
}

// Cloudflare's timers (wrangler.toml [triggers]) start the scheduled jobs on GitHub, because GitHub's own timer
// is often late or skips runs (Mak, 5 Dec 2026). The jobs skip themselves if they already ran recently.
// Cloudflare's free plan allows only 5 timers per account (Bang Sport Daily uses some), so ONE hourly timer (:47) is used.
// Main runs AND their backups come from this timer, so a run never depends on GitHub's own timer (Mak, 5 Dec 2026:
// "do not excuse GitHub not running"). Backups do nothing if that slot already ran (the jobs check this themselves).
//   radar: 06:47 + backups 07:47, 08:47 · 14:47 + backups 15:47, 16:47 (Cambodia time; 2nd slot moved from 16:47 on 5 Dec)
//   Watch tonight: 18:47 + backup 19:47
export const JOBS = { 23: ["radar.yml"], 0: ["radar.yml"], 1: ["radar.yml"],
  7: ["radar.yml"], 8: ["radar.yml"], 9: ["radar.yml"], 11: ["watch.yml", "radar.yml"], 12: ["watch.yml", "radar.yml"],
  13: ["radar.yml"] };   // 11–13 UTC: evening radar 18:47 Cambodia + backups (7 Dec)
async function startJob(time, env) {
  const list = JOBS[new Date(time).getUTCHours()] || [];
  if (!env.GH_DISPATCH_TOKEN) return;
  for (const wf of list) await dispatch(wf, env);
}
async function dispatch(wf, env) {
  const r = await fetch(`https://api.github.com/repos/${env.GH_REPO || "putheamak/khmer-asian-news"}/actions/workflows/${wf}/dispatches`, {
    method: "POST",
    headers: { Authorization: `Bearer ${env.GH_DISPATCH_TOKEN}`, Accept: "application/vnd.github+json",
      "User-Agent": "khmerasian-api", "Content-Type": "application/json" },
    body: JSON.stringify({ ref: "main", inputs: { auto: "true" } }),
  });
  if (!r.ok) console.log("start", wf, "failed", r.status, await r.text());
}

export default {
  async scheduled(event, env, ctx) {
    ctx.waitUntil(startJob(event.scheduledTime, env));
    ctx.waitUntil(hideSessions(env).catch((e) => console.log("sessions", e)));      // 31 Dec
    ctx.waitUntil(fixFbLinks(env).catch((e) => console.log("fb links", e)));
    ctx.waitUntil(cardsMissing(env).catch((e) => console.log("link cards", e)));      // 30 Dec
    ctx.waitUntil(docsTidy(env).catch((e) => console.log("documents", e)));
    ctx.waitUntil(editorAlerts(env, event.scheduledTime).catch((e) => console.log("alerts", e)));
    ctx.waitUntil(translateMissing(env).catch((e) => console.log("topic names", e)));
    ctx.waitUntil(ordersEscalate(env).catch((e) => console.log("orders escalate", e)));   // 22 Dec   // 20 Dec: member topics in both languages
    if (new Date(event.scheduledTime).getUTCHours() === 2) ctx.waitUntil(chatRetention(env, event.scheduledTime).catch((e) => console.log("chat retention", e)));
    if (new Date(event.scheduledTime).getUTCHours() === 2) ctx.waitUntil(uploadsCleanup(env).catch((e) => console.log("uploads cleanup", e)));  // share links not resolved yet: retry hourly
  },
  async fetch(req, env, ctx) {
    const origin = req.headers.get("Origin") || "";
    const cors = corsHeaders(origin, env);
    if (req.method === "OPTIONS") return new Response(null, { status: 204, headers: cors });
    try {
      const res = await route(req, env, ctx);
      for (const [k, v] of Object.entries(cors)) res.headers.set(k, v);
      return res;
    } catch (e) {
      const status = e.status || 500;
      return json({ error: e.status ? e.message : "server error" }, status, cors);
    }
  },
};

function corsHeaders(origin, env) {
  const allowed = String(env.ALLOWED_ORIGINS || "").split(",").map((s) => s.trim()).filter(Boolean);
  const ok = allowed.includes(origin) || allowed.includes("*");
  return {
    "Access-Control-Allow-Origin": ok ? origin : allowed[0] || "",
    "Access-Control-Allow-Methods": "GET, POST, PATCH, DELETE, OPTIONS",
    "Access-Control-Allow-Headers": "Content-Type, Authorization",
    "Access-Control-Max-Age": "86400",
    Vary: "Origin",
  };
}

const json = (data, status = 200, headers = {}) =>
  new Response(JSON.stringify(data), { status, headers: { "Content-Type": "application/json; charset=utf-8", ...headers } });
const fail = (message, status = 400) => Object.assign(new Error(message), { status });
const now = () => Math.floor(Date.now() / 1000);

async function route(req, env, ctx = { waitUntil: (p) => p }) {
  let mm0;
  const url = new URL(req.url);
  const p = url.pathname.replace(/\/+$/, "");
  const m = req.method;
  if (m === "GET" && p === "/api/health") return json({ ok: true, media: !!env.MEDIA });
  // 20 Dec: readers' share cards (under /m/ so taprom.com's Workers route already reaches them)
  if ((m === "GET" || m === "HEAD") && (mm0 = p.match(/^\/m\/rc\/(u\d{1,9}(?:\.en)?)\.jpg$/))) return serveReaderCard(req, env, mm0[1]);
  if ((m === "GET" || m === "HEAD") && p.startsWith("/m/")) return serveMedia(req, env, p.slice(3));
  if ((m === "GET" || m === "HEAD") && (mm0 = p.match(/^\/s\/(opp-[a-z0-9-]{3,56})\.jpg$/))) return serveKitCard(req, env, mm0[1]);      // 2 Jan 2027: Share kit
  if ((m === "GET" || m === "HEAD") && p.startsWith("/s/")) return sharePage(req, env, decodeURIComponent(p.slice(3)), ctx);
  if ((m === "GET" || m === "HEAD") && (mm0 = p.match(/^\/c\/(\d{1,12})\.jpg$/))) return serveCard(req, env, +mm0[1]);
  if (p === "/api/job/cards" || p.startsWith("/api/job/cards/")) return jobCards(req, env, decodeURIComponent(p.slice("/api/job/cards/".length)));
  if (p === "/api/job/docs" || (mm0 = p.match(/^\/api\/job\/docs\/(u\d+\/[a-f0-9]{20}\.pdf)$/))) return jobDocs(req, env, p === "/api/job/docs" ? null : mm0[1]);      // 30 Dec
  if (m === "POST" && p === "/api/auth/telegram") return signInTelegram(req, env);
  if (m === "POST" && p === "/api/auth/sms") throw fail("SMS sign-in is not available yet; please sign in with Telegram", 501);
  if (m === "GET" && p === "/api/feed" && !url.searchParams.get("following")) {
    if (now() - lastCards > 60) { lastCards = now(); ctx.waitUntil(cardsMissing(env).catch((e) => console.log("link cards", e))); }      // 30 Dec: a missing link card is fetched when somebody reads, not only hourly
    return feed(url, env);
  }
  if (m === "GET" && p === "/api/topics") return listTopics(env);
  if (m === "GET" && (mm0 = p.match(/^\/api\/posts\/(\d{1,12})$/))) return onePost(env, +mm0[1]);   // a shared link to an older post (16 Dec)
  if (m === "GET" && p === "/api/announcements") return announcements(env);
  if (m === "GET" && p === "/api/story-flags") return storyFlags(env);
  if (m === "GET" && p === "/api/counts") return counts(env);
  if (m === "GET" && (mm0 = p.match(/^\/api\/who\/([\w-]{1,48})$/))) return whoList(env, mm0[1]);   // 29 Dec: names of likes and reposts
  if (m === "GET" && p === "/api/li") return linkedinInfo(url.searchParams.get("url"), ctx);   // LinkedIn post: its parts, for the height (23 Dec)
  if (m === "GET" && p === "/api/tt") return tiktokInfo(url.searchParams.get("url"), ctx);   // TikTok picture + title (13 Dec)
  if (m === "GET" && p === "/api/fb") return facebookVideoInfo(url.searchParams.get("url"), ctx, fetch, url.searchParams.get("fresh") === "1");   // Facebook video picture + title (14 Dec)
  if (m === "GET" && p === "/api/pages") return pageCounts(env);
  if (m === "GET" && p === "/api/bayon") return bayonList(env);
  let mm;
  if (m === "GET" && (mm = p.match(/^\/api\/users\/(\d+)$/))) return profile(req, env, +mm[1]);
  if (m === "GET" && (mm = p.match(/^\/api\/users\/(\d+)\/(followers|following)$/))) return followList(env, +mm[1], mm[2]);
  if (m === "GET" && p === "/api/trips/marks") {                // Trips (14 Dec): which places the editor checked ✓ or hid
    const r = await env.DB.prepare("SELECT place, state FROM trip_marks").all();
    return json({ marks: Object.fromEntries(r.results.map((x) => [x.place, x.state])) }, 200, { "Cache-Control": "max-age=30" });
  }
  if (m === "GET" && p === "/api/opps") {                      // 29 Dec (Mak): Opportunities is public. Only what he approved or hid; a new call that waits is never named here
    const r = await env.DB.prepare("SELECT m.pub, m.state, m.sum_km, m.sum_en, t.title_km FROM pub_marks m LEFT JOIN pub_titles t ON t.pub = m.pub WHERE m.pub LIKE 'opp-%' AND m.state IN ('ok', 'hide')").all();
    return json({ marks: r.results.map((x) => (x.state === "ok" ? x : { pub: x.pub, state: "hide" })), desk: await deskOver(env, false) }, 200, { "Cache-Control": "max-age=30" });
  }
  const me = await currentUser(req, env);
  if (p === "/api/kit" || p.startsWith("/api/kit/")) {
    if (!isEditor(me, env)) throw fail("editors only", 403);
    return kitRoute(req, env, me, m, p, { json, fail, item: (id) => kitItem(env, env.SITE || SITE_DEFAULT, id, siteJSON) });
  }
  if (m === "GET" && p === "/api/link") return cardAsk(env, me, String(url.searchParams.get("url") || ""));      // 30 Dec
  if (m === "GET" && p === "/api/deals") return dealsList(url, env, me);   // 21 Dec: deals test page
  if (m === "POST" && (mm = p.match(/^\/api\/deals\/(\d{1,9})\/tap$/))) return dealTap(req, env, +mm[1]);   // 24 Dec
  if (m === "GET" && p === "/api/maplink" && me) return mapLink(url.searchParams.get("url"));
  if (m === "POST" && p === "/api/ask") return askQuestion(req, env, me);          // 22 Dec: «សួរតាព្រហ្ម» (editors only first)
  if (m === "GET" && p === "/api/ask/health") return askHealth(env);
  if (m === "GET" && p === "/api/ask/log") return askLog(env, me);
  if (p === "/api/pubs" || /^\/api\/pubs\/[a-z0-9-]{3,60}$/.test(p)) return pubMarks(req, env, me, m, p.split("/")[3] || "");   // 25 Dec: Cambodia Publications
  if (p === "/api/ask/notes" || /^\/api\/ask\/notes\/\d+$/.test(p)) return askNotes(req, env, me, m, +(p.split("/")[4] || 0));
  if (m === "GET" && p === "/api/orders/invoice") return invoiceGet(url, env);            // 24 Dec: the buyer's invoice, by its secret key
  if (m === "POST" && p === "/api/orders/invoice/cancel") return invoiceCancel(req, env);
  if (m === "POST" && p === "/api/orders") return orderCreate(req, env, me);   // 22 Dec: buyers need no account
  if (m === "POST" && (mm = p.match(/^\/api\/orderbot\/([a-f0-9]{32})$/))) return orderBotHook(req, env, mm[1]);
  if (p === "/api/orders" || p.startsWith("/api/orders/") || p === "/api/orderbot/setup") {
    if (!isEditor(me, env)) throw fail("editors only", 403);
    if (m === "GET" && p === "/api/orders") return ordersList(url, env);
    if (m === "POST" && p === "/api/orderbot/setup") return orderBotSetup(req, env);
    if (m === "POST" && (mm = p.match(/^\/api\/orders\/(\d{1,9})$/))) {
      const o = await orderRow(env, +mm[1]); if (!o) throw fail("not found", 404);
      const b = await req.json().catch(() => ({}));
      return json({ ok: true, ...(await orderSetStatus(env, o, String(b.action || ""), "editor")) });
    }
  }
  if (m === "POST" && (mm = p.match(/^\/api\/trips\/marks\/([\w-]{1,60})$/))) {
    if (!isEditor(me, env)) throw fail("editors only", 403);
    const { state } = await req.json().catch(() => ({}));
    if (!["ok", "hide", "clear"].includes(state)) throw fail("state: ok, hide or clear");
    if (state === "clear") await env.DB.prepare("DELETE FROM trip_marks WHERE place = ?").bind(mm[1]).run();
    else await env.DB.prepare("INSERT INTO trip_marks (place, state, updated) VALUES (?, ?, ?) ON CONFLICT(place) DO UPDATE SET state = excluded.state, updated = excluded.updated")
      .bind(mm[1], state, now()).run();
    return json({ ok: true });
  }
  if (m === "GET" && p === "/api/me") {
    if (!me) return json({ user: null });
    const f = await env.DB.prepare("SELECT followee FROM follows WHERE follower = ?").bind(me.id).all();
    const pf = await env.DB.prepare("SELECT page FROM page_follows WHERE user_id = ?").bind(me.id).all();
    return json({ user: { ...publicUser(me, env, true), following: f.results.map((r) => r.followee), following_pages: pf.results.map((r) => r.page) } });
  }
  if (p === "/api/desk" || p.startsWith("/api/desk/")) return deskRoute(req, env, me, m, p, { owner: isEditor(me, env), json, send: (chat, text) => tgSend(env, chat, text),
    origins: env.LINK_LOCAL ? ["https://taprom.com", "http://localhost:8000"] : ["https://taprom.com"],
    tell: (text) => { for (const chat of String(env.EDITOR_TG_IDS || "").split(",").map((x) => x.trim()).filter(Boolean)) ctx.waitUntil(tgSend(env, chat, text).catch(() => false)); } });
  if (m === "POST" && p === "/api/logout") return logout(req, env);
  if (m === "POST" && p === "/api/fix-links") return json(await fixFbLinks(env));
  if (m === "POST" && (mm = p.match(/^\/api\/posts\/(\d+)\/fix-link$/))) return fixOneLink(env, +mm[1]);   // harmless: only re-resolves share links
  if (m === "PATCH" && p === "/api/me") return saveProfile(req, env, me);
  if (m === "DELETE" && p === "/api/me") return deleteMe(req, env, me);
  if (m === "POST" && p === "/api/me/badge") return requestBadge(req, env, me);
  if (m === "POST" && p === "/api/me/adult") {                 // "I am 18 or older" (members from before 7 Dec confirm once)
    if (!me) throw fail("please sign in", 401);
    const b = await req.json().catch(() => ({}));
    if (b.adult !== true) throw fail("posting is for people aged 18 or older");
    await env.DB.prepare("INSERT INTO consents (user_id, adult, at) VALUES (?, 1, ?) ON CONFLICT(user_id) DO UPDATE SET adult = 1, at = excluded.at").bind(me.id, now()).run();
    return json({ ok: true });
  }
  if (m === "GET" && p === "/api/comments") return listComments(url, env, me);
  if (m === "POST" && (mm = p.match(/^\/api\/likes\/([\w-]{1,48})$/))) return like(req, env, me, mm[1]);
  if (m === "POST" && (mm = p.match(/^\/api\/stories\/([\w-]{1,40})\/report$/))) return storyReport(req, env, me, mm[1]);
  if (m === "POST" && (mm = p.match(/^\/api\/stories\/([\w-]{1,40})\/check$/))) {
    if (!isEditor(me, env)) throw fail("editors only", 403);
    return storyCheck(req, env, mm[1]);
  }
  if (!me) throw fail("please sign in", 401);
  if (me.banned) throw fail("this account cannot post", 403);
  if (m === "GET" && p === "/api/feed") return followingFeed(url, env, me);
  if (m === "POST" && p === "/api/topics") return addTopic(req, env, me, ctx);
  if (m === "POST" && p === "/api/deals/settings") return dealSettings(req, env, me);   // 24 Dec: the smallest order
  if (m === "POST" && p === "/api/deals") return dealCreate(req, env, me);
  if (m === "POST" && (mm = p.match(/^\/api\/deals\/(\d{1,9})$/))) return dealAction(req, env, me, +mm[1]);
  if (m === "POST" && (mm = p.match(/^\/api\/mod\/topics\/x?(\d{1,9})$/))) { if (!isEditor(me, env)) throw fail("editors only", 403); return modTopic(req, env, +mm[1]); }
  if (m === "POST" && (mm = p.match(/^\/api\/pages\/([a-z0-9]{2,20})\/follow$/))) return followPage(req, env, me, mm[1]);
  if (m === "GET" && p === "/api/me/pages") return myPages(env, me);
  if (m === "POST" && p === "/api/me/pages") return createPage(req, env, me);
  if (m === "DELETE" && (mm = p.match(/^\/api\/me\/pages\/(\d+)$/))) return withdrawPage(env, me, +mm[1], url);
  if (m === "PATCH" && (mm = p.match(/^\/api\/me\/pages\/(\d+)$/))) return editPage(req, env, me, +mm[1]);
  if (m === "POST" && (mm = p.match(/^\/api\/me\/pages\/(\d+)\/admins$/))) return addPageAdmin(req, env, me, +mm[1]);
  if (m === "DELETE" && (mm = p.match(/^\/api\/me\/pages\/(\d+)\/admins\/(\d+)$/))) return removePageAdmin(env, me, +mm[1], +mm[2]);
  if (m === "POST" && (mm = p.match(/^\/api\/me\/pages\/(\d+)\/handover$/))) return handOver(req, env, me, +mm[1]);
  if (m === "GET" && (mm = p.match(/^\/api\/me\/pages\/(\d+)\/queue$/))) return pageQueue(env, me, +mm[1]);
  if (m === "POST" && (mm = p.match(/^\/api\/me\/pages\/(\d+)\/queue\/(posts|comments)\/(\d+)$/))) return pageQueueAction(req, env, me, +mm[1], mm[2], +mm[3]);
  if (m === "GET" && p === "/api/notifications") return listNotes(env, me);
  if (m === "POST" && p === "/api/chat/accept") { await env.DB.prepare("INSERT OR IGNORE INTO chat_ok (user_id, created) VALUES (?, ?)").bind(me.id, now()).run(); return json({ ok: true }); }
  if (m === "GET" && p === "/api/chats") return listChats(env, me);
  if (m === "POST" && p === "/api/chats") return openChat(req, env, me);
  if ((mm = p.match(/^\/api\/chats\/(\d+)\/(messages|read|block|report)$/))) return chatAction(req, env, me, +mm[1], mm[2], url);
  if (m === "POST" && p === "/api/notifications/seen") return seenNotes(env, me);
  if (m === "POST" && (mm = p.match(/^\/api\/follow\/(\d+)$/))) return follow(req, env, me, +mm[1]);
  if (m === "POST" && p === "/api/posts") return createPost(req, env, me, ctx);
  if (m === "POST" && p === "/api/upload") return upload(req, env, me, ctx);
  if (m === "POST" && (mm = p.match(/^\/api\/posts\/(\d+)\/card$/))) return saveCard(req, env, me, +mm[1]);
  if (m === "POST" && p === "/api/comments") return createComment(req, env, me);
  if (m === "POST" && (mm = p.match(/^\/api\/reposts\/([\w-]{1,48})$/))) return repost(req, env, me, mm[1]);
  if (m === "DELETE" && (mm = p.match(/^\/api\/comments\/(\d+)$/))) return deleteComment(env, me, +mm[1]);
  if (m === "POST" && (mm = p.match(/^\/api\/comments\/(\d+)\/report$/))) return reportComment(env, me, +mm[1]);
  if (m === "DELETE" && (mm = p.match(/^\/api\/posts\/(\d+)$/))) return deletePost(env, me, +mm[1]);
  if (m === "PATCH" && (mm = p.match(/^\/api\/posts\/(\d+)$/))) return editPost(req, env, me, +mm[1], ctx);
  if (m === "POST" && (mm = p.match(/^\/api\/posts\/(\d+)\/report$/))) return report(env, me, +mm[1]);
  if (!isEditor(me, env)) throw fail("editors only", 403);
  if (m === "GET" && p === "/api/mod") return modQueue(env);
  if (m === "POST" && p === "/api/announcements") return announce(req, env);
  if (m === "GET" && p === "/api/mod/chats") return modChats(env);
  if (m === "POST" && (mm = p.match(/^\/api\/mod\/chats\/(report|message)\/(\d+)$/))) return modChatAction(req, env, me, mm[1], +mm[2]);
  if (m === "DELETE" && (mm = p.match(/^\/api\/announcements\/(\d+)$/))) {
    await env.DB.prepare("UPDATE announcements SET removed = 1 WHERE id = ?").bind(+mm[1]).run();
    return json({ ok: true });
  }
  if (m === "GET" && p === "/api/mod/users") return modUsers(env, url);
  if (m === "GET" && (mm = p.match(/^\/api\/mod\/users\/(\d+)$/))) return modUser(env, +mm[1]);
  if (m === "POST" && (mm = p.match(/^\/api\/mod\/users\/(\d+)$/))) return modUserAction(req, env, me, +mm[1]);
  if (m === "GET" && p === "/api/mod/badges") return modBadges(env);
  if (m === "GET" && p === "/api/mod/pages") return modPages(env);
  if (m === "POST" && p === "/api/mod/docs") {      // the switch from private to public (no button: used only when Mak says so)
    const on = (await req.json().catch(() => ({}))).live === true ? "1" : "0";
    await env.DB.prepare("INSERT INTO meta (k, v) VALUES ('docs_live', ?) ON CONFLICT(k) DO UPDATE SET v = excluded.v").bind(on).run(); return json({ live: on === "1" });
  }
  if (m === "GET" && p === "/api/mod/deals") return modDeals(env);
  if (m === "GET" && p === "/api/mod/counts") return modCounts(env);
  if (m === "GET" && p === "/api/mod/topics") return modTopicList(env);
  if (m === "POST" && (mm = p.match(/^\/api\/bayon\/([\w-]{11,48})$/))) return bayonAction(req, env, me, mm[1]);
  if (m === "POST" && (mm = p.match(/^\/api\/mod\/pages\/(\d+)$/))) return modPageAction(req, env, me, +mm[1]);
  if (m === "POST" && (mm = p.match(/^\/api\/mod\/(\d+)$/))) return moderate(req, env, +mm[1], me);
  if (m === "POST" && (mm = p.match(/^\/api\/mod\/comments\/(\d+)$/))) return moderateComment(req, env, +mm[1]);
  throw fail("not found", 404);
}

// ---------- accounts ----------
const isEditor = (u, env) => !!u && String(env.EDITOR_TG_IDS || "").split(",").map((s) => s.trim()).includes(String(u.tg_id));
function publicUser(u, env, self = false) {
  const out = { id: u.id, name: u.name, username: u.username || null, photo: u.photo || null, trusted: !!u.trusted || isEditor(u, env),
    bio: u.bio || "", joined: u.created, badge: u.badge || null };
  if (self) Object.assign(out, { editor: isEditor(u, env), approved: u.approved, setup: u.setup_at != null, adult: !!u.adult });
  return out;
}

async function hmacHex(keyBytes, text) {
  const key = await crypto.subtle.importKey("raw", keyBytes, { name: "HMAC", hash: "SHA-256" }, false, ["sign"]);
  const sig = await crypto.subtle.sign("HMAC", key, new TextEncoder().encode(text));
  return [...new Uint8Array(sig)].map((b) => b.toString(16).padStart(2, "0")).join("");
}

// https://core.telegram.org/widgets/login#checking-authorization
export async function checkTelegram(data, botToken, nowSec = now()) {
  if (!data || !data.hash || !data.id || !data.auth_date) return false;
  const check = Object.keys(data).filter((k) => k !== "hash" && data[k] !== undefined && data[k] !== null)
    .sort().map((k) => `${k}=${data[k]}`).join("\n");
  const secret = await crypto.subtle.digest("SHA-256", new TextEncoder().encode(botToken));
  const hash = await hmacHex(secret, check);
  if (hash !== String(data.hash).toLowerCase()) return false;
  const age = nowSec - Number(data.auth_date);
  return age < SIGN_FRESH && age > -300;                     // 31 Dec: was a whole day; the answer of Telegram travels in an address, so an old one must be worth nothing
}

async function signInTelegram(req, env) {
  const data = await req.json().catch(() => null);
  if (!env.TELEGRAM_BOT_TOKEN) throw fail("sign-in is not set up", 503);
  if (!(await checkTelegram(data, env.TELEGRAM_BOT_TOKEN))) throw fail("Telegram sign-in could not be verified", 401);
  const name = [data.first_name, data.last_name].filter(Boolean).join(" ").slice(0, 60) || "Reader";
  const db = env.DB;
  await db.prepare(`INSERT INTO users (tg_id, name, username, photo, created) VALUES (?1, ?2, ?3, ?4, ?5)
      ON CONFLICT(tg_id) DO UPDATE SET username = ?3, photo = ?4,
        name = CASE WHEN EXISTS (SELECT 1 FROM profiles WHERE user_id = users.id) THEN users.name ELSE ?2 END`)
    .bind(String(data.id), name, data.username || null, data.photo_url || null, now()).run();
  const user = await db.prepare(`${USER_SQL} WHERE u.tg_id = ?`).bind(String(data.id)).first();
  const token = [...crypto.getRandomValues(new Uint8Array(24))].map((b) => b.toString(16).padStart(2, "0")).join("");
  await db.prepare("INSERT INTO sessions (token, user_id, expires) VALUES (?, ?, ?)").bind(await sessionKey(token), user.id, now() + SESSION_DAYS * DAY).run();
  await db.prepare("DELETE FROM sessions WHERE expires < ?").bind(now()).run();
  return json({ token, user: publicUser(user, env, true) });
}

const USER_SQL = `SELECT u.*, pr.bio, pr.updated AS setup_at, bd.kind AS badge, cs.adult FROM users u LEFT JOIN profiles pr ON pr.user_id = u.id
  LEFT JOIN badges bd ON bd.user_id = u.id LEFT JOIN consents cs ON cs.user_id = u.id`;

// The one-time profile set-up after sign-up (and "Edit profile" later): display name and a short bio.
export function cleanProfile(body) {
  const name = String((body && body.name) || "").replace(/\s+/g, " ").trim().slice(0, 40);
  const bio = String((body && body.bio) || "").replace(/\n{3,}/g, "\n\n").trim().slice(0, 160);
  if ([...name].length < 2) throw fail("name: at least 2 letters");
  if (/https?:\/\/|www\.|t\.me\//i.test(name + " " + bio) || PHONE.test(name + " " + bio)) throw fail("no links or phone numbers in the profile");
  return { name, bio };
}
async function saveProfile(req, env, me) {
  if (!me) throw fail("please sign in", 401);
  const body = await req.json().catch(() => ({}));
  const { name, bio } = cleanProfile(body);
  if (!me.adult && body.adult !== true) throw fail("please confirm you are 18 or older", 428);
  if (body.adult === true) await env.DB.prepare("INSERT INTO consents (user_id, adult, at) VALUES (?, 1, ?) ON CONFLICT(user_id) DO UPDATE SET adult = 1, at = excluded.at").bind(me.id, now()).run();
  await env.DB.batch([
    env.DB.prepare("UPDATE users SET name = ? WHERE id = ?").bind(name, me.id),
    env.DB.prepare(`INSERT INTO profiles (user_id, bio, updated) VALUES (?1, ?2, ?3)
        ON CONFLICT(user_id) DO UPDATE SET bio = ?2, updated = ?3`).bind(me.id, bio, now()),
  ]);
  const u = await env.DB.prepare(`${USER_SQL} WHERE u.id = ?`).bind(me.id).first();
  return json({ user: publicUser(u, env, true) });
}

// 31 Dec (security): the database keeps only the fingerprint of a sign-in ("h:" + SHA-256). Whoever reads the database cannot sign in with it.
// Sign-ins from before today are kept as they were; each is changed to its fingerprint at its next visit, and the hourly timer changes the rest.
const TOKEN = /^[0-9a-f]{48}$/;
const sessionKey = async (token) => "h:" + [...new Uint8Array(await crypto.subtle.digest("SHA-256", new TextEncoder().encode(token)))].map((b) => b.toString(16).padStart(2, "0")).join("");
async function hideSessions(env) {
  const { results } = await env.DB.prepare("SELECT token FROM sessions WHERE token NOT LIKE 'h:%' LIMIT 40").all();
  if (results.length) await env.DB.batch(await Promise.all(results.map(async (x) => env.DB.prepare("UPDATE OR REPLACE sessions SET token = ? WHERE token = ?").bind(await sessionKey(x.token), x.token))));
}
async function currentUser(req, env) {
  const h = req.headers.get("Authorization") || "";
  const raw = h.startsWith("Bearer ") ? h.slice(7) : "";
  if (!TOKEN.test(raw)) return null;
  const token = await sessionKey(raw);
  return env.DB.prepare(`SELECT s.token AS s_token, u.*, pr.bio, pr.updated AS setup_at, bd.kind AS badge, cs.adult FROM sessions s JOIN users u ON u.id = s.user_id
      LEFT JOIN profiles pr ON pr.user_id = u.id LEFT JOIN badges bd ON bd.user_id = u.id LEFT JOIN consents cs ON cs.user_id = u.id
      WHERE s.token IN (?, ?) AND s.expires > ?`)
    .bind(token, raw, now()).first().then(async (u) => {
      // 16 Dec (Mak: "it left by itself"): a sign-in that is being used renews itself — 60 days from the last visit,
      // like Facebook. Written at most once a day per sign-in (cheap).
      if (u && u.s_token === raw) await env.DB.prepare("UPDATE OR REPLACE sessions SET token = ? WHERE token = ?").bind(token, raw).run().catch(() => {});
      if (u) delete u.s_token;
      if (u) await env.DB.prepare("UPDATE sessions SET expires = ? WHERE token = ? AND expires < ?")
        .bind(now() + SESSION_DAYS * DAY, token, now() + (SESSION_DAYS - 1) * DAY).run().catch(() => {});
      return u;
    });
}

async function logout(req, env) {
  const token = (req.headers.get("Authorization") || "").slice(7);
  if (TOKEN.test(token)) await env.DB.prepare("DELETE FROM sessions WHERE token IN (?, ?)").bind(await sessionKey(token), token).run();
  return json({ ok: true });
}

// ---------- posts ----------
export function platformOf(link) {
  let u;
  try { u = new URL(link); } catch { return null; }
  if (!/^https?:$/.test(u.protocol)) return null;
  const h = u.hostname.replace(/^(www|m|mobile|web)\./, "");
  if (h === "t.me" && /^\/(s\/)?[\w]+\/\d+/.test(u.pathname)) return "telegram";
  if (h === "youtu.be" || h.endsWith("youtube.com")) return "youtube";
  if (h.endsWith("tiktok.com")) return "tiktok";
  if (h.endsWith("facebook.com") || h === "fb.watch") return "facebook";
  if (h.endsWith("instagram.com")) return "instagram";
  if (h === "bsky.app" && /^\/profile\/[^/]+\/post\/[\w]+/.test(u.pathname)) return "bluesky";   // Bluesky post (8 Dec)
  // 13 Dec (Mak: "every social media the same as Facebook"): X posts, Threads posts, WhatsApp channels
  if ((h === "x.com" || h === "twitter.com") && /\/status(es)?\/\d+/.test(u.pathname)) return "x";
  if ((h === "threads.net" || h === "threads.com") && /^\/@[\w.]+\/post\/[\w-]+/.test(u.pathname)) return "threads";
  if (linkedinId(link)) return "linkedin";   // LinkedIn POSTS only (23 Dec); a profile or company page is a website link
  if (h === "whatsapp.com" && /^\/channel\/\w+/.test(u.pathname)) return "whatsapp";
  return "web";
}

export function holdReason(post, trusted) {
  if (!trusted) return "new member";
  const t = post.text.toLowerCase();
  if (anyWord(t, POLITICAL)) return "political words";
  if (PHONE.test(post.text)) return "phone number";
  if (URL_IN_TEXT.test(post.text)) return "link in text";
  if (post.kind === "post" && post.link) return "link";
  if (post.platform === "web") return "link to a website";
  return null;
}

async function createPost(req, env, me, ctx = { waitUntil: (p) => p }) {
  const body = await req.json().catch(() => ({}));
  const kind = body.kind === "phos" ? "phos" : "post";
  const text = String(body.text || "").trim().slice(0, MAX_TEXT);
  let link = String(body.link || "").trim() || null;
  // Speed (Mak, 10 Dec: posting took minutes): one quick try, at most 3 s; if Facebook is slow the post goes up at
  // once and the real address is found in the background (then hourly), never keeping the reader waiting.
  const shared = link && isShortLink(link) ? link : null;
  if (shared) link = await Promise.race([resolveLink(link, fetch, 1), new Promise((r) => setTimeout(() => r(shared), 3000))]);
  const topic = (await topicOk(env, body.topic)) ? body.topic : null;
  const platform = link ? platformOf(link) : null;
  if (link && !platform) throw fail("the link is not valid");
  if (kind === "phos" && !link) throw fail("ផុស needs a link to a post");
  if (!me.adult) throw fail("please confirm you are 18 or older", 428);
  const db = env.DB;
  const asPage = body.as_page ? await pageRole(env, me, Number(body.as_page)) : null;      // Part 2: «Post as»
  if (body.as_page && !asPage) throw fail("you cannot post as this Page", 403);
  if (asPage && await pageFrozen(env, asPage.page.id)) throw fail("this Page is paused by the editor; it cannot post for now", 423);
  const media = body.media_key ? await db.prepare("SELECT * FROM uploads WHERE key = ? AND user_id = ? AND post_id IS NULL")
    .bind(String(body.media_key), me.id).first() : null;
  if (body.media_key && !media) throw fail("the photo or video was not found, add it again");
  const doc = media && media.type === "doc" ? await db.prepare("SELECT * FROM doc_files WHERE key = ?").bind(media.key).first() : null;      // 30 Dec: a Page's PDF
  if (media && media.type === "doc") {
    if (!doc || !asPage || asPage.page.id !== doc.page_id) throw fail("a document can be posted only as the Page that uploaded it", 403);
    if (body.rights !== true) throw fail("please confirm that the Page owns this document or has permission", 400);
    if (doc.scan === "bad") throw fail("this document was refused: " + (doc.why || "not safe"));
  }
  if (kind === "post" && !text && !media && !link) throw fail("write something first");      // 30 Dec (Mak): a link alone is enough
  const today = await db.prepare("SELECT COUNT(*) AS n FROM posts WHERE user_id = ? AND created > ?").bind(me.id, now() - DAY).first();
  if (today.n >= POSTS_PER_DAY && !isEditor(me, env)) throw fail(`limit: ${POSTS_PER_DAY} posts a day`, 429);
  const trusted = isEditor(me, env) || !!me.trusted;
  let why = isEditor(me, env) ? null : holdReason({ kind, text, link, platform }, trusted);
  // a photo/video from a reader who is not trusted yet waits for the editor (we host it, so we check it first)
  if (!why && media && !trusted) why = `new member's ${media.type}: editor checks it first`;
  // a Page carries responsibility for its posts (Mak, 12 Dec): the traffic light decides, not the person's trust
  if (asPage && !isEditor(me, env)) {
    why = await pageHold(env, { text, link, platform }, asPage.page);
    if (!why && media && !trusted) why = ((await pageTeam(env, asPage.page.id)) > 1 ? "page check: " : "yellow: ") + `new member's ${media.type}`;   // we host it: a second look
  }
  if (doc) {
    const nm = String(body.doc_name || "").replace(/[\u0000-\u001f\u200e\u200f\u202a-\u202e\u2066-\u2069<>]/g, "").trim().slice(0, 120) || doc.name;
    await db.prepare("UPDATE doc_files SET rights = ?, hold = ?, name = ? WHERE key = ?").bind(now(), why, nm, doc.key).run();
    if (!(why && why.startsWith("red:"))) why = await docWait(env, { ...doc, hold: why });
  }
  const r = await db.prepare(`INSERT INTO posts (user_id, kind, text, link, platform, topic, status, held_why, created)
      VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)`).bind(me.id, kind, text, link, platform, topic, why ? "pending" : "public", why, now()).run();
  if (media) await db.prepare("UPDATE uploads SET post_id = ? WHERE key = ?").bind(r.meta.last_row_id, media.key).run();
  if (doc && !why) await db.prepare("UPDATE doc_files SET approved = ? WHERE key = ?").bind(now(), doc.key).run();
  if (doc && why) await docSettle(env, doc.key);      // the check may have finished in this very moment
  const id = r.meta.last_row_id;
  if (asPage) {
    await db.prepare("INSERT INTO post_pages (post_id, page_id, user_id) VALUES (?, ?, ?)").bind(id, asPage.page.id, me.id).run();
    if (why && why.startsWith("red:")) await pageRed(env, asPage.page, id, why);
    if (why && why.startsWith("page check:")) await pageTeamNote(env, asPage.page, me.id, "u" + id);
  }
  if (shared && isShortLink(link)) ctx.waitUntil(resolveLink(shared, fetch, 3).then((real) => real !== shared &&
    env.DB.prepare("UPDATE posts SET link = ?, platform = ? WHERE id = ? AND link = ?").bind(real, platformOf(real) || "web", id, shared).run()).catch(() => {}));
  await cardSoon(env, link, platform, ctx);
  const post = await getPost(env, id);
  if (post && post.status === "public") ctx.waitUntil(cardsSoon(env));     // share card made in the background
  const hint = await videoHint(link, platform);
  return json(hint ? { post, hint } : { post }, 201);
}

// Readers' post cards made before this time had words over the picture; Mak (7 Dec 19:11): picture only -> made again
const CARD_SINCE = 1796648100;   // 7 Dec 19:56: cards drawn by pages still open with the old code are not used
const CARD_DESIGN = "2";         // the page sends ?d=2; older open pages (words over the picture) are refused
const POST_SQL = `SELECT p.id, p.kind, p.text, p.link, p.platform, p.topic, p.status, p.held_why, p.created, e.edited,
  u.id AS uid, u.name, u.username, u.photo, u.trusted, u.tg_id, up.key AS media_key, up.type AS media_type, bd.kind AS badge, CASE WHEN pc.v >= ${CARD_SINCE} THEN pc.v END AS card,
  pp.page_id AS pg_id, pg.name_km AS pg_km, pg.name_en AS pg_en, pg.handle AS pg_handle, pg.logo AS pg_logo, pg.kind AS pg_kind, lc.card AS link_card, up.bytes AS media_bytes, df.name AS doc_name, df.pages AS doc_pages, df.scan AS doc_scan, df.links AS doc_links
  FROM posts p JOIN users u ON u.id = p.user_id
  LEFT JOIN post_edits e ON e.post_id = p.id LEFT JOIN uploads up ON up.post_id = p.id LEFT JOIN badges bd ON bd.user_id = u.id
  LEFT JOIN post_cards pc ON pc.post_id = p.id
  LEFT JOIN post_pages pp ON pp.post_id = p.id LEFT JOIN pages pg ON pg.id = pp.page_id
  LEFT JOIN link_cards lc ON lc.url = p.link AND lc.ok = 1 LEFT JOIN doc_files df ON df.key = up.key`;
// Part 2: a post made as a Page shows only while the Page is live
const PAGE_OK = "(pp.page_id IS NULL OR pg.status = 'live')";
function shape(r, env) {
  return { id: r.id, kind: r.kind, text: r.text, link: r.link, platform: r.platform, topic: r.topic, status: r.status,
    held_why: r.held_why, created: r.created, edited: r.edited || null, card: r.card || null, lc: r.link_card ? JSON.parse(r.link_card) : null,
    media: r.media_key ? { url: `/m/${r.media_key}`, type: r.media_type,
      ...(r.media_type === "doc" ? { name: r.doc_name, pages: r.doc_pages, bytes: r.media_bytes, scan: r.doc_scan, ...(r.status !== "public" ? { links: JSON.parse(r.doc_links || "[]") } : {}) } : {}) } : null,
    user: { id: r.uid, name: r.name, username: r.username, photo: r.photo, trusted: !!r.trusted || isEditor(r, env), badge: r.badge || null },
    page: pageMini(r) };
}
// the Page a post or comment was made as (Part 2), in the same form as /api/pages info
const pageMini = (r) => r.pg_id && r.pg_km ? { slug: "p" + r.pg_id, id: r.pg_id, name_km: r.pg_km, name_en: r.pg_en || "", handle: r.pg_handle,
  kind: r.pg_kind, logo: r.pg_logo ? `/m/${r.pg_logo}` : null } : null;
// 20 Dec (audit #8): a photo/video that is not public yet (waiting for the editor or a Page's admins, or uploaded but not
// posted) is served only with a signature that lasts 1–2 hours. Only people who may see the post get it in the server's
// replies (writer, editor, the Page's team), and a copied address stops working soon — no free hosting outside review.
const SIG_HOUR = 3600;
async function mediaSig(env, key, h) {
  const k = await crypto.subtle.importKey("raw", new TextEncoder().encode("media|" + (env.TELEGRAM_BOT_TOKEN || "dev")), { name: "HMAC", hash: "SHA-256" }, false, ["sign"]);
  const sig = new Uint8Array(await crypto.subtle.sign("HMAC", k, new TextEncoder().encode(key + "|" + h)));
  return [...sig.slice(0, 12)].map((b) => b.toString(16).padStart(2, "0")).join("");
}
async function signedMediaURL(env, key) { const h = Math.floor(now() / SIG_HOUR); return `/m/${key}?s=${h}.${await mediaSig(env, key, h)}`; }
async function signPending(env, posts) {
  for (const p of posts) if (p && p.media && p.status !== "public") p.media.url = await signedMediaURL(env, p.media.url.slice(3));
  return posts;
}
// 30 Dec (Mak): the card of a website or document link. Kept 30 days; a site that did not answer is asked again (4 times at most).
async function cardOf(env, link, fetcher = fetch) {
  const row = await env.DB.prepare("SELECT ok, card, tries, at FROM link_cards WHERE url = ?").bind(link).first();
  if (row && (row.ok ? row.at > now() - 30 * DAY : row.tries >= 4 || row.at > now() - 600)) return row.ok ? JSON.parse(row.card) : null;
  const c = await linkCard(link, fetcher, env.LINK_LOCAL === "1");
  if (!c && row && row.ok) { await env.DB.prepare("UPDATE link_cards SET at = ? WHERE url = ?").bind(now(), link).run(); return JSON.parse(row.card); }      // an old card is better than none
  await env.DB.prepare("INSERT INTO link_cards (url, ok, card, tries, at) VALUES (?1, ?2, ?3, 1, ?4) ON CONFLICT(url) DO UPDATE SET ok = ?2, card = ?3, tries = tries + 1, at = ?4")
    .bind(link, c ? 1 : 0, c ? JSON.stringify(c) : null, now()).run();
  return c;
}
// while posting: 4 s at most, then it goes on in the background
async function cardSoon(env, link, platform, ctx) {
  if (platform !== "web" || !safeUrl(link, env.LINK_LOCAL === "1")) return;
  const job = cardOf(env, link).catch(() => null); ctx.waitUntil(job);
  await Promise.race([job, new Promise((r) => setTimeout(r, 4000))]);
}
let lastCards = 0;
async function cardsMissing(env) {
  const { results } = await env.DB.prepare(`SELECT DISTINCT p.link FROM posts p LEFT JOIN link_cards lc ON lc.url = p.link WHERE p.status = 'public' AND p.platform = 'web'
      AND (lc.url IS NULL OR (lc.ok = 0 AND lc.tries < 4 AND lc.at < ?1 - 600) OR (lc.ok = 1 AND lc.at < ?1 - ${30 * DAY})) ORDER BY p.id DESC LIMIT 8`).bind(now()).all();
  for (const x of results) await cardOf(env, x.link).catch(() => null);
}
// the post window shows the card before posting: signed-in members only, 60 new links a day each
const CARD_ASK = new Map();
async function cardAsk(env, me, link) {
  if (!me || me.banned) throw fail("sign in first", 401);
  if (platformOf(link) !== "web" || !safeUrl(link, env.LINK_LOCAL === "1")) return json({ card: null });
  const k = me.id + ":" + Math.floor(now() / DAY), n = (CARD_ASK.get(k) || 0) + 1; if (CARD_ASK.size > 5000) CARD_ASK.clear(); CARD_ASK.set(k, n);
  if (n > 60) throw fail("too many links today", 429);
  return json({ card: await cardOf(env, link) }, 200, { "Cache-Control": "no-store" });
}
async function getPost(env, id) {
  const r = await env.DB.prepare(`${POST_SQL} WHERE p.id = ?`).bind(id).first();
  return r ? (await signPending(env, [shape(r, env)]))[0] : null;
}

// Audit #3 (17 Dec): posts older than the newest 50 were never seen. The site now asks for the next 50 when the reader
// scrolls to the end: ?before=<created>&bid=<id> (the last post it has; the id keeps posts of the same second), and
// ?topic=, ?q= (search words / #hashtag, in the text or the writer's / Page's name) work for older posts too.
// `more` says whether older posts are left.
const FEED_N = 50;
async function feed(url, env) {
  const before = Number(url.searchParams.get("before")) || now() + 1;
  const bid = Number(url.searchParams.get("bid")) || 0;
  const at = bid ? "(p.created < ? OR (p.created = ? AND p.id < ?))" : "p.created < ?";
  const atv = bid ? [before, before, bid] : [before];
  const topic = url.searchParams.get("topic");
  const words = String(url.searchParams.get("q") || "").trim().slice(0, 60);
  const pm = /^p(\d{1,9})$/.exec(url.searchParams.get("page") || "");
  const where = [], args = [];
  if (pm) { where.push("pp.page_id = ?", "pg.status = 'live'"); args.push(+pm[1]); }
  else where.push("u.banned = 0", PAGE_OK);
  if (!pm && topic && (TOPICS.includes(topic) || /^x\d{1,9}$/.test(topic))) { where.push("p.topic = ?"); args.push(topic); }
  if (words) {
    const like = "%" + words.toLowerCase().replace(/[\\%_]/g, (c) => "\\" + c) + "%";
    where.push(`(LOWER(p.text) LIKE ?1x ESCAPE '\\' OR (pp.page_id IS NULL AND LOWER(u.name) LIKE ?1x ESCAPE '\\')
      OR (pp.page_id IS NOT NULL AND LOWER(COALESCE(pg.name_km,'') || ' ' || COALESCE(pg.name_en,'') || ' @' || COALESCE(pg.handle,'')) LIKE ?1x ESCAPE '\\'))`
      .replace(/\?1x/g, "?"));
    args.push(like, like, like);
  }
  const { results } = await env.DB.prepare(`${POST_SQL} WHERE p.status = 'public' AND ${at} AND ${where.join(" AND ")}
      ORDER BY p.created DESC, p.id DESC LIMIT ${FEED_N + 1}`).bind(...atv, ...args).all();
  return json({ posts: results.slice(0, FEED_N).map((r) => shape(r, env)), more: results.length > FEED_N });
}

// One public post by its number (16 Dec, Mak: a shared link opened Home instead of the post — older posts are not in
// the 50 newest of /api/feed). Same rules as the feed: public, not banned, Page live.
async function onePost(env, id) {
  const r = await env.DB.prepare(`${POST_SQL} WHERE p.id = ? AND p.status = 'public' AND u.banned = 0 AND ${PAGE_OK}`).bind(id).first();
  if (!r) throw fail("not found", 404);
  return json({ post: shape(r, env) });
}

async function profile(req, env, id) {
  const u = await env.DB.prepare(`${USER_SQL} WHERE u.id = ?`).bind(id).first();
  if (!u || u.banned) throw fail("not found", 404);
  const me = await currentUser(req, env);
  const own = me && (me.id === id || isEditor(me, env));
  const { results } = await env.DB.prepare(`${POST_SQL} WHERE p.user_id = ? AND pp.page_id IS NULL AND ${own ? "p.status != 'removed'" : "p.status = 'public'"}
      ORDER BY p.created DESC LIMIT 100`).bind(id).all();
  const rp = await env.DB.prepare("SELECT story, created FROM reposts WHERE user_id = ? ORDER BY created DESC LIMIT 100").bind(id).all();
  // reposted reader posts come with the post itself, so they show even when they are no longer in the home feed
  const ids = rp.results.map((r) => /^u(\d+)$/.exec(r.story)).filter(Boolean).map((x) => +x[1]);
  const rposts = ids.length ? (await env.DB.prepare(`${POST_SQL} WHERE p.status = 'public' AND u.banned = 0 AND ${PAGE_OK} AND p.id IN (${ids.map(() => "?").join(",")})`)
    .bind(...ids).all()).results.map((r) => shape(r, env)) : [];
  const fc = await env.DB.prepare(`SELECT (SELECT COUNT(*) FROM follows f JOIN users x ON x.id = f.follower WHERE f.followee = ?1 AND x.banned = 0) AS followers,
      (SELECT COUNT(*) FROM follows f JOIN users x ON x.id = f.followee WHERE f.follower = ?1 AND x.banned = 0) AS following,
      (SELECT 1 FROM follows WHERE follower = ?2 AND followee = ?1) AS mine,
      (SELECT 1 FROM follows WHERE follower = ?1 AND followee = ?2) AS back`).bind(id, me ? me.id : -1).first();
  const out = { user: { ...publicUser(u, env, !!me && me.id === id), followers: fc.followers, following: fc.following, i_follow: !!fc.mine, follows_me: !!fc.back },
    posts: await signPending(env, results.map((r) => shape(r, env))), reposts: rp.results, reposted_posts: rposts };
  if (!(me && me.id === id)) for (const k of ["editor", "approved", "setup"]) delete out.user[k];
  return json(out);
}

// The writer (or an editor) can change the text, link or topic. The same review rules apply again:
// a changed post with a link, phone number or political words waits for review.
async function editPost(req, env, me, id, ctx = { waitUntil: (p) => p }) {
  const old = await env.DB.prepare("SELECT user_id, kind, status, link, held_why FROM posts WHERE id = ?").bind(id).first();
  if (!old || old.status === "removed") throw fail("not found", 404);
  if (!(await canManagePost(env, me, id, old.user_id))) throw fail("not your post", 403);
  const body = await req.json().catch(() => ({}));
  const text = String(body.text || "").trim().slice(0, MAX_TEXT);
  let link = String(body.link || "").trim() || null;
  if (link && isShortLink(link)) { const sh = link; link = await Promise.race([resolveLink(link, fetch, 1), new Promise((r) => setTimeout(() => r(sh), 3000))]); }
  const topic = (await topicOk(env, body.topic)) ? body.topic : null;
  const platform = link ? platformOf(link) : null;
  if (link && !platform) throw fail("the link is not valid");
  if (old.kind === "phos" && !link) throw fail("ផុស needs a link to a post");
  if (old.kind === "post" && !text && !link) throw fail("write something first");
  const ppg = await env.DB.prepare("SELECT pg.* FROM post_pages pp JOIN pages pg ON pg.id = pp.page_id WHERE pp.post_id = ?").bind(id).first();
  const editor = isEditor(me, env);
  if (ppg && !editor && await pageFrozen(env, ppg.id)) throw fail("this Page is paused by the editor; it cannot edit for now", 423);
  const why = editor ? null : ppg ? await pageHold(env, { text, link, platform }, ppg) : holdReason({ kind: old.kind, text, link, platform }, !!me.trusted);
  /* 16 Dec (audit #5, Mak): editing NEVER publishes a held post. A post frozen RED, waiting for another admin (YELLOW)
     or hidden by reader reports stays held, in the same queue; only a new RED (worse) replaces the old reason. A live
     post that the edit makes YELLOW/RED is held. Only the editor's own edits go live at once. */
  let status, heldWhy;
  if (editor) { status = "public"; heldWhy = null; }
  else if (old.status === "pending") {
    status = "pending";
    heldWhy = why && why.startsWith("red:") ? why : old.held_why || why || "edited, waits for review";
  } else { status = why ? "pending" : "public"; heldWhy = why; }
  const doc = await docOf(env, id);      // 30 Dec: an edit never opens a document that still waits
  if (doc && old.status === "pending") { status = "pending"; heldWhy = old.held_why; }
  else if (doc && status === "public") { const w = await docWait(env, doc); if (w) { status = "pending"; heldWhy = w; } }
  await env.DB.prepare("UPDATE posts SET text = ?, link = ?, platform = ?, topic = ?, status = ?, held_why = ? WHERE id = ?")
    .bind(text, link, platform, topic, status, heldWhy, id).run();
  if (ppg && !editor && heldWhy !== old.held_why) {
    if (heldWhy && heldWhy.startsWith("red:")) await pageRed(env, ppg, id, heldWhy);
    else if (heldWhy && heldWhy.startsWith("page check:")) await pageTeamNote(env, ppg, me.id, "u" + id);
  }
  await env.DB.prepare("INSERT INTO post_edits (post_id, edited) VALUES (?, ?) ON CONFLICT(post_id) DO UPDATE SET edited = excluded.edited").bind(id, now()).run();
  await env.DB.prepare("DELETE FROM post_cards WHERE post_id = ?").bind(id).run();      // text changed: the card is made again
  if (link !== old.link) await cardSoon(env, link, platform, ctx);
  const edited = await getPost(env, id);
  if (edited && edited.status === "public") ctx.waitUntil(cardsSoon(env));
  const hint = link !== old.link ? await videoHint(link, platform) : null;
  return json(hint ? { post: edited, hint } : { post: edited });
}

async function deletePost(env, me, id) {
  const p = await env.DB.prepare("SELECT user_id FROM posts WHERE id = ?").bind(id).first();
  if (!p) throw fail("not found", 404);
  if (!(await canManagePost(env, me, id, p.user_id))) throw fail("not your post", 403);
  await env.DB.prepare("UPDATE posts SET status = 'removed' WHERE id = ?").bind(id).run();
  await cardsSoon(env);   // 20 Dec (audit #10): its share card leaves the site now, not at the next new post
  return json({ ok: true });
}

async function report(env, me, id) {
  await env.DB.prepare("INSERT OR IGNORE INTO reports (post_id, user_id, created) VALUES (?, ?, ?)").bind(id, me.id, now()).run();
  const r = await env.DB.prepare("SELECT COUNT(*) AS n FROM reports WHERE post_id = ?").bind(id).first();
  const doc = await docOf(env, id);      // 30 Dec: one report closes a document until the editor has looked (then the usual number)
  if (doc && !doc.cleared && !me.banned) await env.DB.prepare("UPDATE posts SET status = 'pending', held_why = 'document: reported by a reader' WHERE id = ? AND status = 'public'").bind(id).run();
  if (r.n >= REPORTS_TO_HIDE)
    await env.DB.prepare("UPDATE posts SET status = 'pending', held_why = 'reported by readers' WHERE id = ? AND status = 'public'").bind(id).run();
  return json({ ok: true });
}

// ---------- reports of wrong AI summaries on talking points ----------
const STORY_REPORTS_TO_HIDE = 2;
async function readerId(req, env, me) {
  if (me) return "u" + me.id;
  const ip = req.headers.get("CF-Connecting-IP") || "unknown";
  const d = await crypto.subtle.digest("SHA-256", new TextEncoder().encode("kan-story:" + (env.REPORT_SALT || "khmerasian") + ":" + ip));
  return "h" + [...new Uint8Array(d)].slice(0, 12).map((b) => b.toString(16).padStart(2, "0")).join("");
}
/* "Report a mistake" on an AI summary (16 Dec, Mak + audit):
   - banned accounts cannot report;
   - a summary is hidden automatically only by 2 DIFFERENT signed-in members (not banned), or at once by an editor.
     Reports made signed out are kept and sent to the editor but never hide a summary by themselves (one person could
     count twice: once signed out, once signed in);
   - the editor gets a Telegram message at once when a summary is hidden; every report is in the hourly alert. */
async function storyReport(req, env, me, story) {
  if (me && me.banned) throw fail("this account cannot report", 403);
  const who = await readerId(req, env, me);
  const db = env.DB;
  const day = await db.prepare("SELECT COUNT(*) AS n FROM story_reports WHERE who = ? AND created > ?").bind(who, now() - DAY).first();
  if (day.n >= 20) throw fail("too many reports today", 429);
  const ins = await db.prepare("INSERT OR IGNORE INTO story_reports (story, who, created) VALUES (?, ?, ?)").bind(story, who, now()).run();
  const members = await db.prepare(`SELECT COUNT(DISTINCT r.who) AS n FROM story_reports r JOIN users u ON 'u' || u.id = r.who
      WHERE r.story = ? AND u.banned = 0`).bind(story).first();
  const f = await db.prepare("SELECT state FROM story_flags WHERE story = ?").bind(story).first();
  const editor = isEditor(me, env);
  if ((editor || members.n >= STORY_REPORTS_TO_HIDE) && (!f || f.state === "ok" || f.state === "edited")) {
    await db.prepare("INSERT INTO story_flags (story, state, updated) VALUES (?, 'hidden', ?) ON CONFLICT(story) DO UPDATE SET state = 'hidden', updated = excluded.updated").bind(story, now()).run();
    if (ins.meta && ins.meta.changes) {
      const site = env.SITE_URL || "https://taprom.com/";
      const text = `Khmer-Asian News — AI summary hidden
⚑ "Report a mistake": ${editor ? "an editor reported it" : members.n + " members reported it"}.
` +
        `Check it, then show it again or correct it (⋯ → edit):
${site}#r${story}`;
      for (const chat of String(env.EDITOR_TG_IDS || "").split(",").map((x) => x.trim()).filter(Boolean)) await tgSend(env, chat, text).catch(() => false);
    }
  }
  return json({ ok: true });
}
async function storyFlags(env) {
  const { results } = await env.DB.prepare(`SELECT r.story AS key, COUNT(*) AS reports, f.state AS state FROM story_reports r
      LEFT JOIN story_flags f ON f.story = r.story GROUP BY r.story
      UNION SELECT f.story, 0, f.state FROM story_flags f WHERE f.story NOT IN (SELECT story FROM story_reports)`).all();
  const ed = await env.DB.prepare(`SELECT s.story, s.text_km, s.text_en, t.title_km, t.title_en FROM story_edits s
      LEFT JOIN story_titles t ON t.story = s.story`).all();
  return json({ flags: results, edits: Object.fromEntries(ed.results.map((e) => [e.story,
    { km: e.text_km, en: e.text_en, tkm: e.title_km || "", ten: e.title_en || "" }])) },
    200, { "Cache-Control": "max-age=30" });
}
async function storyCheck(req, env, story) {
  const { action } = await req.clone().json().catch(() => ({}));
  const body = await req.clone().json().catch(() => ({}));
  if (!["ok", "remove", "edit", "revert", "show"].includes(action)) throw fail("action: ok, remove, edit, revert or show");
  const db = env.DB;
  if (action === "show") {                     // un-hide: back to the editor's edit if there is one, else the radar's text
    const e = await db.prepare("SELECT 1 FROM story_edits WHERE story = ?").bind(story).first();
    await db.prepare("INSERT INTO story_flags (story, state, updated) VALUES (?, ?, ?) ON CONFLICT(story) DO UPDATE SET state = excluded.state, updated = excluded.updated")
      .bind(story, e ? "edited" : "ok", now()).run();
    return json({ ok: true });
  }
  if (action === "revert" || action === "edit") await dispatch("cards.yml", env).catch(() => {});   // share cards follow the editor's words
  if (action === "revert") {                   // undo the editor's edit: the radar's own text shows again
    await db.batch([db.prepare("DELETE FROM story_edits WHERE story = ?").bind(story), db.prepare("DELETE FROM story_titles WHERE story = ?").bind(story),
      db.prepare("INSERT INTO story_flags (story, state, updated) VALUES (?, 'ok', ?) ON CONFLICT(story) DO UPDATE SET state = 'ok', updated = excluded.updated").bind(story, now())]);
    return json({ ok: true });
  }
  if (action === "edit") {                     // the editor's own title/summary replaces the AI one (6 Dec: any story, any time)
    const km = String(body.text_km || "").trim().slice(0, 2000), en = String(body.text_en || "").trim().slice(0, 2000);
    const tkm = String(body.title_km || "").replace(/\s+/g, " ").trim().slice(0, 300), ten = String(body.title_en || "").replace(/\s+/g, " ").trim().slice(0, 300);
    if (!km && !en && !tkm && !ten) throw fail("write the corrected title or summary");
    await db.prepare("INSERT INTO story_edits (story, text_km, text_en, updated) VALUES (?, ?, ?, ?) ON CONFLICT(story) DO UPDATE SET text_km = excluded.text_km, text_en = excluded.text_en, updated = excluded.updated")
      .bind(story, km, en, now()).run();
    await db.prepare("INSERT INTO story_titles (story, title_km, title_en, updated) VALUES (?, ?, ?, ?) ON CONFLICT(story) DO UPDATE SET title_km = excluded.title_km, title_en = excluded.title_en, updated = excluded.updated")
      .bind(story, tkm, ten, now()).run();
    await db.prepare("INSERT INTO story_flags (story, state, updated) VALUES (?, 'edited', ?) ON CONFLICT(story) DO UPDATE SET state = 'edited', updated = excluded.updated").bind(story, now()).run();
    await db.prepare("DELETE FROM story_reports WHERE story = ?").bind(story).run();
    return json({ ok: true });
  }
  await db.prepare("INSERT INTO story_flags (story, state, updated) VALUES (?, ?, ?) ON CONFLICT(story) DO UPDATE SET state = excluded.state, updated = excluded.updated")
    .bind(story, action === "ok" ? "ok" : "removed", now()).run();
  await db.prepare("DELETE FROM story_reports WHERE story = ?").bind(story).run();  // a new round of reports starts from 0
  return json({ ok: true });
}

// Facebook "share" links (facebook.com/share/p/…, /share/r/…, /share/v/…, fb.me/…) cannot be embedded; the post's
// real address (…/posts/…, /reel/…, /videos/…) can. Facebook often sends a server to its login page, so we try as a
// browser first and then as Facebook's own link-preview reader, which gets the redirect or the page's og:url
// (Mak, 5 Dec: shared links showed empty cards). Only the address is taken, nothing else from the page.
const FB_REAL = /^https:\/\/(www\.|m\.)?facebook\.com\/(?!share\/|login|checkpoint|sharer)[^?#]+/;
const FB_UAS = ["Mozilla/5.0 (Linux; Android 13) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Mobile Safari/537.36",
  "facebookexternalhit/1.1 (+http://www.facebook.com/externalhit_uatext.php)"];
export const isFbShare = (l) => /^https?:\/\/(www\.|m\.|web\.)?facebook\.com\/share\/|^https?:\/\/fb\.me\//.test(String(l || ""));
function fbClean(u) {
  u = u.replace(/^https:\/\/(m|web)\.facebook\.com\//, "https://www.facebook.com/").replace(/&amp;/g, "&");
  try { const x = new URL(u); for (const k of [...x.searchParams.keys()]) if (!/^(story_fbid|id|v|fbid|set)$/.test(k)) x.searchParams.delete(k); return x.toString(); }
  catch { return u; }
}
export async function facebookAddress(link, fetcher = fetch) {
  for (const ua of FB_UAS) {
    let u = link;
    for (let i = 0; i < 4; i++) {
      let r;
      try { r = await fetcher(u, { redirect: "manual", headers: { "User-Agent": ua, "Accept-Language": "en" } }); } catch { break; }
      const loc = r.headers.get("location");
      if (loc) {
        const next = new URL(loc, u).toString();
        if (FB_REAL.test(next) && !isFbShare(next)) return fbClean(next);
        if (!/facebook\.com\/share\/|fb\.me\//.test(next)) break;         // login page or elsewhere: try the next way
        u = next; continue;
      }
      if (r.status === 200) {
        const html = (await r.text()).slice(0, 300000);
        const m = html.match(/<meta[^>]+property=["']og:url["'][^>]+content=["']([^"']+)/i) || html.match(/<link[^>]+rel=["']canonical["'][^>]+href=["']([^"']+)/i);
        if (m && FB_REAL.test(fbClean(m[1])) && !isFbShare(m[1])) return fbClean(m[1]);
      }
      break;
    }
  }
  return link;
}

// Short "share" links of the other apps (13 Dec, Mak: a TikTok vt.tiktok.com link showed only "tap to view"):
// TikTok vt./vm.tiktok.com and tiktok.com/t/, Instagram /share/ and instagr.am, X t.co. Like Facebook's share links
// they hold no post number, so the server follows them to the real address (posting, then hourly, then on request).
const SHORT = /^https?:\/\/(lnkd\.in\/p\/|(vt|vm)\.tiktok\.com\/|(www\.|m\.)?tiktok\.com\/t\/|(www\.)?instagram\.com\/share\/|instagr\.am\/|t\.co\/)/;
export const isShortLink = (l) => isFbShare(l) || SHORT.test(String(l || ""));
function realOf(u) {                      // the real post address, cleaned of tracking, or null
  let x; try { x = new URL(u); } catch { return null; }
  const h = x.hostname.replace(/^(www|m)\./, "");
  let m;
  if (h.endsWith("tiktok.com")) {
    if ((m = x.pathname.match(/^\/(@[\w.-]+)\/(video|photo)\/(\d+)/))) return `https://www.tiktok.com/${m[1]}/${m[2]}/${m[3]}`;
    if ((m = x.pathname.match(/^\/v\/(\d+)/))) return `https://www.tiktok.com/@tiktok/video/${m[1]}`;
    return null;
  }
  if (h.endsWith("instagram.com")) return (m = x.pathname.match(/^\/(?:[\w.]+\/)?(p|reel|reels|tv)\/([\w-]+)/)) ? `https://www.instagram.com/${m[1] === "reels" ? "reel" : m[1]}/${m[2]}/` : null;
  if (h.endsWith("linkedin.com")) {        // 23 Dec: without LinkedIn's tracking (it names the person who shared)
    const id = linkedinId(u); if (id) return x.pathname.startsWith("/posts/") ? `https://www.linkedin.com${x.pathname.replace(/\/$/, "")}` : `https://www.linkedin.com/feed/update/urn:li:${id[0]}:${id[1]}`;
    if (/^\/(authwall|login|uas|checkpoint|signup)/.test(x.pathname)) return null;
  }
  if (SHORT.test(u) || isFbShare(u)) return null;
  return x.toString();                     // t.co → wherever it points (X post, YouTube, a website…)
}
export async function followShort(link, fetcher = fetch) {
  let u = link;
  for (let i = 0; i < 5; i++) {
    let r;
    try { r = await fetcher(u, { redirect: "manual", headers: { "User-Agent": FB_UAS[0], "Accept-Language": "en" } }); } catch { break; }
    const loc = r.headers.get("location");
    if (loc) { u = new URL(loc, u).toString(); const real = realOf(u); if (real) return real; continue; }
    if (r.status === 200) {               // some apps answer with a page: take its own address (og:url / canonical)
      const html = (await r.text()).slice(0, 300000);
      const m = html.match(/<meta[^>]+property=["']og:url["'][^>]+content=["']([^"']+)/i) || html.match(/<link[^>]+rel=["']canonical["'][^>]+href=["']([^"']+)/i);
      const real = m && realOf(m[1].replace(/&amp;/g, "&"));
      if (real) return real;
    }
    break;
  }
  return link;
}
// A Facebook POST that holds a video (13 Dec, Mak: Honey Hoeun's post showed a tall video at the left of a wide white
// frame). Facebook's video player refuses /posts/ addresses (checked: only reel/videos links play), so the reader is
// told how to share the video's own link instead. Facebook's page says og:type "video.other" for such posts.
export async function fbIsVideo(link, fetcher = fetch) {
  try {
    const r = await fetcher(link, { headers: { "User-Agent": FB_UAS[1], "Accept-Language": "en" } });
    const h = (await r.text()).slice(0, 300000);
    const m = h.match(/<meta[^>]+property=["']og:type["'][^>]+content=["']([^"']+)/i);
    return !!(m && /^video/.test(m[1]));
  } catch { return false; }
}
const FB_POST_ADDR = /facebook\.com\/(?:[^/]+\/posts\/|permalink\.php|story\.php|groups\/[^/]+\/(?:posts|permalink)\/)/;
async function videoHint(link, platform) {
  if (platform !== "facebook" || !FB_POST_ADDR.test(link || "")) return null;
  const v = await Promise.race([fbIsVideo(link), new Promise((r) => setTimeout(() => r(false), 2500))]);
  return v ? "fb_video_post" : null;
}

export async function resolveLink(link, fetcher = fetch, tries = 3, pause = 1200) {
  if (isFbShare(link)) return resolveFb(link, fetcher, tries, pause);
  if (!SHORT.test(link)) return link;
  for (let i = 0; i < tries; i++) {
    const real = await followShort(link, fetcher);
    if (real !== link) return real;
    if (i < tries - 1) await new Promise((r) => setTimeout(r, pause * (i + 1)));
  }
  return link;
}

// LinkedIn posts (23 Dec, Mak: a LinkedIn post showed only an empty "Web" card): shown with LinkedIn's official embed. It
// never tells its height, so the page needs its parts: the words, the kind of media and the picture's address (only to
// know its shape; pictures stay on LinkedIn). gone = LinkedIn itself says 404 (deleted, not public, embedding off).
export function linkedinId(l) {
  const m = String(l || "").match(/^https?:\/\/(?:[\w-]+\.)?linkedin\.com\/(?:posts\/[^?#]*?[-_]|feed\/update\/urn(?::|%3A)li(?::|%3A)|embed\/feed\/update\/urn(?::|%3A)li(?::|%3A))(activity|share|ugcPost)(?:-|:|%3A)(\d{15,22})/i);
  return m && [/^ugc/i.test(m[1]) ? "ugcPost" : m[1].toLowerCase(), m[2]];
}
export async function linkedinInfo(link, ctx = { waitUntil: (p) => p }, fetcher = fetch) {
  const id = linkedinId(link); if (!id) throw fail("not a LinkedIn post address");
  const key = new Request(`https://cache.khmerasian/li4/${id[0]}/${id[1]}`), cache = typeof caches !== "undefined" ? caches.default : null;
  const hit = cache && (await cache.match(key)); if (hit) return new Response(hit.body, hit);
  let code = 0, h = "";
  try { const r = await fetcher(`https://www.linkedin.com/embed/feed/update/urn:li:${id[0]}:${id[1]}`, { headers: { "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/140.0 Safari/537.36", "Accept-Language": "en" } });
    code = r.status || 0; if (code === 200) h = await r.text(); } catch { code = -1; }
  const a = h.includes("<article") ? h.slice(h.indexOf("<article"), h.lastIndexOf("</article>")) : "";
  const words = [...a.matchAll(/<p[^>]*data-test-id="[^"]*commentary"[^>]*>([\s\S]*?)<\/p>/g)].map((m) => unent(m[1].replace(/<br\s*\/?>/g, "\n").replace(/<a\b[^>]*>/g, "\u0001").replace(/<\/a>/g, "\u0002").replace(/<[^>]+>/g, "")).slice(0, 4000));
  const imgs = (a.match(/data-test-id="feed-images-content__list-item"/g) || []).length;
  const img = imgs === 1 ? unent((a.slice(a.indexOf("feed-images-content__list-item")).match(/data-delayed-url="(https:\/\/media\.licdn\.com\/[^"]+)"/) || [])[1] || "") : "";
  const kind = !a ? null : /data-test-id="feed-reshare-content"/.test(a) ? "reshare" : imgs ? "image" : /data-test-id="article-content"/.test(a) ? "article"
    : /<iframe/.test(a) ? "document" : /data-test-id="feed-native-video-content"/.test(a) ? "video" : /<video|video|document|poll/i.test(a.replace(/<p[^>]*commentary"[\s\S]*?<\/p>/g, "")) ? "other" : "text";
  // 25 Dec (Mak: one template for LinkedIn): what else decides the height — a video's shape, a link's title and picture, and what a
  // re-shared post holds. `own` = the person who re-shared wrote words too.
  const inner = kind !== "reshare" ? null : imgs ? "image" : /data-test-id="article-content"/.test(a) ? "article" : /<iframe/.test(a) ? "document" : /data-test-id="feed-native-video-content"/.test(a) ? "video" : "text";
  const ratio = +((a.match(/data-aspect-ratio="([\d.]+)"/) || [])[1] || 0) || null, plain = (x) => unent(String(x || "").replace(/<!--[\s\S]*?-->/g, "").replace(/<[^>]+>/g, " ")).replace(/\s+/g, " ").trim().slice(0, 300);
  const title = plain((a.match(/data-test-id="article-content__title"[^>]*>([\s\S]*?)<\/span>/) || [])[1]) || null, sub = plain((a.match(/data-test-id="article-content__subtitle"[^>]*>([\s\S]*?)<\/(?:p|span|h\d)>/) || [])[1]) || null;
  const art = (kind === "article" || inner === "article") ? unent((a.slice(a.indexOf('data-test-id="article-content"')).match(/data-delayed-url="(https:\/\/media\.licdn\.com\/[^"]+)"/) || [])[1] || "") : "";
  const lock = a.slice(0, Math.max(0, a.search(/data-test-id="[^"]*commentary"/))), org = /\bfollowers?\b/.test(plain(lock.slice(-6000)) + lock.replace(/<[^>]+>/g, " "));
  const name = org ? (lock.replace(/<!--[\s\S]*?-->/g, "").replace(/<(code|style|script|svg|icon)\b[\s\S]*?<\/\1>/g, "").split(/<[^>]+>/).map((x) => unent(x).trim()).filter(Boolean)[0] || "").slice(0, 120) : null;
  const vEnd = (kind === "video" || inner === "video") ? a.lastIndexOf("</video>") : -1, vTail = vEnd < 0 ? "" : a.slice(vEnd, a.indexOf('social-actions"', vEnd)).replace(/<(code|style|script)\b[\s\S]*?<\/\1>/g, "").replace(/<[^<>]*$/, "");
  const strip = plain(vTail) || null;                  // the grey line with a link under some videos
  const res = json({ org, name, strip, code, gone: code === 404 || code === 410, ok: !!a, kind, words, imgs, img: img || art || null, inner, own: kind === "reshare" ? /data-test-id="main-feed-activity-embed-card__commentary"/.test(a) : undefined, ratio, title, sub }, 200, { "Cache-Control": `public, max-age=${a ? 21600 : 600}` });
  if (cache) ctx.waitUntil(cache.put(key, res.clone()));
  return res;
}

// TikTok posts show TikTok's own picture + ▶ and load the heavy player only on tap (Mak, 13 Dec: "Option B").
// The picture comes from TikTok's official oEmbed and stays on TikTok's servers (like YouTube's own picture);
// answers are kept 6 hours in Cloudflare's cache (TikTok's picture addresses expire after a while).
export const TT_VIDEO = /^https:\/\/www\.tiktok\.com\/@[\w.-]+\/(video|photo)\/\d{8,25}$/;
export async function tiktokInfo(link, ctx = { waitUntil: (p) => p }, fetcher = fetch) {
  link = String(link || "").split("?")[0];
  if (!TT_VIDEO.test(link)) throw fail("not a TikTok video address");
  const key = new Request("https://cache.khmerasian/tt/" + link.split("/").pop());
  const cache = typeof caches !== "undefined" ? caches.default : null;
  const hit = cache && (await cache.match(key));
  if (hit) return new Response(hit.body, hit);          // a copy: cached answers cannot take the CORS headers
  let code = 0;
  const o = await fetcher("https://www.tiktok.com/oembed?url=" + encodeURIComponent(link), { headers: { "User-Agent": FB_UAS[0], Accept: "application/json" } })
    .then((r) => { code = r.status || 0; return r.ok ? r.json() : null; }).catch(() => { code = -1; return null; });
  // TikTok often answers servers with only its embed code: take @author + caption from the code's own text
  const sec = String((o && o.html) || "").match(/<section>([\s\S]*?)<\/section>/);
  const txt = sec ? sec[1].replace(/<a[^>]*href="[^"]*\/music\/[\s\S]*?<\/a>/g, "").replace(/<a[^>]*title="@[^"]*"[^>]*>[\s\S]*?<\/a>/, "").replace(/<[^>]+>/g, " ")
    .replace(/&amp;/g, "&").replace(/&#39;|&apos;/g, "'").replace(/&quot;/g, '"').replace(/\s+/g, " ").trim() : "";
  const au = sec && (sec[1].match(/title="@([\w.-]+)"/) || [])[1];
  if (o && !o.title && txt) o.title = txt;
  if (o && !o.author_name && au) o.author_name = au;
  const body = { code, thumb: (o && /^https:\/\//.test(o.thumbnail_url || "") && o.thumbnail_url) || null, title: String((o && o.title) || "").slice(0, 300),
    author: String((o && o.author_name) || "").slice(0, 80) };
  const res = json(body, 200, { "Cache-Control": `public, max-age=${body.thumb ? 21600 : 600}` });
  if (cache) ctx.waitUntil(cache.put(key, res.clone()));
  return res;
}

// Facebook videos as light cards (Mak, 14 Dec: "lighter package — the tap-to-play card must show a view of the story",
// e.g. a Jensen Huang video). The video's own preview picture and title are the ones Facebook gives link-preview apps
// (og:image / og:title — what Telegram shows for the same link). The picture stays on Facebook's servers: nothing is
// copied or re-hosted. Answers are kept 6 hours (Facebook's picture addresses expire after a while).
export const FB_VIDEO = /^https:\/\/(www\.|m\.|web\.)?facebook\.com\/([^?#]+\/videos?\/|reel\/|watch\/?\?v=|watch\?v=)|^https:\/\/fb\.watch\//;
const unent = (x) => String(x || "").replace(/&amp;/g, "&").replace(/&quot;/g, '"').replace(/&#039;|&#39;|&apos;/g, "'").replace(/&lt;/g, "<").replace(/&gt;/g, ">")
  .replace(/&#x([0-9a-f]+);/gi, (_, h) => String.fromCodePoint(parseInt(h, 16))).replace(/&#(\d+);/g, (_, d) => String.fromCodePoint(+d));
export function ogTags(html) {
  const o = {};
  for (const m of String(html).matchAll(/<meta\s+[^>]*>/gi)) {
    const t = m[0], k = (t.match(/(?:property|name)=["']([^"']+)["']/i) || [])[1], v = (t.match(/content=["']([^"']*)["']/i) || [])[1];
    if (k && v != null && !(k in o)) o[k.toLowerCase()] = unent(v);
  }
  return o;
}
// fresh (23 Dec, the post window's warning): a stored refusal is asked again, so a video just made Public passes at once;
// phone links (/share/r/, /share/v/) are first opened to the real address; not openable = unknown (code 0), never a refusal.
// 24 Dec: photo posts too (Phsar Thmei: the picture of a linked post)
const FB_POST = /^https:\/\/(www\.|m\.|web\.)?facebook\.com\/([^/?#]+\/(posts|photos)\/|photo(\.php)?\/?\?|permalink\.php\?|story\.php\?|groups\/[^/]+\/(posts|permalink)\/)/;
export async function facebookVideoInfo(link, ctx = { waitUntil: (p) => p }, fetcher = fetch, fresh = false, pause = 300) {
  link = String(link || "");
  if (fresh && /^https:\/\/(www\.|m\.|web\.)?facebook\.com\/share\/[rv]\//.test(link)) {
    link = await resolveFb(link, fetcher, 4, pause);   // Facebook often opens a phone link only on a later try (23 Dec: Mak was not warned)
    if (!FB_VIDEO.test(link)) return json({ code: 0, thumb: null }, 200, { "Cache-Control": "no-store" });
  }
  if (!FB_VIDEO.test(link) && !FB_POST.test(link)) throw fail("not a Facebook video address");
  const key = new Request("https://cache.khmerasian/fb2/" + encodeURIComponent(link).slice(0, 900));
  const cache = typeof caches !== "undefined" ? caches.default : null;
  const hit = cache && (await cache.match(key));
  if (hit) { if (!fresh) return new Response(hit.body, hit); const b = await hit.clone().json().catch(() => ({})); if (b.thumb) return new Response(hit.body, hit); }
  let o = {}, code = 0;
  for (const ua of [FB_UAS[1], FB_UAS[0]]) {            // Facebook's own preview reader first, then a browser
    try {
      const r = await fetcher(link, { headers: { "User-Agent": ua, "Accept-Language": "en" } });
      code = r.status || 0;
      if (r.status === 200) { o = ogTags((await r.text()).slice(0, 400000)); if (o["og:image"]) break; }
    } catch { code = -1; }
  }
  const img = o["og:image"] || "";
  const thumb = /^https:\/\/[^/]*(fbcdn\.net|facebook\.com)\//.test(img) ? img : null;   // only Facebook's own picture servers
  // "313K views · 3.9K reactions | Elon Musk says…" → "Elon Musk says…" (Facebook puts counts in front)
  const title = String(o["og:title"] || "").replace(/\s*\|\s*Facebook\s*$/i, "")
    .replace(/^(?:[\d.,]+\s*[KMB]?\s*(?:views?|reactions?|shares?|comments?|likes?)\s*·?\s*)+\|\s*/i, "").slice(0, 300);
  const body = { code, thumb, w: +o["og:image:width"] || null, h: +o["og:image:height"] || null, title: /^(facebook|log in|log into facebook)/i.test(title) ? "" : title,
    desc: String(o["og:description"] || "").slice(0, 300) };
  const res = json(body, 200, { "Cache-Control": `public, max-age=${thumb ? 21600 : 600}` });
  if (cache) ctx.waitUntil(cache.put(key, res.clone()));
  return res;
}

// ---------- reader photos / videos ("Import files", 6 Dec) ----------
// One file per post (site rule: one photo per post). Photos are made smaller and stripped of location data in the
// browser before upload. Stored in R2; served from /m/<key>. Without R2 (not enabled yet) uploads say so.
export const MEDIA_TYPES = { "image/jpeg": ["image", "jpg"], "image/png": ["image", "png"], "image/webp": ["image", "webp"],
  "video/mp4": ["video", "mp4"], "video/webm": ["video", "webm"], "video/quicktime": ["video", "mov"] };
export const MEDIA_MAX = { image: 8 * 1024 * 1024, video: 50 * 1024 * 1024 };
const UPLOADS_PER_DAY = 20;
// ---------- PDF documents of Pages (30 Dec, Mak) ----------
// Personal accounts never upload documents. A Page may, once the editor allowed it (page_docs). Order: upload (closed) → the job
// "Document check" (virus scanner + PDF rules, tools/doc_check.py) → the editor for the Page's first 3 files → public.
// Private mode: until the editor opens it (meta docs_live), only the editor can upload and no document can become public.
const DOC_MAX = 10 * 1024 * 1024, DOCS_PER_DAY = 5, DOC_FIRST = 3;
const docsLive = async (env) => ((await env.DB.prepare("SELECT v FROM meta WHERE k = 'docs_live'").first()) || {}).v === "1";
const docAllowed = async (env, pageId) => !!(await env.DB.prepare("SELECT 1 FROM page_docs WHERE page_id = ?").bind(pageId).first());
const docOf = (env, postId) => env.DB.prepare("SELECT df.* FROM uploads up JOIN doc_files df ON df.key = up.key WHERE up.post_id = ?").bind(postId).first();
async function docUpload(req, env, me, ctx) {
  const db = env.DB, q = new URL(req.url).searchParams, r = await pageRole(env, me, Number(q.get("page")) || 0);
  if (!r) throw fail("documents can be uploaded only as a Page. From your own account, paste the document's link", 403);
  if (!(await docAllowed(env, r.page.id))) throw fail("the editor has not allowed documents for this Page yet", 403);
  if (!isEditor(me, env) && !(await docsLive(env))) throw fail("documents are not open yet", 403);
  if (await pageFrozen(env, r.page.id)) throw fail("this Page is paused by the editor; it cannot post for now", 423);
  const size = Number(req.headers.get("content-length") || 0);
  if (!size || size > DOC_MAX) throw fail("PDF: 10 MB at most", 413);
  const n = await db.prepare("SELECT COUNT(*) AS n FROM doc_files WHERE page_id = ? AND created > ?").bind(r.page.id, now() - DAY).first();
  if (n.n >= DOCS_PER_DAY) throw fail(`limit: ${DOCS_PER_DAY} documents a day for one Page`, 429);
  const name = String(q.get("name") || "").replace(/\.pdf$/i, "").replace(/[\u0000-\u001f\u200e\u200f\u202a-\u202e\u2066-\u2069<>]/g, "").replace(/[_\s]+/g, " ").trim().slice(0, 120) || "PDF";
  const key = `u${me.id}/${crypto.randomUUID().replace(/-/g, "").slice(0, 20)}.pdf`;
  const obj = await env.MEDIA.put(key, req.body, { httpMetadata: { contentType: "application/pdf" }, customMetadata: { user: String(me.id) } });
  const top = obj && obj.size <= DOC_MAX ? await env.MEDIA.get(key, { range: { offset: 0, length: 8 } }) : null;
  if (!top || !/^%PDF-\d/.test(await top.text())) { if (obj) await env.MEDIA.delete(key); throw fail(obj && obj.size > DOC_MAX ? "PDF: 10 MB at most" : "this file is not a real PDF"); }
  await db.batch([db.prepare("INSERT INTO uploads (key, user_id, type, bytes, created) VALUES (?, ?, 'doc', ?, ?)").bind(key, me.id, obj.size, now()),
    db.prepare("INSERT INTO doc_files (key, page_id, user_id, name, created) VALUES (?, ?, ?, ?, ?)").bind(key, r.page.id, me.id, name, now())]);
  if (env.GH_DISPATCH_TOKEN) ctx.waitUntil(dispatch("doc-check.yml", env).catch(() => {}));
  return json({ key, type: "doc", name, bytes: obj.size }, 201);
}
// what a document post must wait for now; null = it may be public
async function docWait(env, d) {
  if (d.scan === "wait") return "document: virus check running";
  if (d.scan !== "ok") return "document refused: " + (d.why || "not safe");
  const also = d.hold && !d.approved ? " · " + d.hold.replace(/^(page check|yellow): /, "") : "";
  if (!(await docsLive(env))) return "document: private test" + also;
  const ok = await env.DB.prepare("SELECT COUNT(*) AS n FROM doc_files WHERE page_id = ? AND approved IS NOT NULL AND key != ?").bind(d.page_id, d.key).first();
  if (!d.approved && ok.n < DOC_FIRST) return `document: file ${ok.n + 1} of the first ${DOC_FIRST}, the editor checks it` + also;
  return d.approved ? null : d.hold || null;      // later files follow the Page's ordinary rule
}
// after the check: the post moves on (public, or the editor's queue) by itself
async function docSettle(env, key) {
  const db = env.DB, d = await db.prepare("SELECT df.*, up.post_id, p.status, p.held_why, p.user_id AS writer FROM doc_files df JOIN uploads up ON up.key = df.key LEFT JOIN posts p ON p.id = up.post_id WHERE df.key = ?").bind(key).first();
  if (!d || !d.post_id || d.status !== "pending" || !String(d.held_why || "").startsWith("document: virus")) return;
  const why = await docWait(env, d);
  await db.prepare("UPDATE posts SET status = ?, held_why = ? WHERE id = ? AND status = 'pending'").bind(why ? "pending" : "public", why, d.post_id).run();
  if (why && why.startsWith("page check:")) await pageTeamNote(env, { id: d.page_id, ...(await db.prepare("SELECT * FROM pages WHERE id = ?").bind(d.page_id).first()) }, d.writer, "u" + d.post_id);
  if (!why) { await db.prepare("UPDATE doc_files SET approved = ? WHERE key = ?").bind(now(), key).run(); await notify(env, d.writer, "approved", null, "u" + d.post_id, null); }
}
async function jobDocs(req, env, key) {
  if (!(await jobKeyOk(req, env))) throw fail("not allowed", 403);
  const db = env.DB;
  if (req.method === "GET" && !key) return json({ docs: (await db.prepare("SELECT key, name FROM doc_files WHERE scan = 'wait' ORDER BY created LIMIT 20").all()).results });
  const d = await db.prepare("SELECT * FROM doc_files WHERE key = ?").bind(key || "").first();
  if (!d) throw fail("not found", 404);
  if (req.method === "GET") { const o = await env.MEDIA.get(key); if (!o) throw fail("not found", 404); return new Response(o.body, { headers: { "Content-Type": "application/octet-stream", "Cache-Control": "no-store" } }); }
  const b = await req.json().catch(() => ({}));
  if (typeof b.ok !== "boolean") throw fail("ok: true or false");
  await db.prepare("UPDATE doc_files SET scan = ?, why = ?, pages = ?, links = ? WHERE key = ? AND scan = 'wait'")
    .bind(b.ok ? "ok" : "bad", b.ok ? null : String(b.why || "not safe").slice(0, 200), Number(b.pages) || null, JSON.stringify((Array.isArray(b.links) ? b.links : []).slice(0, 12).map((x) => String(x).slice(0, 80))), key).run();
  if (!b.ok) await env.MEDIA.delete(key);      // a refused file is not kept
  await docSettle(env, key);
  return json({ ok: true });
}
// the hourly timer: a check that did not come is started again; files of removed posts leave the storage
async function docsTidy(env) {
  if (await env.DB.prepare("SELECT 1 FROM doc_files WHERE scan = 'wait' AND created < ? AND created > ?").bind(now() - 600, now() - 3 * DAY).first() && env.GH_DISPATCH_TOKEN) await dispatch("doc-check.yml", env);
  const { results } = await env.DB.prepare("SELECT df.key FROM doc_files df JOIN uploads up ON up.key = df.key JOIN posts p ON p.id = up.post_id WHERE p.status = 'removed' LIMIT 50").all();
  for (const r of results) { await env.MEDIA.delete(r.key); await env.DB.batch([env.DB.prepare("DELETE FROM uploads WHERE key = ?").bind(r.key), env.DB.prepare("DELETE FROM doc_files WHERE key = ?").bind(r.key)]); }
}
export function looksLike(ct, b) {
  const at = (i, x) => [...x].every((c, k) => b[i + k] === c.charCodeAt(0));
  if (ct === "image/jpeg") return b[0] === 0xff && b[1] === 0xd8 && b[2] === 0xff;
  if (ct === "image/png") return b[0] === 0x89 && at(1, "PNG");
  if (ct === "image/webp") return at(0, "RIFF") && at(8, "WEBP");
  if (ct === "video/webm") return b[0] === 0x1a && b[1] === 0x45 && b[2] === 0xdf && b[3] === 0xa3;
  return ["ftyp", "moov", "mdat", "wide", "free", "skip"].some((x) => at(4, x));      // MP4 and MOV
}
async function upload(req, env, me, ctx) {
  if (!me) throw fail("please sign in", 401);
  if (!env.MEDIA) throw fail("file storage is not ready yet", 503);
  const ct = (req.headers.get("content-type") || "").split(";")[0].trim().toLowerCase();
  if (ct === "application/pdf") return docUpload(req, env, me, ctx);
  const t = MEDIA_TYPES[ct];
  if (!t) throw fail("only photos (JPG, PNG, WebP) or videos (MP4, WebM, MOV). For a document, paste its link");
  const size = Number(req.headers.get("content-length") || 0);
  if (!size || size > MEDIA_MAX[t[0]]) throw fail(t[0] === "image" ? "photo: 8 MB at most" : "video: 50 MB at most", 413);
  const today = await env.DB.prepare("SELECT COUNT(*) AS n FROM uploads WHERE user_id = ? AND created > ?").bind(me.id, now() - DAY).first();
  if (today.n >= UPLOADS_PER_DAY && !isEditor(me, env)) throw fail(`limit: ${UPLOADS_PER_DAY} files a day`, 429);
  const key = `u${me.id}/${crypto.randomUUID().replace(/-/g, "").slice(0, 20)}.${t[1]}`;
  const obj = await env.MEDIA.put(key, req.body, { httpMetadata: { contentType: ct, cacheControl: "public, max-age=31536000, immutable" },
    customMetadata: { user: String(me.id) } });
  if (!obj || obj.size > MEDIA_MAX[t[0]]) { if (obj) await env.MEDIA.delete(key); throw fail("file too big", 413); }
  // 30 Dec (Mak): documents are not uploaded. The file itself is looked at, not only the name it was given: a PDF or a program called ".jpg" is refused
  const top = await env.MEDIA.get(key, { range: { offset: 0, length: 16 } });
  if (!top || !looksLike(ct, new Uint8Array(await top.arrayBuffer()))) { await env.MEDIA.delete(key); throw fail("this file is not a real photo or video. For a document, paste its link"); }
  await env.DB.prepare("INSERT INTO uploads (key, user_id, type, bytes, created) VALUES (?, ?, ?, ?, ?)")
    .bind(key, me.id, t[0], obj.size, now()).run();
  return json({ key, type: t[0], url: await signedMediaURL(env, key) }, 201);
}
// 20 Dec (audit #8): files uploaded but never posted (no post, not a Page logo) are deleted after 24 hours, daily at 09:47
async function uploadsCleanup(env) {
  const { results } = await env.DB.prepare("SELECT key FROM uploads WHERE post_id IS NULL AND created < ? LIMIT 500").bind(now() - DAY).all();
  for (const r of results) {
    if (env.MEDIA) await env.MEDIA.delete(r.key);
    await env.DB.prepare("DELETE FROM uploads WHERE key = ? AND post_id IS NULL").bind(r.key).run();
    if (r.key.endsWith(".pdf")) await env.DB.prepare("DELETE FROM doc_files WHERE key = ?").bind(r.key).run();
  }
  return results.length;
}

// ---------- DEALS TEST (21 Dec, Mak): a separate test page taprom.com/deals/ — not part of the app yet ----------
const DEAL_AREAS = ["ដូនពេញ", "៧មករា", "ចំការមន", "ទួលគោក", "មានជ័យ", "ឫស្សីកែវ", "សែនសុខ", "ពោធិ៍សែនជ័យ", "ជ្រោយចង្វារ",
  "ព្រែកព្នៅ", "ច្បារអំពៅ", "បឹងកេងកង", "កំបូល", "ផ្សេងៗ"];
const DEALS_PER_DAY = 5;
const dealTxt = (v, n) => String(v ?? "").replace(/[\u0000-\u001f]/g, " ").replace(/\s+/g, " ").trim().slice(0, n);
// 24 Dec (Mak): delivery only from ៛15,000 ($3.75) of goods — a ៛2,000 dessert should not travel for ៛4,000. Below it: more pieces, or go there
// 24 Dec 21:54 (Mak: "8 is too high, let me set it up"): the smallest order is the editor's own setting. Per offer (deal_min) first;
// else for the whole Phsar (an amount in riel, 0 = no limit, the start value); $1 = ៛4,000.
const minOrder = (khr) => ({ KHR: +khr || 0, USD: (+khr || 0) / 4000 });
export function dealQty(r) {
  const amount = minOrder(r.gmin)[r.currency === "USD" ? "USD" : "KHR"];
  const min = r.min_own > 0 ? r.min_own : r.price_num > 0 ? Math.min(50, Math.max(1, Math.ceil(amount / r.price_num - 1e-9))) : 1;
  return [min, min <= 6 ? 10 : min + 5];
}
async function dealOut(env, r, showPending) {
  const photo = r.photo ? (r.status === "live" ? `/m/${r.photo}` : (showPending ? await signedMediaURL(env, r.photo) : null)) : null;
  return { id: r.id, kind: r.kind, title: r.title, price: r.price, old_price: r.old_price, area: r.area, place: r.place, hours: r.hours,
    // the number of a shop that has not agreed yet is for the editor only
    orders_tg: r.link_owner !== "other" || r.agreed || showPending ? r.orders_tg : null, phone: r.link_owner !== "other" || r.agreed || showPending ? r.phone : null, photo, status: r.status, created: r.created, expires: r.expires,
    media_type: r.media_type || "image", link: r.link || null, lat: r.lat ?? null, lon: r.lon ?? null,
    price_num: r.price_num ?? null, currency: r.currency || null,
    // 24 Dec (Mak): a linked post may be somebody else's (a food reviewer) → credit, and no orders before the seller agrees
    link_owner: r.link_owner || (r.link ? "own" : null), link_by: r.link_by || null, shop_name: r.shop_name || null, agreed: r.link_owner !== "other" || !!r.agreed,
    checked: r.checked || r.created, can_order: r.price_num > 0 && (r.link_owner !== "other" || !!r.agreed), min_own: r.min_own || null, min_qty: dealQty(r)[0], max_qty: dealQty(r)[1],
    map_url: r.map_url || null, has_contact: !!(r.phone || r.orders_tg),
    seller: { id: r.user_id, name: r.name, username: r.username || null, photo: r.uphoto || null }, shop: dealShop(r) };
}
const DEAL_SQL = `SELECT d.*, u.name, u.username, u.photo AS uphoto, x.media_type, x.link, x.lat, x.lon, x.price_num, x.currency,
    k.link_owner, k.link_by, k.shop_name, k.agreed, k.checked, k.map_url,
    (SELECT min_qty FROM deal_min WHERE deal_id = d.id) AS min_own, (SELECT v FROM bot_settings WHERE k = 'phsar_min_khr') AS gmin,
    pg.id AS pg_id, pg.name_km AS pg_name, pg.name_en AS pg_name_en, pg.logo AS pg_logo, pg.handle AS pg_handle, pg.kind AS pg_kind
  FROM deals d JOIN users u ON u.id = d.user_id LEFT JOIN deal_more x ON x.deal_id = d.id LEFT JOIN deal_link k ON k.deal_id = d.id
  LEFT JOIN deal_page dp ON dp.deal_id = d.id LEFT JOIN pages pg ON pg.id = dp.page_id AND pg.status = 'live'`;
// 22 Dec (Mak): the shop a deal belongs to — the member's Page (name, logo) or, without a Page, the seller themself
const dealShop = (r) => r.pg_id ? { type: "page", slug: "p" + r.pg_id, name: r.pg_name, name_en: r.pg_name_en || "", logo: r.pg_logo ? `/m/${r.pg_logo}` : null,
  handle: r.pg_handle, kind: r.pg_kind } : { type: "seller", slug: "s" + r.user_id, name: r.name, logo: r.uphoto || null, handle: r.username || null };
const dealsWaiting = async (env) => (await env.DB.prepare("SELECT COUNT(*) AS n FROM deals d JOIN users u ON u.id = d.user_id WHERE d.status = 'pending' AND u.banned = 0").first()).n;
// 24 Dec 23:50 (Mak): Moderation → «សំណើផ្សារថ្មី»: the same waiting offers as Phsar's own tab, oldest first, with what the editor needs to
// know about the seller (first offer? shown / declined before). Approve and decline = POST /api/deals/<id>, as in Phsar.
async function modDeals(env) {
  const db = env.DB, rows = (await db.prepare(`${DEAL_SQL} WHERE d.status = 'pending' AND u.banned = 0 ORDER BY d.id ASC LIMIT 100`).all()).results, out = [];
  for (const r of rows) {
    const h = await db.prepare(`SELECT (SELECT created FROM users WHERE id = ?1) AS joined, SUM(CASE WHEN d.status IN ('live','paused','sold') THEN 1 ELSE 0 END) AS shown,
        SUM(CASE WHEN d.status = 'removed' THEN 1 ELSE 0 END) AS declined FROM deals d WHERE d.user_id = ?1 AND d.id <> ?2`).bind(r.user_id, r.id).first();
    const n = await db.prepare("SELECT action, reason FROM deal_admin WHERE deal_id = ?").bind(r.id).first();
    const why = n && (n.action === "edit_live" || n.action === "resend") ? n.action : "new";
    out.push({ ...(await dealOut(env, r, true)), why, before: why === "resend" ? n.reason : null,
      seller_joined: h.joined, seller_shown: h.shown || 0, seller_declined: h.declined || 0, seller_new: !h.shown && why !== "edit_live" });
  }
  return json({ deals: out }, 200, { "Cache-Control": "no-store" });
}
// how many requests wait for the editor, by tab (orders are not here: they belong to the Order Desk)
async function modCounts(env) {
  const c = await env.DB.prepare(`SELECT (SELECT COUNT(*) FROM posts p JOIN users u ON u.id = p.user_id WHERE p.status = 'pending' AND u.banned = 0 AND IFNULL(p.held_why, '') NOT LIKE 'page check:%') AS posts,
      (SELECT COUNT(*) FROM comments c JOIN users u ON u.id = c.user_id WHERE c.status = 'pending' AND u.banned = 0 AND IFNULL(c.held_why, '') NOT LIKE 'page check:%') AS comments,
      (SELECT COUNT(*) FROM badge_requests WHERE status = 'pending') AS badges, (SELECT COUNT(*) FROM pages WHERE status = 'pending') AS pages,
      (SELECT COUNT(*) FROM chat_reports WHERE status = 'open') + (SELECT COUNT(*) FROM messages WHERE status = 'held') AS chats`).first();
  c.deals = await dealsWaiting(env);
  return json({ ...c, total: c.posts + c.comments + c.badges + c.pages + c.chats + c.deals }, 200, { "Cache-Control": "no-store" });
}
async function dealsList(url, env, me) {
  const ed = isEditor(me, env), which = url.searchParams.get("which") || "live", db = env.DB;
  let rows;
  if (which === "review" && ed) rows = (await db.prepare(`${DEAL_SQL} WHERE d.status = 'pending' AND u.banned = 0 ORDER BY d.id DESC LIMIT 100`).all()).results;
  else if (which === "all" && ed) rows = (await db.prepare(`${DEAL_SQL} WHERE d.status <> 'deleted' ORDER BY d.id DESC LIMIT 300`).all()).results;     // 24 Dec: «គ្រប់គ្រង»
  else if (which === "mine" && me) rows = (await db.prepare(`${DEAL_SQL} WHERE d.status <> 'deleted' AND ${DEAL_MINE} ORDER BY d.id DESC LIMIT 100`).bind(me.id).all()).results;
  else if (url.searchParams.get("shop")) return dealShopList(url.searchParams.get("shop"), env, me, ed);
  else rows = (await db.prepare(`${DEAL_SQL} WHERE d.status = 'live' AND d.expires > ? AND u.banned = 0 ORDER BY d.id DESC LIMIT 200`).bind(now()).all()).results;
  const mine = me ? new Set((await db.prepare(`SELECT d.id FROM deals d WHERE d.status <> 'deleted' AND ${DEAL_MINE}`).bind(me.id).all()).results.map((x) => x.id)) : new Set();
  const out = [];
  for (const r of rows) { const o = await dealOut(env, r, ed || mine.has(r.id)); if (mine.has(r.id)) o.mine = true; out.push(o); }
  if (me && (ed || mine.size) && out.length) {          // numbers and notes: only for the editor and those who manage the offer
    const by = {}, note = {};
    for (const x of (await db.prepare("SELECT deal_id, kind, SUM(n) AS n FROM deal_taps GROUP BY deal_id, kind").all()).results) (by[x.deal_id] ||= {})[x.kind] = x.n;
    for (const x of (await db.prepare("SELECT a.*, u.name FROM deal_admin a LEFT JOIN users u ON u.id = a.by_user").all()).results) note[x.deal_id] = { reason: x.reason, action: x.action, by: x.name, at: x.at };
    for (const o of out) if (ed || o.mine) { o.taps = by[o.id] || {}; o.note = note[o.id] || null; }
  }
  const waiting = ed ? await dealsWaiting(env) : undefined;
  return json({ deals: out, areas: DEAL_AREAS, editor: ed, waiting, bot: await botGet(env, "bot_username"), delivery: DELIVERY, min_order: minOrder(await botGet(env, "phsar_min_khr")) }, 200, { "Cache-Control": which === "live" && !me ? "max-age=20" : "no-store" });
}
// one shop: a Page (p<id>) or a seller without a Page (s<user id>) — its live deals, newest first
async function dealShopList(slug, env, me, ed) {
  let shop = null, rows = [];
  const pm = /^p(\d{1,9})$/.exec(slug), sm = /^s(\d{1,12})$/.exec(slug);
  if (pm) {
    const pg = await livePage(env, slug); if (!pg) throw fail("this shop was not found", 404);
    shop = { ...pageOut(pg), type: "page", name: pg.name_km };
    rows = (await env.DB.prepare(`${DEAL_SQL} WHERE dp.page_id = ? AND d.status = 'live' AND d.expires > ? AND u.banned = 0 ORDER BY d.id DESC LIMIT 100`).bind(pg.id, now()).all()).results;
  } else if (sm) {
    const u = await env.DB.prepare("SELECT id, name, username, photo, banned, created FROM users WHERE id = ?").bind(+sm[1]).first();
    if (!u || u.banned) throw fail("this shop was not found", 404);
    shop = { type: "seller", slug, name: u.name, logo: u.photo || null, handle: u.username || null, since: u.created };
    rows = (await env.DB.prepare(`${DEAL_SQL} WHERE d.user_id = ? AND dp.page_id IS NULL AND d.status = 'live' AND d.expires > ? ORDER BY d.id DESC LIMIT 100`).bind(u.id, now()).all()).results;
  } else throw fail("this shop was not found", 404);
  const out = [];
  for (const r of rows) out.push(await dealOut(env, r, false));
  return json({ shop, deals: out, areas: DEAL_AREAS, editor: ed, bot: await botGet(env, "bot_username"), delivery: DELIVERY, min_order: minOrder(await botGet(env, "phsar_min_khr")) }, 200, { "Cache-Control": "max-age=20" });
}
// 24 Dec 17:10 (Mak): posting management. was = the offer being edited (null = a new one); the same rules for both.
const isPostLink = (l) => FB_VIDEO.test(l) || FB_POST.test(l) || isShortLink(l) || /tiktok\.com\/.*\/(video|photo)\/\d+/.test(l) || /youtu\.be\/[\w-]{11}|youtube\.com\/(watch\?|shorts\/|live\/|embed\/)/.test(l)
  || /instagram\.com\/([\w.]+\/)?(p|reels?|tv)\//.test(l) || /t\.me\/(s\/)?\w+\/\d+/.test(l);
async function dealCheck(b, env, me, was) {
  const fmtMoney = (n, c) => c === "USD" ? "$" + (+n).toLocaleString("en-US", { maximumFractionDigits: 2 }) : "៛" + Math.round(+n).toLocaleString("en-US");
  const title = dealTxt(b.title, 80);
  const price = b.price_num ? fmtMoney(b.price_num, b.currency === "USD" ? "USD" : "KHR") : dealTxt(b.price, 30);
  const old = b.old_price_num ? fmtMoney(b.old_price_num, b.currency === "USD" ? "USD" : "KHR") : (dealTxt(b.old_price, 30) || null);
  const area = DEAL_AREAS.includes(b.area) ? b.area : null, place = dealTxt(b.place, 80), hours = dealTxt(b.hours, 40) || null;
  const tg = dealTxt(b.orders_tg, 40).replace(/^@|^https?:\/\/t\.me\//i, "") || null, phone = dealTxt(b.phone, 20).replace(/[^\d+ ]/g, "") || null;
  const kind = b.kind === "shop" ? "shop" : "street", days = Math.min(30, Math.max(1, Math.round(+b.days) || 1));   // 22 Dec: 1–30 days
  // 22 Dec: optional link to the seller's own post; exact place; price as a number for order totals
  let link = dealTxt(b.link, 300) || null;
  if (link && !/^https:\/\/([a-z0-9-]+\.)*(facebook\.com|fb\.watch|fb\.me|tiktok\.com|instagram\.com|youtube\.com|youtu\.be|t\.me)\//i.test(link))
    throw fail("the link must be a Facebook, TikTok, Instagram, YouTube or Telegram post (https://…)");
  if (link && isShortLink(link) && !(was && was.link === link)) link = await resolveLink(link).catch(() => link);   // 24 Dec: phone links → the real post, so it can open here
  const linkOwner = !link ? null : b.link_owner === "other" ? "other" : "own", linkBy = linkOwner === "other" ? dealTxt(b.link_by, 60) || null : null;
  const shopName = linkOwner === "other" ? dealTxt(b.shop_name, 60) || null : null;
  if (linkOwner === "other" && !linkBy) throw fail("write whose post it is (for the credit)");
  if (linkOwner === "other" && !shopName) throw fail("write the name of the shop or seller");
  const mapUrl = b.map_url && GMAPS.test(String(b.map_url)) ? String(b.map_url).slice(0, 400) : null;
  // only the editor may say that the seller agreed; an edit keeps it while the shop stays the same
  const agreed = linkOwner !== "other" ? 0 : isEditor(me, env) && b.agreed !== undefined ? (b.agreed ? 1 : 0) : was && was.agreed && was.shop_name === shopName ? 1 : 0;
  const lat = b.lat === "" || b.lat == null ? null : +b.lat, lon = b.lon === "" || b.lon == null ? null : +b.lon;
  if ((lat !== null || lon !== null) && !(lat >= 9.5 && lat <= 15 && lon >= 102 && lon <= 108)) throw fail("the map location must be in Cambodia");
  const currency = b.currency === "USD" ? "USD" : "KHR", priceNum = +b.price_num;
  if (!(priceNum > 0 && priceNum <= (currency === "USD" ? 10000 : 40000000))) throw fail("write today's price as a number");
  if ([...title].length < 2) throw fail("write what you sell");
  if (!price) throw fail("write today's price");
  if (!area || [...place].length < 2) throw fail("choose the district and write the place");
  if (tg && !/^[A-Za-z][A-Za-z0-9_]{4,31}$/.test(tg)) throw fail("the Telegram username is not valid (5–32 letters, numbers or _)");
  if (!tg && !phone && (linkOwner !== "other" || agreed)) throw fail("give a Telegram username or a phone number for orders");
  if (/https?:|www\./i.test(title + place + (hours || "") + (linkBy || "") + (shopName || ""))) throw fail("links are not allowed in a deal");
  const red = pageLight({ text: `${title} ${place} ${shopName || ""}` }, { site: "x" });
  if (red.light === "red") throw fail("this cannot be posted here (" + red.why + ")", 422);
  const db = env.DB;
  const today = was ? { n: 0 } : await db.prepare("SELECT COUNT(*) AS n FROM deals WHERE user_id = ? AND created > ?").bind(me.id, now() - DAY).first();
  if (today.n >= DEALS_PER_DAY && !isEditor(me, env)) throw fail(`limit: ${DEALS_PER_DAY} deals a day`, 429);
  const media = b.media_key ? await db.prepare("SELECT * FROM uploads WHERE key = ? AND user_id = ? AND post_id IS NULL")
    .bind(String(b.media_key), me.id).first() : null;
  if (b.media_key && !media) throw fail("the photo was not found, add it again");
  const keeps = !!(was && was.photo && !b.media_remove);
  if (!media && !keeps && link && !isPostLink(link)) throw fail("this link is a page, not a post — add a photo, or the link of one post");
  if (!media && !keeps && !link) throw fail("add a photo or video, or the link of a post");   // 24 Dec: the link alone is enough
  return { title, price, old, area, place, hours, tg, phone, kind, days, link, lat, lon, currency, priceNum, linkOwner, linkBy, shopName, agreed, mapUrl, media, keeps };
}
async function dealCreate(req, env, me) {
  if (!me.adult) throw fail("please confirm you are 18 or older", 428);
  const b = await req.json().catch(() => ({})), db = env.DB;
  const { title, price, old, area, place, hours, tg, phone, kind, days, link, lat, lon, currency, priceNum, linkOwner, linkBy, shopName, agreed, mapUrl, media } = await dealCheck(b, env, me, null);
  let pageId = null;                                     // 22 Dec: post as my Page (owner or admin)
  if (b.page) {
    const pg = await livePage(env, String(b.page));
    const mine = pg && (pg.owner === me.id || await db.prepare("SELECT 1 FROM page_admins WHERE page_id = ? AND user_id = ?").bind(pg.id, me.id).first());
    if (!mine) throw fail("you can only post as a Page you run", 403);
    pageId = pg.id;
  }
  const status = isEditor(me, env) && !b.hold ? "live" : "pending";   // 24 Dec: the editor may also keep it for a check first
  const r = await db.prepare(`INSERT INTO deals (user_id, kind, title, price, old_price, area, place, hours, orders_tg, phone, photo, status, created, expires)
      VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)`).bind(me.id, kind, title, price, old, area, place, hours, tg, phone, media ? media.key : null, status, now(), now() + days * DAY).run();
  const id = r.meta.last_row_id;
  if (media) await db.prepare("UPDATE uploads SET post_id = ? WHERE key = ?").bind(-id, media.key).run();
  await db.prepare("INSERT INTO deal_more (deal_id, media_type, link, lat, lon, price_num, currency) VALUES (?, ?, ?, ?, ?, ?, ?)")
    .bind(id, media ? (media.type === "video" ? "video" : "image") : null, link, lat, lon, priceNum, currency).run();
  await db.prepare("INSERT INTO deal_link (deal_id, link_owner, link_by, shop_name, agreed, checked, map_url) VALUES (?, ?, ?, ?, ?, ?, ?)").bind(id, linkOwner, linkBy, shopName, agreed, now(), mapUrl).run();
  await dealMin(env, me, id, b.min_qty);
  if (pageId) await db.prepare("INSERT INTO deal_page (deal_id, page_id) VALUES (?, ?)").bind(id, pageId).run();
  if (status === "pending" && !isEditor(me, env)) {
    const site = env.SITE_URL || "https://taprom.com/";
    const text = `Taprom Phsar — 🛒 an offer waits for you\n${title} · ${price}\n${area} · ${place}\nby ${me.name}${me.username ? " @" + me.username : ""}\nOpen: ${site}#mod-deals`;
    for (const chat of String(env.EDITOR_TG_IDS || "").split(",").map((x) => x.trim()).filter(Boolean)) await tgSend(env, chat, text).catch(() => false);
  }
  const row = await db.prepare(`${DEAL_SQL} WHERE d.id = ?`).bind(id).first();
  return json({ deal: await dealOut(env, row, true) }, 201);
}
// 24 Dec: how many people tap «ផ្លូវទៅ», order or play — numbers only (no person, no address), per day
async function dealTap(req, env, id) {
  const k = (await req.json().catch(() => ({}))).k;
  if (!["map", "order", "play", "tg"].includes(k)) throw fail("unknown tap");
  await env.DB.prepare(`INSERT INTO deal_taps (deal_id, day, kind, n) SELECT id, ?2, ?3, 1 FROM deals WHERE id = ?1 AND status = 'live'
    ON CONFLICT(deal_id, day, kind) DO UPDATE SET n = n + 1`).bind(id, new Date(Date.now() + 7 * 3600e3).toISOString().slice(0, 10), k).run();
  return json({ ok: true });
}
// 24 Dec: a Google Maps link (also the short maps.app.goo.gl from a shop's post) → LAT, LON
export function mapLatLon(u) {
  let t = String(u || ""); try { t = decodeURIComponent(t); } catch {}
  const m = t.match(/!3d(-?\d{1,2}\.\d+)!4d(-?\d{2,3}\.\d+)/) || t.match(/[?&](?:q|query|ll|destination)=(-?\d{1,2}\.\d+),\s*\+?(-?\d{2,3}\.\d+)/) || t.match(/@(-?\d{1,2}\.\d+),(-?\d{2,3}\.\d+)/)
    || t.match(/\/(?:search|place)\/(-?\d{1,2}\.\d+),\s*\+?(-?\d{2,3}\.\d+)/);
  return m && +m[1] >= 9.5 && +m[1] <= 15 && +m[2] >= 102 && +m[2] <= 108 ? [+m[1], +m[2]] : null;
}
const GMAPS = /^https:\/\/(maps\.app\.goo\.gl\/|goo\.gl\/maps\/|(www\.|maps\.)?google\.com(\.kh)?\/maps|maps\.google\.com(\.kh)?[\/?])/;
export async function mapLink(link, fetcher = fetch) {
  const G = GMAPS;
  let u = String(link || "").slice(0, 600);
  if (!G.test(u)) throw fail("not a Google Maps link");
  for (let i = 0; i < 4; i++) {
    const ll = mapLatLon(u); if (ll) return json({ lat: ll[0], lon: ll[1] });
    let r; try { r = await fetcher(u, { redirect: "manual", headers: { "User-Agent": FB_UAS[0], "Accept-Language": "en" } }); } catch { break; }
    const loc = r.headers.get("location"); if (!loc) break;
    u = new URL(loc, u).toString(); const c = u.match(/[?&]continue=([^&]+)/); if (c && /consent\./.test(u)) u = decodeURIComponent(c[1]);
    if (!G.test(u)) break;
    const name = u.match(/[?&]q=([^&]{3,})/);           // the phone app's link: only the place's name → the link itself is kept
    if (name && /[?&]ftid=/.test(u)) { let n = name[1].replace(/\+/g, " "); try { n = decodeURIComponent(n); } catch {} return json({ lat: null, lon: null, name: n.slice(0, 160) }); }
  }
  return json({ lat: null, lon: null });
}
// who may manage an offer: the member who posted it, and the owner and admins of the Page it was posted as
const DEAL_MINE = `(d.user_id = ?1 OR EXISTS (SELECT 1 FROM deal_page q JOIN pages g ON g.id = q.page_id WHERE q.deal_id = d.id
  AND (g.owner = ?1 OR EXISTS (SELECT 1 FROM page_admins a WHERE a.page_id = g.id AND a.user_id = ?1))))`;
const dealTell = (env, text) => Promise.all(String(env.EDITOR_TG_IDS || "").split(",").map((x) => x.trim()).filter(Boolean).map((c) => tgSend(env, c, text).catch(() => false)));
const dealNote = (env, id, me, action, reason) => env.DB.prepare(`INSERT INTO deal_admin (deal_id, reason, action, by_user, at) VALUES (?1, ?2, ?3, ?4, ?5)
  ON CONFLICT(deal_id) DO UPDATE SET reason = ?2, action = ?3, by_user = ?4, at = ?5`).bind(id, reason || null, action, me.id, now()).run();
async function dealMin(env, me, id, v) {                  // only the editor; "" = follow the setting of the whole Phsar
  if (v === undefined || !isEditor(me, env)) return;
  const n = Math.round(+v);
  if (v === "" || v === null) await env.DB.prepare("DELETE FROM deal_min WHERE deal_id = ?").bind(id).run();
  else if (n >= 1 && n <= 50) await env.DB.prepare("INSERT INTO deal_min (deal_id, min_qty) VALUES (?1, ?2) ON CONFLICT(deal_id) DO UPDATE SET min_qty = ?2").bind(id, n).run();
  else throw fail("the smallest number is 1–50");
}
async function dealSettings(req, env, me) {
  if (!isEditor(me, env)) throw fail("editors only", 403);
  const b = await req.json().catch(() => ({})), v = Math.round(+b.min_khr);
  if (!(v >= 0 && v <= 200000)) throw fail("0–200,000 riel");
  await botSet(env, "phsar_min_khr", v);
  return json({ ok: true, min_order: minOrder(v) });
}
async function dealFile(env, key) {                      // a photo or video that no offer uses any more leaves the storage
  if (!key) return;
  if (env.MEDIA) await env.MEDIA.delete(key).catch(() => {});
  await env.DB.prepare("DELETE FROM uploads WHERE key = ? AND post_id < 0").bind(key).run();
}
async function dealAction(req, env, me, id) {
  const b = await req.json().catch(() => ({})), db = env.DB, site = env.SITE_URL || "https://taprom.com/";
  const d = await db.prepare(`${DEAL_SQL} WHERE d.id = ?`).bind(id).first();
  if (!d || d.status === "deleted") throw fail("not found", 404);
  const ed = isEditor(me, env), own = !!(await db.prepare(`SELECT 1 FROM deals d WHERE d.id = ?2 AND ${DEAL_MINE}`).bind(me.id, id).first());
  const OWN = ["edit", "pause", "resume", "renew", "sold", "remove", "delete", "checked"];
  if (!(ed ? [...OWN, "approve", "reject", "agree", "unagree"] : own ? OWN : []).includes(b.action)) throw fail("not allowed", 403);
  const tgId = (await db.prepare("SELECT tg_id FROM users WHERE id = ?").bind(d.user_id).first())?.tg_id;
  const set = (st, exp) => db.prepare("UPDATE deals SET status = ?, expires = ? WHERE id = ?").bind(st, exp || d.expires, id).run();
  if (b.action === "edit") return dealEdit(b, env, me, d, ed);
  if (["checked", "agree", "unagree"].includes(b.action)) {   // 24 Dec: price/hours still right today · the shop agreed to take orders
    if (b.action === "agree") {
      const ph = dealTxt(b.phone, 20).replace(/[^\d+ ]/g, "");
      if (ph) await db.prepare("UPDATE deals SET phone = ? WHERE id = ?").bind(ph, id).run();
      else if (!d.phone && !d.orders_tg) throw fail("write the seller's phone number first", 409);
    }
    await db.prepare(`INSERT INTO deal_link (deal_id, agreed, checked) VALUES (?1, ?2, ?3) ON CONFLICT(deal_id) DO UPDATE SET ${b.action === "checked" ? "checked = ?3" : "agreed = ?2"}`)
      .bind(id, b.action === "agree" ? 1 : 0, now()).run();
    return json({ ok: true });
  }
  if (b.action === "delete") {                           // for good: contacts and files go; the row stays only for the finished orders
    const n = (await db.prepare("SELECT COUNT(*) AS n FROM orders WHERE deal_id = ? AND status NOT IN ('done','cancelled')").bind(id).first()).n;
    if (n) throw fail(`${n} open order(s): finish or cancel them on the Order Desk first`, 409);
    await db.prepare("UPDATE deals SET status = 'deleted', photo = NULL, phone = NULL, orders_tg = NULL WHERE id = ?").bind(id).run();
    await dealFile(env, d.photo);
    await db.prepare("DELETE FROM deal_taps WHERE deal_id = ?").bind(id).run();
    await dealNote(env, id, me, "delete");
    return json({ ok: true, status: "deleted" });
  }
  const from = { approve: ["pending", "removed"], reject: ["pending", "live", "paused", "sold"], remove: ["pending", "live", "paused", "sold"], pause: ["live"], sold: ["live", "paused"],
    resume: ["paused", "sold"], renew: ["live", "paused", "sold"] }[b.action];
  if (b.waiting && d.status !== "pending") throw fail("already decided", 409);      // Moderation: another editor was first
  if (!from.includes(d.status)) throw fail("this is not possible now (" + d.status + ")", 409);
  const status = { approve: "live", reject: "removed", remove: "removed", sold: "sold", pause: "paused", resume: "live", renew: "live" }[b.action];
  const days = Math.min(30, Math.max(1, Math.round(+b.days) || 30));
  const exp = b.action === "renew" || (status === "live" && d.expires <= now()) ? now() + days * DAY : d.expires;
  await set(status, exp);
  const reason = b.action === "reject" ? dealTxt(b.reason, 200) || null : null;
  await dealNote(env, id, me, b.action, reason);
  if (["approve", "reject"].includes(b.action) && d.user_id !== me.id)      // also in the bell: a Telegram message may not reach the seller
    await notify(env, d.user_id, b.action === "approve" ? "offer_ok" : "offer_no", null, null, d.title + (reason ? " — " + reason : ""));
  if (b.action === "approve" && tgId && d.user_id !== me.id)
    await tgSend(env, tgId, `តាព្រហ្ម — ការផ្តល់ជូនរបស់អ្នកបានបង្ហាញហើយ ✅\n${d.title} · ${d.price}\n${site}deals/#d${id}`).catch(() => false);
  if (b.action === "reject" && tgId && d.user_id !== me.id)
    await tgSend(env, tgId, `តាព្រហ្ម — ការផ្តល់ជូននេះមិនត្រូវបានបង្ហាញទេ\n${d.title} · ${d.price}${reason ? "\nមូលហេតុ៖ " + reason : ""}\nអ្នកអាចកែសម្រួល ហើយផ្ញើម្ដងទៀត៖ ${site}deals/#mine`).catch(() => false);
  return json({ ok: true, status, expires: exp });
}
// Edit: price, hours, place and days show at once. A member's change of the words, the photo, the link or the shop of an offer
// that was already approved is checked again (the same idea as the Pages' traffic light); the editor's edits show at once.
async function dealEdit(b, env, me, d, ed) {
  const db = env.DB, v = await dealCheck(b, env, me, d);
  const newFile = v.media ? v.media.key : null, photo = newFile || (v.keeps ? d.photo : null);
  const big = d.title !== v.title || d.kind !== v.kind || (d.photo || null) !== photo || (d.link || null) !== v.link || (d.shop_name || null) !== v.shopName || (d.link_by || null) !== v.linkBy;
  const status = ed ? d.status : d.status === "removed" || (big && d.status !== "pending") ? "pending" : d.status;
  const exp = b.days ? now() + v.days * DAY : d.expires;
  await db.batch([
    db.prepare("UPDATE deals SET kind = ?, title = ?, price = ?, old_price = ?, area = ?, place = ?, hours = ?, orders_tg = ?, phone = ?, photo = ?, status = ?, expires = ? WHERE id = ?")
      .bind(v.kind, v.title, v.price, v.old, v.area, v.place, v.hours, v.tg, v.phone, photo, status, exp, d.id),
    db.prepare(`INSERT INTO deal_more (deal_id, media_type, link, lat, lon, price_num, currency) VALUES (?1, ?2, ?3, ?4, ?5, ?6, ?7) ON CONFLICT(deal_id) DO UPDATE SET
      media_type = ?2, link = ?3, lat = ?4, lon = ?5, price_num = ?6, currency = ?7`)
      .bind(d.id, v.media ? (v.media.type === "video" ? "video" : "image") : photo ? d.media_type : null, v.link, v.lat, v.lon, v.priceNum, v.currency),
    db.prepare(`INSERT INTO deal_link (deal_id, link_owner, link_by, shop_name, agreed, checked, map_url) VALUES (?1, ?2, ?3, ?4, ?5, ?6, ?7) ON CONFLICT(deal_id) DO UPDATE SET
      link_owner = ?2, link_by = ?3, shop_name = ?4, agreed = ?5, checked = ?6, map_url = ?7`).bind(d.id, v.linkOwner, v.linkBy, v.shopName, v.agreed, now(), v.mapUrl),
  ]);
  if (newFile) await db.prepare("UPDATE uploads SET post_id = ? WHERE key = ?").bind(-d.id, newFile).run();
  if (d.photo && d.photo !== photo) await dealFile(env, d.photo);
  await dealMin(env, me, d.id, b.min_qty);
  const turned = status === "pending" && d.status === "removed";   // declined, corrected and sent again: the editor still sees the reason he gave
  const old = d.status === "pending" || turned ? await db.prepare("SELECT action, reason FROM deal_admin WHERE deal_id = ?").bind(d.id).first() : null;
  await dealNote(env, d.id, me, turned ? "resend" : status === "pending" && d.status !== "pending" ? "edit_live" : old && ["resend", "edit_live"].includes(old.action) ? old.action : "edit", old && (turned || old.action === "resend") ? old.reason : null);
  if (status === "pending" && d.status !== "pending" && !ed) await dealTell(env, `Taprom Phsar — ✏️ an edited offer waits for you\n${v.title} · ${v.price}\nby ${me.name}\nOpen: ${env.SITE_URL || "https://taprom.com/"}#mod-deals`);
  const row = await db.prepare(`${DEAL_SQL} WHERE d.id = ?`).bind(d.id).first();
  return json({ deal: await dealOut(env, row, true), status });
}

// ---------- DEALS ORDERS (22 Dec, Mak): every order → ONE order desk (private Telegram group + web desk) → the seller ----------
// The order bot is a separate Telegram bot (secret ORDER_BOT_TOKEN, Mak made it in BotFather). Without it, orders still
// save and show on the web desk; the Telegram parts switch on by themselves once the secret exists.
const DELIVERY = { USD: 1, KHR: 4000 };          // flat delivery: $1, or ៛4,000 (Mak: fixed ៛4,000 = $1)
const ORDERS_PER_HOUR = 10;
const money = (n, c) => c === "USD" ? "$" + (+n).toLocaleString("en-US", { maximumFractionDigits: 2 }) : "៛" + Math.round(+n).toLocaleString("en-US");
async function botCall(env, method, body) {
  if (!env.ORDER_BOT_TOKEN) return null;
  try {
    const r = await fetch(`https://api.telegram.org/bot${env.ORDER_BOT_TOKEN}/${method}`, { method: "POST",
      headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) });
    return await r.json();
  } catch (e) { console.log("order bot", method, e); return null; }
}
const botGet = async (env, k) => (await env.DB.prepare("SELECT v FROM bot_settings WHERE k = ?").bind(k).first())?.v || null;
const botSet = (env, k, v) => env.DB.prepare("INSERT INTO bot_settings (k, v) VALUES (?, ?) ON CONFLICT(k) DO UPDATE SET v = excluded.v").bind(k, String(v)).run();
// a Telegram Mini App's initData, checked with the order bot's token → the buyer's Telegram id
async function webAppUser(env, initData) {
  if (!initData || !env.ORDER_BOT_TOKEN) return null;
  try {
    const qs = new URLSearchParams(initData), hash = qs.get("hash"); qs.delete("hash");
    const check = [...qs.entries()].map(([k, v]) => `${k}=${v}`).sort().join("\n");
    const enc = new TextEncoder();
    const k1 = await crypto.subtle.importKey("raw", enc.encode("WebAppData"), { name: "HMAC", hash: "SHA-256" }, false, ["sign"]);
    const secret = await crypto.subtle.sign("HMAC", k1, enc.encode(env.ORDER_BOT_TOKEN));
    const k2 = await crypto.subtle.importKey("raw", secret, { name: "HMAC", hash: "SHA-256" }, false, ["sign"]);
    const sig = [...new Uint8Array(await crypto.subtle.sign("HMAC", k2, enc.encode(check)))].map((b) => b.toString(16).padStart(2, "0")).join("");
    if (sig !== hash || now() - +qs.get("auth_date") > DAY) return null;
    return JSON.parse(qs.get("user") || "null");
  } catch { return null; }
}
const ORDER_SQL = `SELECT o.*, d.title, d.price, d.orders_tg, d.phone AS seller_phone, d.user_id AS seller_id, d.area AS seller_area, d.place AS seller_place,
    u.name AS seller_name, u.username AS seller_username, CASE WHEN k.link_owner = 'other' THEN NULL ELSE u.tg_id END AS seller_tg, k.shop_name,
    COALESCE(i.no, o.id) AS no, i.token, i.by_buyer, d.id AS did, k.map_url, x.lat AS seller_lat, x.lon AS seller_lon
  FROM orders o JOIN deals d ON d.id = o.deal_id JOIN users u ON u.id = d.user_id LEFT JOIN deal_link k ON k.deal_id = d.id LEFT JOIN order_invoice i ON i.order_id = o.id LEFT JOIN deal_more x ON x.deal_id = d.id`   /* 24 Dec: another person's shop — the member who posted is not the seller, the desk calls the shop */;
const STATUS_KM = { new: "🆕 ថ្មី", accepted: "✅ បានទទួល", sent: "📤 បានផ្ញើទៅអ្នកលក់", seller_ok: "👍 អ្នកលក់យល់ព្រម", seller_no: "⚠️ អ្នកលក់មិនអាច",
  delivering: "🛵 កំពុងដឹក", done: "🎉 បានដល់", cancelled: "❌ បានបោះបង់" };
function orderText(o, forSeller) {
  const map = o.lat != null ? `\n📍 https://maps.google.com/?q=${o.lat},${o.lon}` : "";
  return `🧾 ការកុម្ម៉ង់ #${o.no} · ${o.status === "cancelled" && o.by_buyer ? "❌ អ្នកទិញបានបោះបង់" : STATUS_KM[o.status] || o.status}\n${o.title} × ${o.qty}\n` +
    `តម្លៃ ${money(o.unit, o.currency)} × ${o.qty} + ដឹក ${money(o.delivery, o.currency)}\nសរុបត្រូវបង់ (COD): ${money(o.total, o.currency)}\n` +
    `អ្នកទទួល: ${o.name || "—"} · ${o.phone}\nខណ្ឌ${o.area || "—"} · ${o.address || "—"}${map}` +
    (forSeller ? "" : `\nអ្នកលក់: ${o.shop_name || o.seller_name}${o.orders_tg ? " @" + o.orders_tg : ""}${o.seller_phone ? " · " + o.seller_phone : ""}`);
}
function deskButtons(o, env) {
  const site = env.SITE_URL || "https://taprom.com/";
  const act = [];
  if (o.status === "new") act.push({ text: "✅ ទទួល", callback_data: `o:${o.id}:accept` });
  if (["new", "accepted", "seller_no"].includes(o.status)) act.push({ text: "📤 ផ្ញើទៅអ្នកលក់", callback_data: `o:${o.id}:send` });
  if (["seller_ok", "accepted"].includes(o.status)) act.push({ text: "🛵 កំពុងដឹក", callback_data: `o:${o.id}:delivering` });
  if (o.status === "delivering") act.push({ text: "🎉 បានដល់", callback_data: `o:${o.id}:done` });
  const rows = [];
  if (act.length) rows.push(act);
  const second = [{ text: "🖥 Desk", url: `${site}deals/desk.html#o${o.id}` }];
  if (o.lat != null) second.unshift({ text: "🗺 ផែនទី", url: `https://maps.google.com/?q=${o.lat},${o.lon}` });
  if (!["done", "cancelled"].includes(o.status)) second.push({ text: "❌ បោះបង់", callback_data: `o:${o.id}:cancel` });
  rows.push(second);
  return { inline_keyboard: rows };
}
async function orderRow(env, id) { return env.DB.prepare(`${ORDER_SQL} WHERE o.id = ?`).bind(id).first(); }
// tell the desk (group, else the editors) — new order or a status change
async function orderToDesk(env, o, fresh) {
  const desk = await botGet(env, "desk_chat");
  if (desk && env.ORDER_BOT_TOKEN) {
    const mid = await botGet(env, "desk_msg_" + o.id);
    if (mid && !fresh) await botCall(env, "editMessageText", { chat_id: desk, message_id: +mid, text: orderText(o), reply_markup: deskButtons(o, env), disable_web_page_preview: true });
    else {
      const r = await botCall(env, "sendMessage", { chat_id: desk, text: orderText(o), reply_markup: deskButtons(o, env), disable_web_page_preview: true });
      if (r && r.ok) await botSet(env, "desk_msg_" + o.id, r.result.message_id);
    }
    return;
  }
  if (fresh) for (const chat of String(env.EDITOR_TG_IDS || "").split(",").map((x) => x.trim()).filter(Boolean))
    await tgSend(env, chat, orderText(o) + `\nDesk: ${env.SITE_URL || "https://taprom.com/"}deals/desk.html`).catch(() => false);
}
async function orderToBuyer(env, o, text) {
  if (o.buyer_tg && env.ORDER_BOT_TOKEN) await botCall(env, "sendMessage", { chat_id: o.buyer_tg, text: `តាព្រហ្ម · 🧾 ការកុម្ម៉ង់ #${o.no}\n${text}`,
    ...(o.token ? { reply_markup: { inline_keyboard: [[{ text: "🧾 មើលវិក្កយបត្រកុម្ម៉ង់", url: `${env.SITE_URL || "https://taprom.com/"}deals/order.html?k=${o.token}` }]] } } : {}) });
}
// push to the seller: the bot can message a seller who has started it (t.me/<bot>?start=seller)
async function orderToSeller(env, o) {
  const started = o.seller_tg && await env.DB.prepare("SELECT 1 FROM bot_users WHERE tg_id = ?").bind(String(o.seller_tg)).first();
  if (!started || !env.ORDER_BOT_TOKEN) return false;
  const r = await botCall(env, "sendMessage", { chat_id: o.seller_tg, text: orderText(o, true) + "\n\nតើអ្នកអាចផ្គត់ផ្គង់បានទេ?",
    reply_markup: { inline_keyboard: [[{ text: "✅ យល់ព្រម", callback_data: `s:${o.id}:ok` }, { text: "❌ មិនអាច", callback_data: `s:${o.id}:no` }]] } });
  return !!(r && r.ok);
}
async function orderCreate(req, env, me) {
  const b = await req.json().catch(() => ({}));
  const d = await env.DB.prepare(`${DEAL_SQL} WHERE d.id = ?`).bind(+b.deal_id || 0).first();
  if (!d || d.status !== "live" || d.expires <= now()) throw fail("this deal is no longer available", 410);
  if (!(d.price_num > 0)) throw fail("this deal has no price to order", 409);
  if (d.link_owner === "other" && !d.agreed) throw fail("this shop does not take orders here yet", 409);   // 24 Dec
  const qty = Math.round(+b.qty), [qMin, qMax] = dealQty(d);
  if (!(qty >= qMin && qty <= qMax)) throw fail(`quantity ${qMin}–${qMax}` + "");
  const phone = dealTxt(b.phone, 20).replace(/[^\d+]/g, "");
  if (!/^(\+?855|0)\d{8,9}$/.test(phone)) throw fail("write a Cambodian phone number (e.g. 012 345 678)");
  const name = dealTxt(b.name, 60) || null, area = DEAL_AREAS.includes(b.area) ? b.area : null, address = dealTxt(b.address, 160) || null;
  const lat = b.lat === "" || b.lat == null ? null : +b.lat, lon = b.lon === "" || b.lon == null ? null : +b.lon;
  if (lat !== null && !(lat >= 9.5 && lat <= 15 && lon >= 102 && lon <= 108)) throw fail("the location must be in Cambodia");
  if (!address && lat === null) throw fail("write the address or use your location");
  if (/https?:|www\./i.test(`${name} ${address}`)) throw fail("links are not allowed");
  const tgUser = await webAppUser(env, req.headers.get("X-Telegram-Init") || "");
  const ipd = await crypto.subtle.digest("SHA-256", new TextEncoder().encode("kan-orders:" + (env.REPORT_SALT || "khmerasian") + ":" + (req.headers.get("CF-Connecting-IP") || "local")));
  const ip = [...new Uint8Array(ipd)].slice(0, 12).map((b) => b.toString(16).padStart(2, "0")).join("");
  const recent = await env.DB.prepare("SELECT COUNT(*) AS n FROM orders WHERE ip_hash = ? AND created > ?").bind(ip, now() - 3600).first();
  if (recent.n >= ORDERS_PER_HOUR) throw fail("too many orders — please wait a little", 429);
  const cur = d.currency === "USD" ? "USD" : "KHR", unit = d.price_num, delivery = DELIVERY[cur], total = unit * qty + delivery;
  const r = await env.DB.prepare(`INSERT INTO orders (deal_id, qty, phone, name, area, address, lat, lon, unit, currency, delivery, total, buyer_tg, buyer_user, ip_hash, status, created, updated)
      VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'new', ?, ?)`).bind(d.id, qty, phone, name, area, address, lat, lon, unit, cur, delivery, total,
      tgUser ? String(tgUser.id) : null, me ? me.id : null, ip, now(), now()).run();
  const token = [...crypto.getRandomValues(new Uint8Array(12))].map((x) => x.toString(16).padStart(2, "0")).join("");
  await env.DB.prepare("INSERT INTO order_invoice (order_id, no, token) VALUES (?, ?, ?)").bind(r.meta.last_row_id, await invoiceNo(env), token).run();
  const o = await orderRow(env, r.meta.last_row_id);
  await orderToDesk(env, o, true);
  await orderToBuyer(env, o, `បានទទួលការកុម្ម៉ង់របស់អ្នកហើយ ✅\n${o.title} × ${qty} · សរុប ${money(total, cur)} (បង់ពេលទទួល)\nយើងខ្ញុំនឹងទាក់ទងអ្នកឆាប់ៗ។`);
  return json({ order: { id: o.id, total, currency: cur, delivery, unit, qty, status: o.status, no: o.no, k: token }, invoice: await invoiceOut(env, o) }, 201);
}
// ---------- the buyer's order invoice (24 Dec 22:23, Mak): number 1–100 at random, kept and followed on the buyer's own device
export function pickNo(used, rnd = () => crypto.getRandomValues(new Uint32Array(1))[0]) {
  const free = (a, b) => Array.from({ length: b - a + 1 }, (_, i) => a + i).filter((n) => !used.has(n));
  let f = free(1, 100); if (!f.length) f = free(101, 999);      // more than 100 orders open at once: three-digit numbers
  return f.length ? f[rnd() % f.length] : 1000 + (rnd() % 9000);
}
async function invoiceNo(env) {                         // not a number of an open order, nor of one from the last 24 hours while others are free
  const q = async (w) => new Set((await env.DB.prepare(`SELECT i.no FROM order_invoice i JOIN orders o ON o.id = i.order_id WHERE ${w}`).all()).results.map((x) => x.no));
  const open = "o.status NOT IN ('done','cancelled')", recent = await q(`${open} OR o.created > ${now() - DAY}`);
  return pickNo([...Array(100).keys()].every((n) => recent.has(n + 1)) ? await q(open) : recent);
}
const BUYER_CANCEL = ["new", "accepted", "sent", "seller_no"];   // until the seller has agreed
async function invoiceOut(env, o) {
  return { k: o.token, no: o.no, status: o.status, by_buyer: !!o.by_buyer, can_cancel: BUYER_CANCEL.includes(o.status), title: o.title, shop: o.shop_name || o.seller_name, deal_id: o.did, qty: o.qty,
    unit: o.unit, currency: o.currency, delivery: o.delivery, total: o.total, name: o.name, phone: String(o.phone).replace(/\d(?=\d{3})/g, "•"), area: o.area, address: o.address, located: o.lat != null,
    shop_place: [o.seller_place, o.seller_area ? "ខណ្ឌ" + o.seller_area : ""].filter(Boolean).join(" · "), created: o.created, updated: o.updated, telegram: !!o.buyer_tg, bot: env.ORDER_BOT_TOKEN ? await botGet(env, "bot_username") : null };
}
const invoiceRow = (env, k) => /^[a-f0-9]{24}$/.test(k) ? env.DB.prepare(`${ORDER_SQL} WHERE i.token = ?`).bind(k).first() : null;
async function invoiceGet(url, env) {
  const out = [];
  for (const k of [...new Set(String(url.searchParams.get("k") || "").split(","))].slice(0, 20)) { const o = await invoiceRow(env, k); if (o) out.push(await invoiceOut(env, o)); }
  return json({ orders: out }, 200, { "Cache-Control": "no-store" });
}
async function invoiceCancel(req, env) {
  const b = await req.json().catch(() => ({})), o = await invoiceRow(env, String(b.k || ""));
  if (!o) throw fail("not found", 404);
  const r = await env.DB.prepare(`UPDATE orders SET status = 'cancelled', updated = ? WHERE id = ? AND status IN (${BUYER_CANCEL.map((x) => `'${x}'`).join(",")})`).bind(now(), o.id).run();
  if (!r.meta.changes) throw fail("the seller is already preparing it — please call us", 409);
  await env.DB.prepare("UPDATE order_invoice SET by_buyer = 1 WHERE order_id = ?").bind(o.id).run();
  const fresh = await orderRow(env, o.id), desk = await botGet(env, "desk_chat");
  await orderToDesk(env, fresh, false);
  if (desk) await botCall(env, "sendMessage", { chat_id: desk, text: `❌ #${o.no}: អ្នកទិញបានបោះបង់ (${o.title} × ${o.qty})` });
  if (o.status === "sent" && o.seller_tg && await env.DB.prepare("SELECT 1 FROM bot_users WHERE tg_id = ?").bind(String(o.seller_tg)).first())
    await botCall(env, "sendMessage", { chat_id: o.seller_tg, text: `❌ ការកុម្ម៉ង់ #${o.no} ត្រូវបានអ្នកទិញបោះបង់ — សូមកុំរៀបចំ។ (${o.title} × ${o.qty})` });
  return json({ order: await invoiceOut(env, fresh) });
}
async function orderSetStatus(env, o, action, by) {
  const next = { accept: "accepted", send: "sent", delivering: "delivering", done: "done", cancel: "cancelled", seller_ok: "seller_ok", seller_no: "seller_no" }[action];
  if (!next) throw fail("unknown action");
  if (["done", "cancelled"].includes(o.status) && by !== "editor") throw fail("this order is closed", 409);
  let sentToSeller = null;
  if (action === "send") sentToSeller = await orderToSeller(env, { ...o, status: "sent" });
  await env.DB.prepare("UPDATE orders SET status = ?, updated = ? WHERE id = ?").bind(next, now(), o.id).run();
  const fresh = await orderRow(env, o.id);
  await orderToDesk(env, fresh, false);
  if (action === "send" && !sentToSeller) {
    const desk = await botGet(env, "desk_chat");
    const why = `⚠️ #${o.no}: មិនអាចផ្ញើទៅអ្នកលក់តាម bot បានទេ (អ្នកលក់មិនទាន់ចុច Start លើ bot)។ សូមទាក់ទងផ្ទាល់៖ ${o.orders_tg ? "@" + o.orders_tg : ""} ${o.seller_phone || ""}`;
    if (desk) await botCall(env, "sendMessage", { chat_id: desk, text: why });
  }
  const buyerMsg = { seller_ok: "អ្នកលក់បានយល់ព្រម កំពុងរៀបចំ 👍", delivering: "កំពុងដឹកមកអ្នក 🛵", done: "បានដល់ហើយ សូមអរគុណ! 🎉",
    cancelled: "សូមអភ័យទោស ការកុម្ម៉ង់នេះត្រូវបានបោះបង់។" }[next];
  if (buyerMsg) await orderToBuyer(env, fresh, buyerMsg);
  return { status: next, sent_to_seller: sentToSeller };
}
async function ordersList(url, env) {
  const st = url.searchParams.get("status") || "open";
  const where = st === "all" ? "1=1" : st === "open" ? "o.status NOT IN ('done','cancelled')" : "o.status = ?";
  const q = env.DB.prepare(`${ORDER_SQL} WHERE ${where} ORDER BY o.id DESC LIMIT 300`);
  const { results } = await (st !== "all" && st !== "open" ? q.bind(st) : q).all();
  return json({ orders: results.map((o) => ({ ...o, ip_hash: undefined, token: undefined })), desk: !!(await botGet(env, "desk_chat")), bot: !!env.ORDER_BOT_TOKEN,
    bot_username: await botGet(env, "bot_username") });
}
// the bot's webhook (set by the editor from the desk page: «ភ្ជាប់ bot»)
async function orderBotSetup(req, env) {
  if (!env.ORDER_BOT_TOKEN) throw fail("ORDER_BOT_TOKEN is not set on the server yet", 409);
  let secret = await botGet(env, "webhook_secret");
  if (!secret) { secret = [...crypto.getRandomValues(new Uint8Array(16))].map((b) => b.toString(16).padStart(2, "0")).join(""); await botSet(env, "webhook_secret", secret); }
  const base = new URL(req.url).origin.includes("workers.dev") ? (env.SITE_URL || "https://taprom.com/").replace(/\/$/, "") : new URL(req.url).origin;
  const r = await botCall(env, "setWebhook", { url: `${base}/api/orderbot/${secret}`, allowed_updates: ["message", "callback_query"], drop_pending_updates: true });
  const me = await botCall(env, "getMe", {});
  if (me && me.ok) await botSet(env, "bot_username", me.result.username);
  await botCall(env, "setMyCommands", { commands: [{ command: "start", description: "ការផ្តល់ជូន / Deals" }, { command: "seller", description: "ខ្ញុំជាអ្នកលក់ / I am a seller" }] });
  return json({ ok: !!(r && r.ok), webhook: r, bot: me && me.ok ? me.result.username : null });
}
async function orderBotHook(req, env, secret) {
  const want = await botGet(env, "webhook_secret");
  if (!want || secret !== want) return new Response("no", { status: 404 });
  const u = await req.json().catch(() => ({}));
  const site = (env.SITE_URL || "https://taprom.com/");
  const editors = String(env.EDITOR_TG_IDS || "").split(",").map((x) => x.trim());
  if (u.message) {
    const m = u.message, chat = m.chat.id, from = String(m.from?.id || ""), text = String(m.text || "").trim();
    if (m.migrate_to_chat_id && String(await botGet(env, "desk_chat")) === String(chat)) {   // group upgraded → new id (22 Dec)
      await botSet(env, "desk_chat", m.migrate_to_chat_id);
      return json({ ok: true });
    }
    if (/^\/desk(@\w+)?$/.test(text) && m.chat.type !== "private") {           // connect this group as the order desk (editors only)
      if (!editors.includes(from)) {      // say why, instead of silence (22 Dec)
        await botCall(env, "sendMessage", { chat_id: chat, text: `⚠️ មានតែអ្នកកែសម្រួលប៉ុណ្ណោះដែលអាចភ្ជាប់ Order Desk បាន (Telegram ID ${from || "?"})។` });
        return json({ ok: true });
      }
      await botSet(env, "desk_chat", chat);
      await botCall(env, "sendMessage", { chat_id: chat, text: "✅ ក្រុមនេះជា Order Desk ហើយ — ការកុម្ម៉ង់ថ្មីទាំងអស់នឹងមកទីនេះ។" });
      return json({ ok: true });
    }
    if (m.chat.type !== "private") return json({ ok: true });
    await env.DB.prepare("INSERT INTO bot_users (tg_id, role, started) VALUES (?, ?, ?) ON CONFLICT(tg_id) DO NOTHING").bind(from, null, now()).run();
    const arg = (text.match(/^\/start\s+(\S+)/) || [])[1] || "";
    if (arg === "seller" || /^\/seller/.test(text)) {
      await env.DB.prepare("UPDATE bot_users SET role = 'seller' WHERE tg_id = ?").bind(from).run();
      await botCall(env, "sendMessage", { chat_id: chat, text: "✅ អ្នកបានភ្ជាប់ជាអ្នកលក់។ ការកុម្ម៉ង់ថ្មីសម្រាប់ការផ្តល់ជូនរបស់អ្នក នឹងមកទីនេះ ជាមួយប៊ូតុង «យល់ព្រម / មិនអាច»។\n(ប្រើគណនី Telegram ដូចពេលផុសការផ្តល់ជូន)" });
      return json({ ok: true });
    }
    const om = arg.match(/^o([a-f0-9]{24})$/);                       // 24 Dec: «ទទួលដំណឹងតាម Telegram» on the invoice
    if (om) {
      const o = await invoiceRow(env, om[1]);
      if (o) {
        await env.DB.prepare("UPDATE orders SET buyer_tg = ? WHERE id = ?").bind(from, o.id).run();
        await orderToBuyer(env, { ...o, buyer_tg: from }, `${o.title} × ${o.qty} · សរុប ${money(o.total, o.currency)}\nស្ថានភាព៖ ${STATUS_KM[o.status] || o.status}\nយើងខ្ញុំនឹងផ្ញើដំណឹងនៃការកុម្ម៉ង់នេះមកទីនេះ។`);
        return json({ ok: true });
      }
    }
    const dm = arg.match(/^d(\d{1,9})$/);
    if (dm) {
      const d = await env.DB.prepare(`${DEAL_SQL} WHERE d.id = ?`).bind(+dm[1]).first();
      if (d && d.status === "live" && d.expires > now()) {
        await botCall(env, "sendMessage", { chat_id: chat, text: `🛒 ${d.title} · ${d.price}\nខណ្ឌ${d.area} · ${d.place}\n\nចុចប៊ូតុងខាងក្រោម ដើម្បីកុម្ម៉ង់ (បង់ពេលទទួល)។`,
          reply_markup: { inline_keyboard: [[{ text: "🛒 កុម្ម៉ង់", web_app: { url: `${site}deals/order.html?d=${d.id}` } }]] } });
        return json({ ok: true });
      }
    }
    await botCall(env, "sendMessage", { chat_id: chat, text: "សួស្តី! នេះជា bot កុម្ម៉ង់របស់ តាព្រហ្ម។ មើលការផ្តល់ជូនជិតអ្នក ហើយកុម្ម៉ង់ (បង់ពេលទទួល)៖",
      reply_markup: { inline_keyboard: [[{ text: "🛍 ការផ្តល់ជូន", web_app: { url: `${site}deals/?tg=1` } }]] } });
    return json({ ok: true });
  }
  if (u.callback_query) {
    const c = u.callback_query, from = String(c.from?.id || ""), [kind, id, act] = String(c.data || "").split(":");
    const o = await orderRow(env, +id);
    let answer = "";
    if (!o) answer = "រកមិនឃើញ";
    else if (kind === "o") {                                     // desk buttons: only editors
      if (!editors.includes(from)) answer = "សម្រាប់ Order Desk ប៉ុណ្ណោះ";
      else { try { const r = await orderSetStatus(env, o, act, "editor"); answer = STATUS_KM[r.status] || "OK"; } catch (e) { answer = e.message; } }
    } else if (kind === "s") {                                   // seller buttons: only that seller
      if (String(o.seller_tg) !== from) answer = "មិនមែនការកុម្ម៉ង់របស់អ្នកទេ";
      else if (["done", "cancelled"].includes(o.status)) answer = "ការកុម្ម៉ង់នេះបានបិទហើយ";   // the buyer may have cancelled meanwhile
      else {
        await orderSetStatus(env, o, act === "ok" ? "seller_ok" : "seller_no", "seller");
        answer = act === "ok" ? "អរគុណ! 👍" : "បានប្រាប់ Order Desk";
        await botCall(env, "editMessageReplyMarkup", { chat_id: c.message.chat.id, message_id: c.message.message_id, reply_markup: { inline_keyboard: [] } });
      }
    }
    await botCall(env, "answerCallbackQuery", { callback_query_id: c.id, text: answer.slice(0, 190) });
    return json({ ok: true });
  }
  return json({ ok: true });
}
// hourly: an order sent to a seller with no answer for 20 minutes → remind the desk
async function ordersEscalate(env) {
  const { results } = await env.DB.prepare(`${ORDER_SQL} WHERE o.status = 'sent' AND o.updated < ? AND o.updated > ?`).bind(now() - 1200, now() - 2 * 3600).all();
  const desk = await botGet(env, "desk_chat");
  if (desk) for (const o of results) await botCall(env, "sendMessage", { chat_id: desk, text: `⏰ #${o.no}: អ្នកលក់មិនទាន់ឆ្លើយ (${o.seller_name}${o.orders_tg ? " @" + o.orders_tg : ""}${o.seller_phone ? " · " + o.seller_phone : ""})` });
}
async function serveMedia(req, env, key) {
  if (!env.MEDIA || !/^u\d+\/[a-f0-9]{20}\.(jpg|png|webp|mp4|webm|mov|pdf)$/.test(key)) return new Response("not found", { status: 404 });
  const row = await env.DB.prepare(`SELECT up.post_id, p.status, df.scan, df.name FROM uploads up LEFT JOIN posts p ON p.id = up.post_id LEFT JOIN doc_files df ON df.key = up.key WHERE up.key = ?`).bind(key).first();
  if (!row || row.status === "removed") return new Response("not found", { status: 404 });
  if (key.endsWith(".pdf") && row.scan !== "ok") return new Response("not checked yet", { status: 404 });      // 30 Dec: closed until the virus check is done
  // public post, or a Page logo (post_id 0) → for everyone; anything else (waiting / not posted) → only with a fresh signature
  let open = row.status === "public" || row.post_id === 0;
  if (!open && row.post_id < 0) {      // 21 Dec: a deal's photo — open while the deal is live
    const d = await env.DB.prepare("SELECT status, expires FROM deals WHERE id = ?").bind(-row.post_id).first();
    open = !!d && d.status === "live";
  }
  if (!open) {
    const m = /^(\d{1,9})\.([a-f0-9]{24})$/.exec(new URL(req.url).searchParams.get("s") || "");
    const h = Math.floor(now() / SIG_HOUR);
    if (!m || !(+m[1] === h || +m[1] === h - 1) || m[2] !== await mediaSig(env, key, +m[1])) return new Response("not found", { status: 404 });
  }
  const range = req.headers.get("range");
  const obj = await env.MEDIA.get(key, range ? { range: req.headers } : {});
  if (!obj) return new Response("not found", { status: 404 });
  const h = new Headers({ "Accept-Ranges": "bytes", "Cache-Control": "public, max-age=31536000, immutable",
    "Access-Control-Allow-Origin": "*", "X-Content-Type-Options": "nosniff" });
  obj.writeHttpMetadata(h);
  h.set("Cache-Control", open ? "public, max-age=31536000, immutable" : "private, max-age=3600");
  if (key.endsWith(".pdf")) {      // opened as a file; a report must close it at once, so nothing keeps a copy
    h.set("Cache-Control", "no-store"); h.set("X-Robots-Tag", "noindex"); h.set("X-Frame-Options", "DENY"); h.set("Content-Type", "application/pdf"); h.delete("Access-Control-Allow-Origin");
    h.set("Content-Disposition", `inline; filename="document.pdf"; filename*=UTF-8''${encodeURIComponent((row.name || "document") + ".pdf")}`);
  }
  if (range && obj.range) {
    const off = obj.range.offset || 0, len = obj.range.length ?? obj.size - off;
    h.set("Content-Range", `bytes ${off}-${off + len - 1}/${obj.size}`); h.set("Content-Length", String(len));
    return new Response(req.method === "HEAD" ? null : obj.body, { status: 206, headers: h });
  }
  h.set("Content-Length", String(obj.size));
  return new Response(req.method === "HEAD" ? null : obj.body, { headers: h });
}

// Facebook often refuses the first try and answers the next (Mak, 6 Dec: a post stayed "Open on Facebook" until the
// hourly repair). So: up to 3 tries a moment apart when posting, and the page asks again right after (fix-link).
export async function resolveFb(link, fetcher = fetch, tries = 3, pause = 1200) {
  for (let i = 0; i < tries; i++) {
    const real = await facebookAddress(link, fetcher);
    if (real !== link) return real;
    if (i < tries - 1) await new Promise((r) => setTimeout(r, pause * (i + 1)));
  }
  return link;
}
async function fixOneLink(env, id) {
  const r = await env.DB.prepare(`${POST_SQL} WHERE p.id = ? AND p.status = 'public' AND u.banned = 0`).bind(id).first();
  if (!r) throw fail("not found", 404);
  if (isShortLink(r.link)) {
    const real = await resolveLink(r.link, fetch, 2);
    if (real !== r.link) { await env.DB.prepare("UPDATE posts SET link = ?, platform = ? WHERE id = ?").bind(real, platformOf(real) || "web", id).run(); r.link = real; r.platform = platformOf(real) || "web"; }
  }
  return json({ post: shape(r, env) });
}

// Posts saved with a Facebook share link: try again to find the real address (hourly, and on request).
export async function fixFbLinks(env, fetcher = fetch) {
  const { results } = await env.DB.prepare(
    `SELECT id, link FROM posts WHERE link LIKE '%facebook.com/share/%' OR link LIKE '%fb.me/%' OR link LIKE '%vt.tiktok.com/%'
      OR link LIKE '%vm.tiktok.com/%' OR link LIKE '%tiktok.com/t/%' OR link LIKE '%instagram.com/share/%' OR link LIKE '%instagr.am/%'
      OR link LIKE '%://t.co/%' OR link LIKE '%lnkd.in/p/%' ORDER BY id DESC LIMIT 10`).all();
  let fixed = 0;
  for (const r of results) {
    const real = isFbShare(r.link) ? await facebookAddress(r.link, fetcher) : await followShort(r.link, fetcher);
    if (real !== r.link) { await env.DB.prepare("UPDATE posts SET link = ?, platform = ? WHERE id = ?").bind(real, platformOf(real) || "web", r.id).run(); fixed++; }
  }
  return { checked: results.length, fixed };
}

// ---------- reposts (needs sign-in: the story goes on the reader's own profile) ----------
async function repost(req, env, me, story) {
  const { on } = await req.json().catch(() => ({}));
  if (on === false) await env.DB.prepare("DELETE FROM reposts WHERE story = ? AND user_id = ?").bind(story, me.id).run();
  else {
    const ins = await env.DB.prepare("INSERT OR IGNORE INTO reposts (story, user_id, created) VALUES (?, ?, ?)").bind(story, me.id, now()).run();
    if (ins.meta.changes) await notifyOwner(env, story, "repost", me.id);
  }
  const n = await env.DB.prepare("SELECT COUNT(*) AS n FROM reposts WHERE story = ?").bind(story).first();
  return json({ reposts: n.n });
}

// ---------- likes and counts ----------
async function like(req, env, me, story) {
  if (me && me.banned) throw fail("this account cannot like", 403);       // 16 Dec (audit)
  const { on, named } = await req.json().catch(() => ({}));
  const who = await readerId(req, env, me);
  if (on === false) {
    await env.DB.prepare("DELETE FROM likes WHERE story = ? AND who = ?").bind(story, who).run();
    if (me) await env.DB.prepare("DELETE FROM like_names WHERE story = ? AND user_id = ?").bind(story, me.id).run();
  } else {
    const ins = await env.DB.prepare("INSERT OR IGNORE INTO likes (story, who, created) VALUES (?, ?, ?)").bind(story, who, now()).run();
    // 29 Dec (Mak): the name shows only when the app that sent the like has the notice (`named`)
    if (me && named === true) await env.DB.prepare("INSERT OR IGNORE INTO like_names (story, user_id, created) VALUES (?, ?, ?)").bind(story, me.id, now()).run();
    if (me && ins.meta.changes) await notifyOwner(env, story, "like", me.id);
  }
  const r = await env.DB.prepare("SELECT COUNT(*) AS n FROM likes WHERE story = ?").bind(story).first();
  return json({ likes: r.n });
}
// 29 Dec (Mak): who liked and who reposted. Never for a post that is not public, never a banned person.
const WHO_OK = "u.banned = 0 AND (x.story NOT GLOB 'u[0-9]*' OR EXISTS (SELECT 1 FROM posts p WHERE p.id = CAST(substr(x.story, 2) AS INTEGER) AND p.status = 'public'))";
async function whoList(env, story) {
  const list = async (table) => (await env.DB.prepare(`SELECT u.id, u.name, u.username, u.photo, bd.kind AS badge FROM ${table} x JOIN users u ON u.id = x.user_id
      LEFT JOIN badges bd ON bd.user_id = u.id WHERE x.story = ? AND ${WHO_OK} ORDER BY x.created DESC LIMIT 100`).bind(story).all()).results;
  const n = async (table) => (await env.DB.prepare(`SELECT COUNT(*) AS n FROM ${table} WHERE story = ?`).bind(story).first()).n;
  const [likes, reposts, nl, nr] = await Promise.all([list("like_names"), list("reposts"), n("likes"), n("reposts")]);
  return json({ likes, reposts, n_likes: nl, n_reposts: nr }, 200, { "Cache-Control": "no-store" });
}
async function counts(env) {
  const l = await env.DB.prepare("SELECT story, COUNT(*) AS n FROM likes GROUP BY story").all();
  const c = await env.DB.prepare("SELECT story, COUNT(*) AS n FROM comments WHERE status = 'public' GROUP BY story").all();
  const r = await env.DB.prepare("SELECT story, COUNT(*) AS n FROM reposts GROUP BY story").all();
  // the two newest names of each story of the last 30 days: { story: { l: [[id, name]], r: [[id, name]] } }
  const who = {}, top = async (table, k) => {
    const { results } = await env.DB.prepare(`SELECT story, id, name FROM (SELECT x.story, u.id, u.name, ROW_NUMBER() OVER (PARTITION BY x.story ORDER BY x.created DESC, u.id DESC) AS rn
        FROM ${table} x JOIN users u ON u.id = x.user_id WHERE x.created > ? AND ${WHO_OK}) WHERE rn <= 2 ORDER BY rn`).bind(now() - 30 * 86400).all();
    for (const x of results) ((who[x.story] = who[x.story] || {})[k] = who[x.story][k] || []).push([x.id, x.name]);
  };
  await Promise.all([top("like_names", "l"), top("reposts", "r")]);
  return json({ likes: Object.fromEntries(l.results.map((r) => [r.story, r.n])), comments: Object.fromEntries(c.results.map((r) => [r.story, r.n])),
    reposts: Object.fromEntries(r.results.map((x) => [x.story, x.n])), who },
    200, { "Cache-Control": "max-age=20" });
}

// ---------- comments ----------
const COMMENTS_PER_DAY = 40;
const COMMENT_SQL = `SELECT c.id, c.story, c.parent, c.text, c.status, c.held_why, c.created, c.user_id,
  u.name, u.username, u.photo, bd.kind AS badge,
  cp.page_id AS pg_id, pg.name_km AS pg_km, pg.name_en AS pg_en, pg.handle AS pg_handle, pg.logo AS pg_logo, pg.kind AS pg_kind, pg.status AS pg_status
  FROM comments c JOIN users u ON u.id = c.user_id LEFT JOIN badges bd ON bd.user_id = u.id
  LEFT JOIN comment_pages cp ON cp.comment_id = c.id LEFT JOIN pages pg ON pg.id = cp.page_id`;
const cshape = (r, me) => ({ id: r.id, story: r.story, parent: r.parent, text: r.text, status: r.status, created: r.created,
  held_why: me && me.id === r.user_id ? r.held_why : undefined, mine: !!me && me.id === r.user_id,
  user: { id: r.user_id, name: r.name, username: r.username, photo: r.photo, badge: r.badge || null },
  page: r.pg_status === "live" ? pageMini(r) : null });
export function commentHold(text) {
  const t = text.toLowerCase();
  if (anyWord(t, POLITICAL)) return "political words";
  if (PHONE.test(text)) return "phone number";
  if (URL_IN_TEXT.test(text)) return "link";
  return null;
}
async function listComments(url, env, me) {
  const story = String(url.searchParams.get("story") || "").slice(0, 48);
  if (!story) throw fail("story?");
  const { results } = await env.DB.prepare(`${COMMENT_SQL} WHERE c.story = ? AND u.banned = 0 AND (cp.page_id IS NULL OR pg.status = 'live') AND (c.status = 'public' OR (c.status = 'pending' AND c.user_id = ?))
      ORDER BY c.created ASC LIMIT 300`).bind(story, me ? me.id : -1).all();
  return json({ comments: results.map((r) => cshape(r, me)) });
}
async function createComment(req, env, me) {
  const b = await req.json().catch(() => ({}));
  const story = String(b.story || "").slice(0, 48);
  const text = String(b.text || "").trim().slice(0, MAX_TEXT);
  if (!/^[\w-]{1,48}$/.test(story) || !text) throw fail("write something first");
  if (!me.adult) throw fail("please confirm you are 18 or older", 428);
  const db = env.DB;
  const asPage = b.as_page ? await pageRole(env, me, Number(b.as_page)) : null;          // Part 2: comment as a Page
  if (b.as_page && !asPage) throw fail("you cannot comment as this Page", 403);
  if (asPage && await pageFrozen(env, asPage.page.id)) throw fail("this Page is paused by the editor; it cannot comment for now", 423);
  const day = await db.prepare("SELECT COUNT(*) AS n FROM comments WHERE user_id = ? AND created > ?").bind(me.id, now() - DAY).first();
  if (day.n >= COMMENTS_PER_DAY && !isEditor(me, env)) throw fail(`limit: ${COMMENTS_PER_DAY} comments a day`, 429);
  let parent = b.parent ? Number(b.parent) : null, replyTo = null;
  if (parent) {   // a reply to a reply joins the same thread (2 levels on screen, like Facebook); its writer is told
    const pc = await db.prepare("SELECT id, story, parent, user_id FROM comments WHERE id = ?").bind(parent).first();
    if (!pc || pc.story !== story) parent = null;
    else { replyTo = pc.user_id; if (pc.parent) parent = pc.parent; }
  }
  const why = isEditor(me, env) ? null : asPage ? await pageHold(env, { text }, asPage.page) : commentHold(text);
  const r = await db.prepare("INSERT INTO comments (story, parent, user_id, text, status, held_why, created) VALUES (?, ?, ?, ?, ?, ?, ?)")
    .bind(story, parent, me.id, text, why ? "pending" : "public", why, now()).run();
  if (asPage) await db.prepare("INSERT INTO comment_pages (comment_id, page_id) VALUES (?, ?)").bind(r.meta.last_row_id, asPage.page.id).run();
  const c = await db.prepare(`${COMMENT_SQL} WHERE c.id = ?`).bind(r.meta.last_row_id).first();
  if (!why) {
    // as a Page: the bell names the Page, not the admin who wrote it (Part 2)
    const snip = (asPage ? asPage.page.name_km + ": " : "") + text.slice(0, 120), actor = asPage ? null : me.id;
    const pa = parent ? { user_id: replyTo } : null;
    if (pa && pa.user_id && pa.user_id !== me.id) await notify(env, pa.user_id, "reply", actor, story, snip);
    const owner = await storyOwner(env, story);
    if (owner && owner !== me.id && (!pa || owner !== pa.user_id)) await notify(env, owner, "comment", actor, story, snip);
  }
  return json({ comment: cshape(c, me) }, 201);
}
async function deleteComment(env, me, id) {
  const c = await env.DB.prepare("SELECT c.user_id, cp.page_id FROM comments c LEFT JOIN comment_pages cp ON cp.comment_id = c.id WHERE c.id = ?").bind(id).first();
  if (!c) throw fail("not found", 404);
  if (c.user_id !== me.id && !isEditor(me, env) && !(c.page_id && await pageRole(env, me, c.page_id))) throw fail("not yours", 403);
  await env.DB.prepare("UPDATE comments SET status = 'removed' WHERE id = ?").bind(id).run();
  return json({ ok: true });
}
async function reportComment(env, me, id) {
  await env.DB.prepare("INSERT OR IGNORE INTO comment_reports (comment_id, user_id, created) VALUES (?, ?, ?)").bind(id, me.id, now()).run();
  const r = await env.DB.prepare("SELECT COUNT(*) AS n FROM comment_reports WHERE comment_id = ?").bind(id).first();
  if (r.n >= REPORTS_TO_HIDE)
    await env.DB.prepare("UPDATE comments SET status = 'pending', held_why = 'reported by readers' WHERE id = ? AND status = 'public'").bind(id).run();
  return json({ ok: true });
}
async function moderateComment(req, env, id) {
  const { action } = await req.json().catch(() => ({}));
  if (action === "approve") await env.DB.prepare("UPDATE comments SET status = 'public', held_why = NULL WHERE id = ?").bind(id).run();
  else if (action === "remove") await env.DB.prepare("UPDATE comments SET status = 'removed' WHERE id = ?").bind(id).run();
  else throw fail("action must be approve or remove");
  await env.DB.prepare("DELETE FROM comment_reports WHERE comment_id = ?").bind(id).run();
  return json({ ok: true });
}

// ---------- account management (7 Dec, Mak) ----------
// Delete my account: everything the member wrote or uploaded is deleted. A banned member keeps a blank record
// (no name/photo/posts) so the same Telegram account cannot sign up again.
async function deleteMe(req, env, me) {
  if (!me) throw fail("please sign in", 401);
  const b = await req.json().catch(() => ({}));
  if (b.confirm !== "DELETE") throw fail("confirm with DELETE");
  const db = env.DB, uid = me.id;
  if (env.MEDIA) {
    const files = await db.prepare("SELECT key FROM uploads WHERE user_id = ? AND key NOT IN (SELECT logo FROM pages WHERE logo IS NOT NULL AND status IN ('live', 'removed'))").bind(uid).all();
    for (const f of files.results) await env.MEDIA.delete(f.key).catch(() => {});
  }
  const posts = "SELECT id FROM posts WHERE user_id = ?1";
  const heirs = (await db.prepare(`SELECT pg.id, pg.name_km, (SELECT a.user_id FROM page_admins a WHERE a.page_id = pg.id AND a.user_id != ?1
      ORDER BY a.created, a.user_id LIMIT 1) AS heir FROM pages pg WHERE pg.owner = ?1 AND pg.status = 'live'`).bind(uid).all()).results.filter((x) => x.heir);
  await db.batch([
    // Part 2 (12 Dec): each live Page with an admin passes to the longest-serving admin (else the editor holds it)
    ...heirs.map((h) => db.prepare("UPDATE pages SET owner = ? WHERE id = ?").bind(h.heir, h.id)),
    db.prepare("DELETE FROM page_admins WHERE user_id = ?1 OR EXISTS (SELECT 1 FROM pages pg WHERE pg.id = page_admins.page_id AND pg.owner = page_admins.user_id)").bind(uid),
    // posts this person made as a Page that still has an owner stay on the Page (moved to the owner's name)
    db.prepare(`UPDATE posts SET user_id = (SELECT pg.owner FROM post_pages pp JOIN pages pg ON pg.id = pp.page_id WHERE pp.post_id = posts.id)
        WHERE user_id = ?1 AND id IN (SELECT pp.post_id FROM post_pages pp JOIN pages pg ON pg.id = pp.page_id WHERE pg.owner IS NOT NULL AND pg.owner != ?1)`).bind(uid),
    db.prepare("UPDATE post_pages SET user_id = (SELECT owner FROM pages WHERE id = post_pages.page_id) WHERE user_id = ?1 AND page_id IN (SELECT id FROM pages WHERE owner IS NOT NULL AND owner != ?1)").bind(uid),
    db.prepare(`DELETE FROM post_pages WHERE post_id IN (${posts})`).bind(uid),
    db.prepare("DELETE FROM comment_pages WHERE comment_id IN (SELECT id FROM comments WHERE user_id = ?1)").bind(uid),
    db.prepare(`DELETE FROM reports WHERE post_id IN (${posts}) OR user_id = ?1`).bind(uid),
    db.prepare(`DELETE FROM post_edits WHERE post_id IN (${posts})`).bind(uid),
    db.prepare(`DELETE FROM reposts WHERE user_id = ?1 OR story IN (SELECT 'u' || id FROM posts WHERE user_id = ?1)`).bind(uid),
    db.prepare(`DELETE FROM like_names WHERE user_id = ?1 OR story IN (SELECT 'u' || id FROM posts WHERE user_id = ?1)`).bind(uid),
    db.prepare(`DELETE FROM likes WHERE who = ?1 OR story IN (SELECT 'u' || id FROM posts WHERE user_id = ?2)`).bind("u" + uid, uid),
    db.prepare("DELETE FROM comment_reports WHERE user_id = ?1 OR comment_id IN (SELECT id FROM comments WHERE user_id = ?1)").bind(uid),
    db.prepare("DELETE FROM comments WHERE user_id = ?1 OR story IN (SELECT 'u' || id FROM posts WHERE user_id = ?1)").bind(uid),
    db.prepare("DELETE FROM pages WHERE owner = ? AND status IN ('pending', 'declined')").bind(uid),
    db.prepare("UPDATE pages SET owner = NULL WHERE owner = ?").bind(uid),            // live Pages with no admin: the editor holds them
    db.prepare("DELETE FROM uploads WHERE user_id = ? AND key NOT IN (SELECT logo FROM pages WHERE logo IS NOT NULL)").bind(uid),
    db.prepare("DELETE FROM doc_files WHERE user_id = ?").bind(uid),
    db.prepare("DELETE FROM posts WHERE user_id = ?").bind(uid),
    db.prepare("DELETE FROM profiles WHERE user_id = ?").bind(uid),
    db.prepare("DELETE FROM consents WHERE user_id = ?").bind(uid),
    db.prepare("DELETE FROM desk_people WHERE user_id = ?").bind(uid),
    db.prepare("DELETE FROM desk_doors WHERE user_id = ?").bind(uid),
    db.prepare("DELETE FROM desk_codes WHERE user_id = ?").bind(uid),
    db.prepare("DELETE FROM desk_drafts WHERE by_user = ?").bind(uid),
    db.prepare("UPDATE desk_log SET by_user = NULL WHERE by_user = ?").bind(uid),
    db.prepare("DELETE FROM badges WHERE user_id = ?").bind(uid),
    db.prepare("DELETE FROM badge_requests WHERE user_id = ?").bind(uid),
    db.prepare("DELETE FROM sessions WHERE user_id = ?").bind(uid),
    db.prepare("DELETE FROM follows WHERE follower = ?1 OR followee = ?1").bind(uid),
    db.prepare("DELETE FROM page_follows WHERE user_id = ?1").bind(uid),
    db.prepare("DELETE FROM notes WHERE user_id = ?1 OR actor_id = ?1").bind(uid),
    db.prepare("DELETE FROM ann_seen WHERE user_id = ?").bind(uid),
    db.prepare("DELETE FROM messages WHERE chat_id IN (SELECT id FROM chats WHERE a = ?1 OR b = ?1)").bind(uid),
    db.prepare("DELETE FROM chat_reports WHERE chat_id IN (SELECT id FROM chats WHERE a = ?1 OR b = ?1)").bind(uid),
    db.prepare("DELETE FROM chats WHERE a = ?1 OR b = ?1").bind(uid),
    db.prepare("DELETE FROM chat_blocks WHERE blocker = ?1 OR blocked = ?1").bind(uid),
    db.prepare("DELETE FROM chat_ok WHERE user_id = ?").bind(uid),
    me.banned ? db.prepare("UPDATE users SET name = '(deleted)', username = NULL, photo = NULL WHERE id = ?").bind(uid)
      : db.prepare("DELETE FROM users WHERE id = ?").bind(uid),
    db.prepare("DELETE FROM mod_notes WHERE user_id = ? AND ? = 0").bind(uid, me.banned ? 1 : 0),
  ]);
  for (const h of heirs) await notify(env, h.heir, "page_owner", null, null, h.name_km);
  await cardsSoon(env);   // 20 Dec (audit #10): their share cards leave the site now
  return json({ ok: true });
}

// Verified badge on request: who you are + a public link that shows it; the editor checks by hand.
export const BADGE_KINDS = ["journalist", "official", "business", "organisation"];
async function requestBadge(req, env, me) {
  if (!me) throw fail("please sign in", 401);
  const b = await req.json().catch(() => ({}));
  const kind = String(b.kind || ""), about = String(b.about || "").trim().slice(0, 500), proof = String(b.proof || "").trim().slice(0, 300);
  if (!BADGE_KINDS.includes(kind)) throw fail("choose what kind of account this is");
  if (kind !== "journalist") throw fail("government, business and organisation badges come with a Page: create a Page instead");
  if (about.length < 10) throw fail("say in a sentence who you are");
  if (proof && !/^https:\/\/\S+$/.test(proof)) throw fail("the proof must be a https:// link");
  const open = await env.DB.prepare("SELECT 1 FROM badge_requests WHERE user_id = ? AND status = 'pending'").bind(me.id).first();
  if (open) throw fail("your request is already waiting for the editor", 409);
  await env.DB.prepare("INSERT INTO badge_requests (user_id, kind, about, proof, status, created) VALUES (?, ?, ?, ?, 'pending', ?)")
    .bind(me.id, kind, about, proof, now()).run();
  return json({ ok: true }, 201);
}

const logMod = (env, actor, action, user_id, post_id = null, detail = null) => env.DB.prepare(
  "INSERT INTO mod_log (actor, action, user_id, post_id, detail, created) VALUES (?, ?, ?, ?, ?, ?)").bind(actor, action, user_id, post_id, detail, now()).run();

// Members page (editor): search and filter members, newest activity first
async function modUsers(env, url) {
  const q = (url.searchParams.get("q") || "").trim().slice(0, 40), f = url.searchParams.get("f") || "all";
  const page = Math.max(0, Number(url.searchParams.get("page") || 0) | 0);
  const where = { all: "1", banned: "u.banned = 1", trusted: "u.trusted = 1 AND u.banned = 0", new: "u.trusted = 0 AND u.banned = 0",
    verified: "bd.kind IS NOT NULL", reported: "rep > 0", waiting: "pending > 0" }[f] || "1";
  const { results } = await env.DB.prepare(`SELECT * FROM (SELECT u.id, u.name, u.username, u.photo, u.trusted, u.banned, u.created, u.approved, bd.kind AS badge,
      (SELECT COUNT(*) FROM posts WHERE user_id = u.id AND status = 'public') AS posts,
      (SELECT COUNT(*) FROM posts WHERE user_id = u.id AND status = 'pending') AS pending,
      (SELECT COUNT(*) FROM posts WHERE user_id = u.id AND status = 'removed') AS removed,
      (SELECT COUNT(*) FROM reports r JOIN posts p ON p.id = r.post_id WHERE p.user_id = u.id) AS rep,
      (SELECT COUNT(*) FROM comments WHERE user_id = u.id) AS comments,
      COALESCE((SELECT MAX(created) FROM posts WHERE user_id = u.id), u.created) AS active
      FROM users u LEFT JOIN badges bd ON bd.user_id = u.id
      WHERE (?1 = '' OR u.name LIKE ?2 OR u.username LIKE ?2 OR CAST(u.id AS TEXT) = ?1)) AS x
    WHERE ${where.replace(/u\.|bd\./g, "x.").replace("x.kind", "x.badge")} ORDER BY active DESC LIMIT 50 OFFSET ?3`)
    .bind(q, `%${q}%`, page * 50).all();
  const c = await env.DB.prepare(`SELECT (SELECT COUNT(*) FROM users) AS members, (SELECT COUNT(*) FROM users WHERE created > ?1) AS new_today,
      (SELECT COUNT(*) FROM badge_requests WHERE status = 'pending') AS badge_requests,
      (SELECT COUNT(*) FROM posts WHERE status = 'pending') AS waiting, (SELECT COUNT(*) FROM users WHERE banned = 1) AS banned`).bind(now() - DAY).first();
  return json({ users: results.map((u) => ({ ...u, trusted: !!u.trusted, banned: !!u.banned })), counts: c });
}
async function modUser(env, id) {
  const u = await env.DB.prepare(`${USER_SQL} WHERE u.id = ?`).bind(id).first();
  if (!u) throw fail("not found", 404);
  const db = env.DB;
  const posts = await db.prepare(`${POST_SQL} WHERE p.user_id = ? ORDER BY p.created DESC LIMIT 100`).bind(id).all();
  const reps = await db.prepare("SELECT post_id, COUNT(*) AS n FROM reports WHERE post_id IN (SELECT id FROM posts WHERE user_id = ?) GROUP BY post_id").bind(id).all();
  const rn = Object.fromEntries(reps.results.map((r) => [r.post_id, r.n]));
  const comments = await db.prepare(`${COMMENT_SQL} WHERE c.user_id = ? ORDER BY c.created DESC LIMIT 50`).bind(id).all();
  const notes = await db.prepare("SELECT n.id, n.text, n.created, a.name AS by_name FROM mod_notes n LEFT JOIN users a ON a.id = n.by_user WHERE n.user_id = ? ORDER BY n.created DESC").bind(id).all();
  const log = await db.prepare("SELECT action, post_id, detail, created FROM mod_log WHERE user_id = ? ORDER BY created DESC LIMIT 30").bind(id).all();
  const badgeReq = await db.prepare("SELECT id, kind, about, proof, status, created FROM badge_requests WHERE user_id = ? ORDER BY created DESC LIMIT 1").bind(id).first();
  return json({ user: { ...publicUser(u, env), banned: !!u.banned, approved: u.approved, adult: !!u.adult, setup: u.setup_at != null },
    posts: await signPending(env, posts.results.map((r) => ({ ...shape(r, env), reports: rn[r.id] || 0 }))), comments: comments.results.map((r) => ({ ...cshape(r, null), held_why: r.held_why })),
    notes: notes.results, log: log.results, badge_request: badgeReq || null });
}
async function modUserAction(req, env, me, id) {
  const b = await req.json().catch(() => ({}));
  const db = env.DB, a = String(b.action || "");
  const u = await db.prepare("SELECT id FROM users WHERE id = ?").bind(id).first();
  if (!u) throw fail("not found", 404);
  if (a === "trust") await db.prepare("UPDATE users SET trusted = 1 WHERE id = ?").bind(id).run();
  else if (a === "untrust") await db.prepare("UPDATE users SET trusted = 0 WHERE id = ?").bind(id).run();
  else if (a === "ban") await db.batch([db.prepare("UPDATE users SET banned = 1 WHERE id = ?").bind(id), db.prepare("DELETE FROM sessions WHERE user_id = ?").bind(id),
    db.prepare("UPDATE posts SET status = 'removed' WHERE user_id = ? AND status = 'pending'").bind(id)]);
  else if (a === "unban") await db.prepare("UPDATE users SET banned = 0 WHERE id = ?").bind(id).run();
  else if (a === "verify") {
    const kind = String(b.kind || "");
    if (!BADGE_KINDS.includes(kind)) throw fail("badge kind: " + BADGE_KINDS.join(", "));
    await db.batch([db.prepare("INSERT INTO badges (user_id, kind, created) VALUES (?, ?, ?) ON CONFLICT(user_id) DO UPDATE SET kind = excluded.kind").bind(id, kind, now()),
      db.prepare("UPDATE badge_requests SET status = 'approved', decided = ? WHERE user_id = ? AND status = 'pending'").bind(now(), id)]);
  } else if (a === "unverify") await db.prepare("DELETE FROM badges WHERE user_id = ?").bind(id).run();
  else if (a === "decline") {
    await db.prepare("UPDATE badge_requests SET status = 'declined', decided = ? WHERE user_id = ? AND status = 'pending'").bind(now(), id).run();
    await notify(env, id, "badge_no", null, null, null);
  }
  else if (a === "note") {
    const t = String(b.text || "").trim().slice(0, 1000);
    if (!t) throw fail("write the note first");
    await db.prepare("INSERT INTO mod_notes (user_id, text, by_user, created) VALUES (?, ?, ?, ?)").bind(id, t, me.id, now()).run();
  } else throw fail("action: trust, untrust, ban, unban, verify, unverify, decline or note");
  if (a === "verify") await notify(env, id, "badge_ok", null, null, String(b.kind || ""));
  await logMod(env, me.id, a, id, null, a === "verify" ? String(b.kind) : null);
  return modUser(env, id);
}
async function modBadges(env) {
  const { results } = await env.DB.prepare(`SELECT r.id, r.user_id, r.kind, r.about, r.proof, r.created, u.name, u.username, u.photo
      FROM badge_requests r JOIN users u ON u.id = r.user_id WHERE r.status = 'pending' ORDER BY r.created ASC LIMIT 100`).all();
  return json({ requests: results });
}

// Telegram alerts to the editor (hourly at :47 when something new waits; a summary every evening at 21:47 Cambodia)
async function tgSend(env, chat, text) {
  if (!env.TELEGRAM_BOT_TOKEN || !chat) return false;
  const r = await fetch(`${env.TG_BASE || "https://api.telegram.org"}/bot${env.TELEGRAM_BOT_TOKEN}/sendMessage`, { method: "POST", headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ chat_id: chat, text, disable_web_page_preview: true }) }).catch(() => null);
  return !!(r && r.ok);
}
export async function editorAlerts(env, time = Date.now(), send = tgSend) {
  const db = env.DB, t = Math.floor(time / 1000), site = env.SITE_URL || "https://taprom.com/";
  const last = Number((await db.prepare("SELECT v FROM meta WHERE k = 'alert_last'").first() || {}).v || t - 3600);
  const n = await db.prepare(`SELECT (SELECT COUNT(*) FROM posts WHERE status = 'pending' AND created > ?1) AS posts,
      (SELECT COUNT(*) FROM comments WHERE status = 'pending' AND created > ?1) AS comments,
      (SELECT COUNT(*) FROM reports WHERE created > ?1) AS reports,
      (SELECT COUNT(*) FROM story_reports WHERE created > ?1) AS sreports,
      (SELECT COUNT(*) FROM badge_requests WHERE status = 'pending' AND created > ?1) AS badges,
      (SELECT COUNT(*) FROM pages WHERE status = 'pending' AND created > ?1) AS pages,
      (SELECT COUNT(*) FROM chat_reports WHERE created > ?1) AS chatrep,
      (SELECT COUNT(*) FROM messages WHERE status = 'held' AND created > ?1) AS held,
      (SELECT COUNT(*) FROM posts WHERE status = 'pending') AS waiting`).bind(last).first();
  const lines = [];
  if (n.posts) lines.push(`⏳ ${n.posts} new post(s) waiting for you`);
  if (n.comments) lines.push(`💬 ${n.comments} new comment(s) waiting`);
  if (n.reports) lines.push(`⚑ ${n.reports} new report(s) from readers`);
  if (n.sreports) lines.push(`⚠️ ${n.sreports} "report a mistake" on AI summaries`);
  if (n.badges) lines.push(`🛡 ${n.badges} new verified-badge request(s)`);
  if (n.pages) lines.push(`🏢 ${n.pages} new Page request(s) to approve`);
  if (n.chatrep) lines.push(`🚩 ${n.chatrep} chat report(s)`);
  if (n.held) lines.push(`✉️ ${n.held} chat message(s) held (phone number / money words)`);
  const evening = new Date(time).getUTCHours() === 14;
  let text = "";
  if (lines.length) text = `Khmer-Asian News — moderation\n${lines.join("\n")}\n(${n.waiting} post(s) waiting in total)\nOpen: ${site}#mod`;
  if (evening) {
    const d = await db.prepare(`SELECT (SELECT COUNT(*) FROM users WHERE created > ?1) AS members, (SELECT COUNT(*) FROM posts WHERE created > ?1) AS posts,
        (SELECT COUNT(*) FROM posts WHERE status = 'removed' AND created > ?1) AS removed, (SELECT COUNT(*) FROM comments WHERE created > ?1) AS comments,
        (SELECT COUNT(*) FROM reports WHERE created > ?1) AS reports, (SELECT COUNT(*) FROM story_reports WHERE created > ?1) AS sreports,
        (SELECT COUNT(*) FROM posts WHERE status = 'pending') AS waiting`).bind(t - 86400).first(), offers = await dealsWaiting(env);
    text = `Khmer-Asian News — today\n👥 ${d.members} new member(s) · 📝 ${d.posts} post(s) · 💬 ${d.comments} comment(s)\n⚑ ${d.reports} report(s) · ⚠️ ${d.sreports} AI-summary report(s) · 🗑 ${d.removed} removed\n⏳ ${d.waiting} post(s) waiting for you${offers ? `\n🛒 ${offers} Phsar offer(s) waiting for you: ${site}#mod-deals` : ""}`
      + (lines.length ? `\n\nNew since the last alert:\n${lines.join("\n")}` : "") + `\nOpen: ${site}#mod`;
  }
  let sent = 0;
  if (text) for (const chat of String(env.EDITOR_TG_IDS || "").split(",").map((x) => x.trim()).filter(Boolean)) if (await send(env, chat, text)) sent++;
  await db.prepare("INSERT INTO meta (k, v) VALUES ('alert_last', ?) ON CONFLICT(k) DO UPDATE SET v = excluded.v").bind(String(t)).run();
  return { text, sent };
}

// ---------- moderation (editors) ----------
async function modQueue(env) {
  const { results } = await env.DB.prepare(`${POST_SQL} WHERE p.status = 'pending' AND u.banned = 0 AND IFNULL(p.held_why, '') NOT LIKE 'page check:%' ORDER BY p.created ASC LIMIT 200`).all();
  const reps = await env.DB.prepare(`SELECT post_id, COUNT(*) AS n FROM reports GROUP BY post_id`).all();
  const n = Object.fromEntries(reps.results.map((r) => [r.post_id, r.n]));
  const cm = await env.DB.prepare(`${COMMENT_SQL} WHERE c.status = 'pending' AND u.banned = 0 AND IFNULL(c.held_why, '') NOT LIKE 'page check:%' ORDER BY c.created ASC LIMIT 200`).all();
  return json({ posts: await signPending(env, results.map((r) => ({ ...shape(r, env), reports: n[r.id] || 0 }))),
    comments: cm.results.map((r) => ({ ...cshape(r, null), held_why: r.held_why })) });
}

async function moderate(req, env, id, me) {
  const { action } = await req.json().catch(() => ({}));
  const doc = action === "approve" ? await docOf(env, id) : null;
  if (doc) {
    if (doc.scan !== "ok") throw fail(doc.scan === "wait" ? "the virus check is still running" : "this document was refused by the check; it cannot be shown", 409);
    if (!(await docsLive(env))) throw fail("documents are still private; nothing was published", 409);
    await env.DB.prepare("UPDATE doc_files SET cleared = CASE WHEN approved IS NULL THEN cleared ELSE ?1 END, approved = IFNULL(approved, ?1) WHERE key = ?2").bind(now(), doc.key).run();
  }
  if (me && ["approve", "remove", "ban"].includes(action)) {
    const pu = await env.DB.prepare("SELECT user_id FROM posts WHERE id = ?").bind(id).first();
    if (pu) await logMod(env, me.id, "post_" + action, pu.user_id, id);
  }
  const p = await env.DB.prepare("SELECT * FROM posts WHERE id = ?").bind(id).first();
  if (!p) throw fail("not found", 404);
  const db = env.DB;
  if (action === "approve") {
    await db.prepare("UPDATE posts SET status = 'public', held_why = NULL WHERE id = ?").bind(id).run();
    await notify(env, p.user_id, "approved", null, "u" + id, null);
    await cardsSoon(env);
    await db.prepare("UPDATE users SET approved = approved + 1 WHERE id = ?").bind(p.user_id).run();
    await db.prepare("UPDATE users SET trusted = 1 WHERE id = ? AND approved >= ?").bind(p.user_id, Number(env.TRUST_AFTER || 3)).run();
  } else if (action === "remove") {
    const rd = await docOf(env, id), wr = await db.prepare("SELECT tg_id FROM users WHERE id = ?").bind(p.user_id).first();
    await db.prepare("UPDATE posts SET status = 'removed' WHERE id = ?").bind(id).run();
    await notify(env, p.user_id, "removed", null, "u" + id, null);
    // 30 Dec: a document that the check refused or did not finish (a password is no offence), or the editor's own test, is not a warning for the Page
    if (!(rd && (rd.scan !== "ok" || isEditor(wr, env)))) await pageStrike(env, id);
    await cardsSoon(env);
  } else if (action === "ban") {
    if (isEditor(await db.prepare("SELECT tg_id FROM users WHERE id = ?").bind(p.user_id).first(), env)) throw fail("an editor's account cannot be banned here", 409);
    await db.prepare("UPDATE posts SET status = 'removed' WHERE user_id = ?").bind(p.user_id).run();
    await db.prepare("UPDATE users SET banned = 1, trusted = 0 WHERE id = ?").bind(p.user_id).run();
    await db.prepare("DELETE FROM sessions WHERE user_id = ?").bind(p.user_id).run();
    await cardsSoon(env);
  } else throw fail("action must be approve, remove or ban");
  return json({ ok: true });
}


// ---------- share links (7 Dec): /s/<id> gives Facebook, Telegram, X… a big preview card; people go to the story ----------
const SITE_DEFAULT = "https://taprom.com/";
const CRAWLER = /facebookexternalhit|facebot|meta-externalagent|twitterbot|telegrambot|slackbot|linkedinbot|discordbot|whatsapp|skypeuripreview|pinterest|redditbot|googlebot|bingbot|applebot|embedly|iframely|vkshare|mastodon|bluesky|cardyb|kakaotalk-scrap|preview/i;
// 20 Dec (audit #7): LINE, Zalo, KakaoTalk and Viber put their name in BOTH their link-preview robot and their in-app
// browser. Their name counts as a robot only without a phone browser's signature (AppleWebKit … Mobile), so people
// reading inside these apps are sent to the story like everyone else (before: a bare page with a raw link).
const APP_WORDS = /viber|zalo|kakaotalk|line\//i;
const isBot = (ua) => CRAWLER.test(ua) || (APP_WORDS.test(ua) && !/AppleWebKit\/[\d.]+.*Mobile/i.test(ua));
const BOT = { test: isBot };
const clip = (t, n) => { t = String(t || "").replace(/\s+/g, " ").trim(); return t.length > n ? t.slice(0, n - 1).trimEnd() + "…" : t; };
const hx = t => String(t ?? "").replace(/[&<>"']/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));

async function siteJSON(site, file) {
  try {
    const r = await fetch(site + file, { cf: { cacheTtl: 300, cacheEverything: true } });
    return r.ok ? await r.json() : null;
  } catch { return null; }
}
// The card picture for a story, with ?v=<version> so Facebook fetches it again after the card changes.
// ---------- readers' share cards in R2 (20 Dec, Mak: off GitHub once a post is deleted) ----------
// The "Share cards" job signs its calls with HMAC(GH_DISPATCH_TOKEN, "cards-job") — a secret both sides already have.
async function jobKeyOk(req, env) {
  if (!env.GH_DISPATCH_TOKEN) return false;
  const k = await crypto.subtle.importKey("raw", new TextEncoder().encode(env.GH_DISPATCH_TOKEN), { name: "HMAC", hash: "SHA-256" }, false, ["sign"]);
  const want = [...new Uint8Array(await crypto.subtle.sign("HMAC", k, new TextEncoder().encode("cards-job")))].map((b) => b.toString(16).padStart(2, "0")).join("");
  return (req.headers.get("X-Job-Key") || "") === want;
}
const RCARD = /^u(\d{1,9})(\.en)?$/;
async function jobCards(req, env, card) {
  if (!(await jobKeyOk(req, env))) throw fail("not allowed", 403);
  const db = env.DB;
  if (req.method === "GET" && !card) {                       // what exists: card -> sig
    const { results } = await db.prepare("SELECT card, sig FROM reader_cards").all();
    return json({ cards: Object.fromEntries(results.map((r) => [r.card, r.sig])) });
  }
  const m = RCARD.exec(card || "");
  if (!m) throw fail("bad card name");
  if (req.method === "DELETE") {
    if (env.MEDIA) await env.MEDIA.delete(`rcards/${card}.jpg`);
    await db.prepare("DELETE FROM reader_cards WHERE card = ?").bind(card).run();
    return json({ ok: true });
  }
  if (req.method === "PUT") {
    if (!env.MEDIA) throw fail("storage is not ready", 503);
    const u = new URL(req.url), sig = (u.searchParams.get("sig") || "").slice(0, 80);
    const meta = u.searchParams.get("meta");
    const buf = new Uint8Array(await req.arrayBuffer());
    if (buf.length < 1000 || buf.length > 900000 || buf[0] !== 0xff || buf[1] !== 0xd8) throw fail("a JPEG card of 1–900 kB");
    await env.MEDIA.put(`rcards/${card}.jpg`, buf, { httpMetadata: { contentType: "image/jpeg" } });
    await db.prepare(`INSERT INTO reader_cards (card, post_id, sig, meta, v) VALUES (?, ?, ?, ?, ?)
      ON CONFLICT(card) DO UPDATE SET sig = excluded.sig, meta = excluded.meta, v = excluded.v`).bind(card, +m[1], sig, meta ? meta.slice(0, 2000) : null, now()).run();
    return json({ ok: true }, 201);
  }
  throw fail("not found", 404);
}
// only while the post is public (writer not banned, Page live) — a deleted post's card is refused at once
async function serveReaderCard(req, env, card) {
  const m = RCARD.exec(card || "");
  const row = m && await env.DB.prepare(`SELECT 1 FROM reader_cards c JOIN posts p ON p.id = c.post_id JOIN users u ON u.id = p.user_id
      LEFT JOIN post_pages pp ON pp.post_id = p.id LEFT JOIN pages pg ON pg.id = pp.page_id
      WHERE c.card = ? AND p.status = 'public' AND u.banned = 0 AND (pp.page_id IS NULL OR pg.status = 'live')`).bind(card).first();
  const obj = row && env.MEDIA ? await env.MEDIA.get(`rcards/${card}.jpg`) : null;
  if (!obj) return new Response("not found", { status: 404 });
  return new Response(req.method === "HEAD" ? null : obj.body, { headers: { "Content-Type": "image/jpeg", "Content-Length": String(obj.size),
    "Cache-Control": "public, max-age=300", "Access-Control-Allow-Origin": "*", "X-Content-Type-Options": "nosniff" } });
}
async function readerCard(env, req, id, en) {
  for (const card of en ? [`u${id}.en`, `u${id}`] : [`u${id}`]) {
    const r = await env.DB.prepare("SELECT v, meta FROM reader_cards WHERE card = ?").bind(card).first();
    if (r) return { url: `${new URL(req.url).origin}/m/rc/${card}.jpg?v=${r.v}`, meta: r.meta ? JSON.parse(r.meta) : null };
  }
  return null;
}

async function cardURL(site, id) {
  const idx = await siteJSON(site, "cards/index.json");
  const sig = idx && idx[id];
  if (!sig) return null;
  let h = 0;
  for (const ch of sig) h = (h * 31 + ch.charCodeAt(0)) | 0;
  return `${site}cards/${id}.jpg?v=${(h >>> 0).toString(36)}`;
}

// A reader's post went public or changed: "Share cards" makes its preview picture (video frame / words card).
async function cardsSoon(env) {
  if (env.GH_DISPATCH_TOKEN) await dispatch("cards.yml", env).catch(() => {});
}

async function storyEdit(env, key) {             // the editor's hand-corrected headline/summary (⋯ → edit) wins
  return env.DB.prepare(`SELECT s.text_km, s.text_en, t.title_km, t.title_en FROM story_flags f JOIN story_edits s ON s.story = f.story
    LEFT JOIN story_titles t ON t.story = f.story WHERE f.story = ? AND f.state = 'edited'`).bind(key).first().catch(() => null);
}

async function shareInfo(req, env, id, en) {
  const site = env.SITE || SITE_DEFAULT;
  const sfx = en ? ".en" : "";
  const info = en
    ? { title: "Taprom · Khmer-Asian Media", desc: "Southeast Asia news, Khmer first — what Cambodians are talking about, checked against many sources." }
    : { title: "តាព្រហ្ម ខ្មែរ-អាស៊ី · Taprom", desc: "ព័ត៌មានអាស៊ីអាគ្នេយ៍ ជាភាសាខ្មែរ — Southeast Asia news, Khmer first." };
  info.image = (await cardURL(site, "site" + sfx)) || site + "cards/site.jpg";
  info.site = site;
  let mm, story = null, cardId = null;
  if ((mm = id.match(/^r([\w-]{4,40})$/))) {
    const radar = await siteJSON(site, "radar.json");
    story = radar && (radar.stories || []).find(x => x.key === mm[1] || (x.merged || []).includes(mm[1]));
    if (story) { cardId = "r" + story.key; info.id = cardId; }
  } else if (/^s?bsd-/.test(id)) {
    const sport = await siteJSON(site, "sport.json");
    story = sport && (sport.stories || []).find(x => x.key === id.replace(/^s/, ""));
    if (story) cardId = story.key;
  }
  if (!story && !/^u\d/.test(id)) {               // the first hand-written stories (tourism, aon, wedding…)
    const meta = await siteJSON(site, "cards/meta.json");
    const b = meta && meta[id];
    if (b) story = { key: id, title_km: b.km.t, brief_km: b.km.d, title_en: b.en.t, brief_en: b.en.d }, cardId = id;
  }
  if (story) {
    const e = (await storyEdit(env, story.key)) || {};
    const km = { t: e.title_km || story.title_km, d: e.text_km || story.brief_km };
    const ens = { t: e.title_en || story.title_en || story.title, d: e.text_en || story.brief_en };
    const a = en ? ens : km, b = en ? km : ens;
    info.title = clip(a.t || b.t, 150);
    info.desc = clip(a.d || b.d || "", 220);
    info.image = (await cardURL(site, cardId + sfx)) || (await cardURL(site, cardId)) || info.image;
  } else if (id === "opps") {
    info.title = "ឱកាស៖ មូលនិធិ អាហាររូបករណ៍ និងការងារ · តាព្រហ្ម"; info.desc = "ជាភាសាខ្មែរ ជាមួយថ្ងៃផុតកំណត់ និងតំណទៅប្រភពផ្លូវការ។ មិនគិតប្រាក់ទេ។";
  } else if (id.startsWith("opp-")) {
    const o = await kitItem(env, site, id, siteJSON);
    if (o) {
      const w = kitWords(o), v = await kitPicture(env, id);
      info.title = clip(w.title, 150); info.desc = clip(w.desc, 220);
      if (v) { info.image = `${new URL(req.url).origin}/s/${id}.jpg?v=${v}`; info.card = true; }
    }
  } else if ((mm = id.match(/^by-([\w-]{11})$/))) {
    // a Bayon video (Mak, 13 Dec): YouTube's own picture of the video (preview rule 3), our title + credit
    const by = await siteJSON(site, "bayon.json");
    let v = by && (by.videos || []).find(x => x.id === mm[1]);
    if (!v) v = (((await siteJSON(site, "bayon-public.json")) || {}).groups || []).flatMap(g => g.videos).find(x => x.id === mm[1]);      // 27 Dec: public service videos
    if (!v) v = (((await siteJSON(site, "bayon-life.json")) || {}).videos || []).find(x => x.id === mm[1]);      // life skills, songs, Cambodia
    if (v) {
      info.title = clip(v.title, 150);
      info.desc = clip(en ? `Video by ${v.channel} · Bayon, a library of knowledge on Khmer-Asian News` : `វីដេអូរបស់ ${v.channel} · បណ្ណាល័យបាយ័ន លើ តាព្រហ្ម ខ្មែរ-អាស៊ី`, 220);
      info.image = `https://i.ytimg.com/vi/${v.id}/hqdefault.jpg`;
    }
  } else if ((mm = id.match(/^u(\d{1,12})$/))) {
    // a post made as a Page carries the Page's name, never the admin's (Part 2)
    const row = await env.DB.prepare(`SELECT p.id, p.text, p.link, p.platform, COALESCE(pg.name_km, u.name) AS name, (SELECT key FROM uploads WHERE post_id = p.id AND type = 'image' LIMIT 1) AS img, (SELECT key FROM uploads WHERE post_id = p.id AND type = 'video' LIMIT 1) AS vid,
      (SELECT v FROM post_cards WHERE post_id = p.id AND v >= ${CARD_SINCE}) AS card, (SELECT card FROM link_cards WHERE url = p.link AND ok = 1) AS lc
      FROM posts p JOIN users u ON u.id = p.user_id LEFT JOIN post_pages pp ON pp.post_id = p.id LEFT JOIN pages pg ON pg.id = pp.page_id
      WHERE p.id = ? AND p.status = 'public' AND u.banned = 0 AND (pp.page_id IS NULL OR pg.status = 'live')`).bind(+mm[1]).first();
    let pc;
    if (row) {
      const lc = row.platform === "web" && row.lc ? JSON.parse(row.lc) : null;      // 30 Dec: a post that is only a link carries the page's title
      const text = clip(String(row.text || "").replace(/(^|\s)#[^\s#]+/g, " ").trim() || (lc && lc.t) || row.text, 300);     // 26 Dec: a preview title is words, not hashtags
      info.title = clip(`${row.name} · តាព្រហ្ម ខ្មែរ-អាស៊ី`, 120);
      info.desc = text || (row.link ? clip(row.link, 200) : info.desc);
      if (text) info.title = clip(text, 110) + ` — ${row.name}`;
      // Mak (7 Dec): the preview is the post's own photo or video, with no words over it.
      const yt = String(row.link || "").match(/(?:youtu\.be\/|v=|shorts\/|embed\/)([\w-]{11})/);
      // 16 Dec (Mak): a video uploaded on the site is offered AS A VIDEO to apps that play a video link (og:video)
      if (row.vid) info.video = new URL(req.url).origin + "/m/" + row.vid;
      if (row.img) info.image = new URL(req.url).origin + "/m/" + row.img;                       // uploaded photo as it is
      else if (lc && lc.i) info.image = lc.i;                                                    // the linked page's own picture
      else if (row.link && /^(facebook|tiktok|instagram|telegram|bluesky|x|threads|whatsapp|linkedin)$/.test(platformOf(row.link) || "")) {
        // Mak (9 Dec): a shared Facebook/Telegram/TikTok/Instagram/Bluesky post gets OUR card ("Share cards" job:
        // the post's words + "from <platform> · <who>"), not the original's preview (Bluesky's was a bare box).
        const rc = await readerCard(env, req, row.id, en), pm = rc && rc.meta;   // 20 Dec: from R2, not the git repository
        if (pm && pm.net) {                  // 26 Dec 16:24 (Mak): a LinkedIn post is presented as its writer's post, not as Taprom's
          info.title = clip([pm.who ? (en ? `${pm.who} on ${pm.net}` : `${pm.who} នៅលើ ${pm.net}`) : en ? pm.en : pm.km, pm.t].filter(Boolean).join(en ? ": " : "៖ "), 150);
          info.desc = clip(pm.d ? `${row.name}: ${pm.d}` : en ? `Original post on ${pm.net}, shared through Taprom` : `ការផុសដើមនៅលើ ${pm.net} ចែករំលែកតាម តាព្រហ្ម`, 220);
        } else if (pm) {
          info.title = clip((text || pm.t) + ` — ${row.name}`, 150);
          info.desc = clip(pm.d || (en ? pm.en : pm.km), 220);
        }
        if (rc) { info.image = rc.url; info.card = true; }
        else cardsSoon(env);                                                                      // no card yet: make it now
      }
      else if (yt) info.image = `https://i.ytimg.com/vi/${yt[1]}/hqdefault.jpg`;                  // YouTube's own picture
      else if ((pc = await readerCard(env, req, row.id, false))) { info.image = pc.url; info.card = true; }   // video frame / words card made by "Share cards" (R2)
      else if (row.card) { info.image = new URL(req.url).origin + `/c/${row.id}.jpg?v=${row.card}`; info.card = true; }   // video frame (or words-only post)
    }
  }
  return info;
}

async function sharePage(req, env, id, ctx) {
  id = String(id || "").slice(0, 60);
  const site = env.SITE || SITE_DEFAULT;
  const kit = id === "opps" || id.startsWith("opp-");               // 2 Jan 2027: links of the Share kit, /s/opp-…?f=fb
  if (kit && !BOT.test(req.headers.get("User-Agent") || "")) {
    const open = id === "opps" || (await kitItem(env, site, id, siteJSON));
    if (open && req.method === "GET") ctx.waitUntil(kitCount(env, id, new URL(req.url).searchParams.get("f")).catch(() => {}));
    return new Response(null, { status: 302, headers: { Location: site + "opportunities/" + (id === "opps" ? "" : "#" + id), "Cache-Control": "no-store" } });
  }
  const hash = id.startsWith("bsd-") ? "s" + id : id;               // Bang Sport Daily stories are "#sbsd-…" on the site
  const target = kit ? site + "opportunities/" + (id === "opps" ? "" : "#" + id) : site + (new URL(req.url).searchParams.get("l") === "en" ? "?lang=en" : "") + (hash ? "#" + encodeURIComponent(hash).replace(/%2D/g, "-") : "");
  const ua = req.headers.get("User-Agent") || "";
  if (!BOT.test(ua)) return new Response(null, { status: 302, headers: { Location: target, "Cache-Control": "no-store" } });
  const en = new URL(req.url).searchParams.get("l") === "en";
  const i = await shareInfo(req, env, id, en);
  // a shared Facebook/Telegram/TikTok/Instagram post: preview apps are sent to the original, so they show its own photo/video
  if (i.redirect && /^https:\/\//.test(i.redirect)) return new Response(null, { status: 301, headers: { Location: i.redirect, "Cache-Control": "public, max-age=300" } });
  const u0 = new URL(req.url), vq = u0.searchParams.get("v");
  const self = u0.origin + "/s/" + encodeURIComponent(id) + "?" + (en ? "l=en&" : "") + (vq ? "v=" + encodeURIComponent(vq.slice(0, 20)) : "");   // ?v= keeps a new card from Facebook's old copy
  const page = `<!doctype html><html lang="${en ? "en" : "km"}"><head><meta charset="utf-8"><title>${hx(i.title)}</title>
<meta name="description" content="${hx(i.desc)}">
<meta property="og:type" content="${i.video ? "video.other" : "article"}">${i.video ? `<meta property="og:video" content="${hx(i.video)}"><meta property="og:video:secure_url" content="${hx(i.video)}"><meta property="og:video:type" content="${/\.webm$/.test(i.video) ? "video/webm" : "video/mp4"}"><meta property="og:video:width" content="720"><meta property="og:video:height" content="1280">` : ""}<meta property="og:site_name" content="Taprom · Khmer-Asian Media">
<meta property="og:locale" content="${en ? "en_US" : "km_KH"}"><meta property="og:url" content="${hx(self)}">
<meta property="og:title" content="${hx(i.title)}"><meta property="og:description" content="${hx(i.desc)}">
<meta property="og:image" content="${hx(i.image)}">${i.image.includes("/cards/")||i.card?'<meta property="og:image:width" content="1200"><meta property="og:image:height" content="630">':""}
<meta name="twitter:card" content="summary_large_image"><meta name="twitter:title" content="${hx(i.title)}">
<meta name="twitter:description" content="${hx(i.desc)}"><meta name="twitter:image" content="${hx(i.image)}">
<link rel="canonical" href="${hx(self)}"><script>location.replace(${JSON.stringify(target).replace(/</g, "\\u003c")})</script></head><body style="font:18px system-ui,sans-serif;max-width:560px;margin:40px auto;padding:0 16px"><h1>${hx(i.title)}</h1><p>${hx(i.desc)}</p>
<p><a href="${hx(target)}" style="display:inline-block;background:#0a2f9e;color:#fff;padding:12px 20px;border-radius:10px;text-decoration:none">${en ? "Open the story" : "បើកអានរឿងនេះ"}</a></p></body></html>`;   // 20 Dec: a person who still lands here is sent on (robots do not run scripts)
  return new Response(req.method === "HEAD" ? null : page, { headers: { "Content-Type": "text/html; charset=utf-8", "Cache-Control": "public, max-age=300" } });
}

// Card picture for a reader's post: drawn by the writer's or the editor's browser (it has the Khmer fonts), JPEG only.
async function saveCard(req, env, me, id) {
  if (!env.MEDIA) throw fail("storage is not ready", 503);
  const p = await env.DB.prepare("SELECT user_id, status FROM posts WHERE id = ?").bind(id).first();
  if (!p || p.status === "removed") throw fail("not found", 404);
  if (p.user_id !== me.id && !isEditor(me, env)) throw fail("not your post", 403);
  if (new URL(req.url).searchParams.get("d") !== CARD_DESIGN) throw fail("please reload the page", 409);
  const buf = new Uint8Array(await req.arrayBuffer());
  if (buf.length < 2000 || buf.length > 700000) throw fail("card picture must be 2–700 kB");
  if (buf[0] !== 0xff || buf[1] !== 0xd8 || buf[2] !== 0xff) throw fail("card picture must be a JPEG");
  await env.MEDIA.put(`cards/p${id}.jpg`, buf, { httpMetadata: { contentType: "image/jpeg" } });
  const v = now();
  await env.DB.prepare("INSERT INTO post_cards (post_id, v) VALUES (?, ?) ON CONFLICT(post_id) DO UPDATE SET v = excluded.v").bind(id, v).run();
  return json({ ok: true, card: v });
}
async function serveCard(req, env, id) {
  const row = await env.DB.prepare(`SELECT p.status FROM posts p JOIN users u ON u.id = p.user_id JOIN post_cards c ON c.post_id = p.id
    WHERE p.id = ? AND p.status = 'public' AND u.banned = 0`).bind(id).first();
  const obj = row && env.MEDIA ? await env.MEDIA.get(`cards/p${id}.jpg`) : null;
  if (!obj) return new Response("not found", { status: 404 });
  return new Response(req.method === "HEAD" ? null : obj.body, { headers: { "Content-Type": "image/jpeg", "Content-Length": String(obj.size),
    "Cache-Control": "public, max-age=86400", "Access-Control-Allow-Origin": "*", "X-Content-Type-Options": "nosniff" } });
}


// ---------- Pages (9 Dec, Mak): accounts of organisations; for now the site's own ----------
export const PAGES = ["bsd", "radar"];   // Bang Sport Daily, the radar (names and details are on the site)
// Members' Pages ("Create a Page" Part 1, Mak 9 Dec): slug "p<id>"; visible only once the editor approves (status live).
const PAGE_MAX = 3;                  // one person owns at most 3 Pages (pending + live)
const PAGE_KINDS = ["journalist", "official", "business", "organisation"];   // = the badge the Page gets
const RESERVED = ["khmerasian", "khmer_asian", "radar", "bangsportdaily", "bsd", "admin", "editor", "mak", "support", "official"];
const pageSlug = (id) => "p" + id;
const pageOut = (r, full = false) => {
  const o = { slug: pageSlug(r.id), id: r.id, name_km: r.name_km, name_en: r.name_en || "", handle: r.handle, kind: r.kind,
    logo: r.logo ? `/m/${r.logo}` : null, site: r.site, about: r.about || "", created: r.created, type_label: r.type_label || null };
  if (full) Object.assign(o, { status: r.status, why: r.why || null, decided: r.decided || null, owner: r.owner ?? null });
  return o;
};
async function livePage(env, slug) {
  const m = /^p(\d{1,9})$/.exec(slug);
  return m ? env.DB.prepare("SELECT *, (SELECT label FROM page_types t WHERE t.page_id = pages.id) AS type_label FROM pages WHERE id = ? AND status = 'live'").bind(+m[1]).first() : null;
}
async function pageCounts(env) {
  const r = await env.DB.prepare("SELECT page, COUNT(*) AS n FROM page_follows f JOIN users u ON u.id = f.user_id WHERE u.banned = 0 GROUP BY page").all();
  const live = await env.DB.prepare("SELECT *, (SELECT label FROM page_types t WHERE t.page_id = pages.id) AS type_label FROM pages WHERE status = 'live' ORDER BY id").all();
  const out = Object.fromEntries([...PAGES, ...live.results.map((x) => pageSlug(x.id))].map((k) => [k, 0]));
  for (const x of r.results) if (x.page in out) out[x.page] = x.n;
  return json({ pages: out, info: live.results.map((x) => pageOut(x)) });
}
async function followPage(req, env, me, page) {
  if (!PAGES.includes(page) && !(await livePage(env, page))) throw fail("not found", 404);
  const { on } = await req.json().catch(() => ({}));
  if (on === false) await env.DB.prepare("DELETE FROM page_follows WHERE user_id = ? AND page = ?").bind(me.id, page).run();
  else await env.DB.prepare("INSERT OR IGNORE INTO page_follows (user_id, page, created) VALUES (?, ?, ?)").bind(me.id, page, now()).run();
  const c = await env.DB.prepare("SELECT COUNT(*) AS n FROM page_follows WHERE page = ?").bind(page).first();
  return json({ following: on !== false, followers: c.n });
}
async function myPages(env, me) {
  const db = env.DB;
  const own = (await db.prepare("SELECT *, (SELECT label FROM page_types t WHERE t.page_id = pages.id) AS type_label FROM pages WHERE owner = ? AND status != 'removed' ORDER BY created DESC").bind(me.id).all()).results;
  const adm = (await db.prepare(`SELECT pg.*, (SELECT label FROM page_types t WHERE t.page_id = pg.id) AS type_label FROM page_admins a JOIN pages pg ON pg.id = a.page_id WHERE a.user_id = ? AND pg.status = 'live'
      AND IFNULL(pg.owner, 0) != ? ORDER BY pg.name_km`).bind(me.id, me.id).all()).results;
  const out = [], live = await docsLive(env);
  const extra = async (r) => r.status !== "live" ? {} : {
    to_check: (await db.prepare(`SELECT (SELECT COUNT(*) FROM posts p JOIN post_pages pp ON pp.post_id = p.id WHERE pp.page_id = ?1 AND p.status = 'pending' AND p.held_why LIKE 'page check:%')
      + (SELECT COUNT(*) FROM comments c JOIN comment_pages cp ON cp.comment_id = c.id WHERE cp.page_id = ?1 AND c.status = 'pending' AND c.held_why LIKE 'page check:%') AS n`).bind(r.id).first()).n,
    paused: !!(await pageFrozen(env, r.id)), docs: (live || isEditor(me, env)) && (await docAllowed(env, r.id)),
    strikes: (await db.prepare("SELECT COUNT(*) AS n FROM page_strikes WHERE page_id = ? AND created > ?").bind(r.id, now() - STRIKE_DAYS * DAY).first()).n };
  for (const r of own) out.push({ ...pageOut(r, true), role: "owner", admins: r.status === "live" ? await pageAdmins(env, r.id) : [], ...(await extra(r)) });
  for (const r of adm) out.push({ ...pageOut(r), status: "live", role: "admin", ...(await extra(r)) });
  return json({ pages: out, max: PAGE_MAX, max_admins: ADMIN_MAX });
}
// ---------- Create a Page Part 2 (Mak, 12 Dec): admins, «Post as», handover ----------
const ADMIN_MAX = 5;                 // admins besides the owner
async function pageAdmins(env, id) {
  return (await env.DB.prepare(`SELECT u.id, u.name, u.username, u.photo, a.created FROM page_admins a JOIN users u ON u.id = a.user_id
      WHERE a.page_id = ? AND u.banned = 0 ORDER BY a.created, u.id`).bind(id).all()).results;
}
// the person's role on a live Page: owner or admin (the editor counts as owner of an ownerless Page); null = none
async function pageRole(env, me, id) {
  if (!me || !id) return null;
  const page = await env.DB.prepare("SELECT *, (SELECT label FROM page_types t WHERE t.page_id = pages.id) AS type_label FROM pages WHERE id = ? AND status = 'live'").bind(id).first();
  if (!page) return null;
  if (page.owner === me.id) return { page, role: "owner" };
  if (!page.owner && isEditor(me, env)) return { page, role: "owner" };
  const a = await env.DB.prepare("SELECT 1 FROM page_admins WHERE page_id = ? AND user_id = ?").bind(id, me.id).first();
  return a ? { page, role: "admin" } : null;
}
async function canManagePost(env, me, postId, authorId) {
  if (authorId === me.id || isEditor(me, env)) return true;
  const pp = await env.DB.prepare("SELECT page_id FROM post_pages WHERE post_id = ?").bind(postId).first();
  return !!(pp && await pageRole(env, me, pp.page_id));
}
// the Page's own check list: Yellow posts and comments that wait for another owner/admin of the Page
async function pageQueue(env, me, id) {
  const r = await pageRole(env, me, id);
  if (!r) throw fail("not your Page", 403);
  const posts = (await env.DB.prepare(`${POST_SQL} WHERE p.status = 'pending' AND pp.page_id = ? AND p.held_why LIKE 'page check:%' ORDER BY p.created ASC LIMIT 100`).bind(id).all()).results;
  const cms = (await env.DB.prepare(`${COMMENT_SQL} WHERE c.status = 'pending' AND cp.page_id = ? AND c.held_why LIKE 'page check:%' ORDER BY c.created ASC LIMIT 100`).bind(id).all()).results;
  return json({ posts: await signPending(env, posts.map((x) => ({ ...shape(x, env), mine: x.uid === me.id }))), comments: cms.map((x) => ({ ...cshape(x, me), held_why: x.held_why })) });
}
async function pageQueueAction(req, env, me, id, what, itemId) {
  const r = await pageRole(env, me, id);
  if (!r) throw fail("not your Page", 403);
  const { action } = await req.json().catch(() => ({}));
  if (!["approve", "remove"].includes(action)) throw fail("action: approve or remove");
  const db = env.DB;
  const row = what === "posts"
    ? await db.prepare("SELECT p.user_id, p.held_why FROM posts p JOIN post_pages pp ON pp.post_id = p.id WHERE p.id = ? AND pp.page_id = ? AND p.status = 'pending'").bind(itemId, id).first()
    : await db.prepare("SELECT c.user_id, c.held_why FROM comments c JOIN comment_pages cp ON cp.comment_id = c.id WHERE c.id = ? AND cp.page_id = ? AND c.status = 'pending'").bind(itemId, id).first();
  if (!row || !String(row.held_why || "").startsWith("page check:")) throw fail("not found", 404);
  if (row.user_id === me.id && action === "approve") throw fail("another admin of the Page checks your post", 403);
  const table = what === "posts" ? "posts" : "comments";
  await db.prepare(`UPDATE ${table} SET status = ?, held_why = NULL WHERE id = ?`).bind(action === "approve" ? "public" : "removed", itemId).run();
  if (what === "posts" && action === "approve") { await db.prepare("UPDATE doc_files SET approved = IFNULL(approved, ?) WHERE key IN (SELECT key FROM uploads WHERE post_id = ?)").bind(now(), itemId).run(); await cardsSoon(env); }
  await logMod(env, me.id, `page_${what}_${action}`, row.user_id, what === "posts" ? itemId : null, r.page.handle).catch(() => {});
  return pageQueue(env, me, id);
}
// owner: add an admin by @username (they hear it on the bell and can leave at any time)
async function addPageAdmin(req, env, me, id) {
  const r = await pageRole(env, me, id);
  if (!r || r.role !== "owner") throw fail("only the Page's owner can add admins", 403);
  const b = await req.json().catch(() => ({}));
  const uname = String(b.username || "").trim().replace(/^@/, "").toLowerCase();
  if (!uname) throw fail("write the person's @username");
  const u = await env.DB.prepare("SELECT u.id, u.banned, c.adult FROM users u LEFT JOIN consents c ON c.user_id = u.id WHERE LOWER(u.username) = ?").bind(uname).first();
  if (!u || u.banned) throw fail("no member with this @username", 404);
  if (u.id === r.page.owner) throw fail("this is the Page's owner");
  if (!u.adult) throw fail("this member has not confirmed they are 18 or older yet");
  const n = await env.DB.prepare("SELECT COUNT(*) AS n FROM page_admins WHERE page_id = ?").bind(id).first();
  if (n.n >= ADMIN_MAX) throw fail(`a Page can have at most ${ADMIN_MAX} admins`, 429);
  const ins = await env.DB.prepare("INSERT OR IGNORE INTO page_admins (page_id, user_id, added_by, created) VALUES (?, ?, ?, ?)").bind(id, u.id, me.id, now()).run();
  if (ins.meta.changes) await notify(env, u.id, "page_admin", me.id, null, r.page.name_km);
  return json({ admins: await pageAdmins(env, id) });
}
// owner removes an admin, or an admin leaves the Page
async function removePageAdmin(env, me, id, uid) {
  const r = await pageRole(env, me, id);
  if (!r || (r.role !== "owner" && uid !== me.id)) throw fail("only the Page's owner can remove admins", 403);
  await env.DB.prepare("DELETE FROM page_admins WHERE page_id = ? AND user_id = ?").bind(id, uid).run();
  return json({ admins: r.role === "owner" ? await pageAdmins(env, id) : [] });
}
// owner hands the Page to one of its admins; the old owner stays on as an admin
async function handOver(req, env, me, id) {
  const r = await pageRole(env, me, id);
  if (!r || r.role !== "owner") throw fail("only the Page's owner can hand it over", 403);
  const b = await req.json().catch(() => ({}));
  const to = Number(b.user_id);
  if (b.confirm !== true) throw fail("confirm the handover");
  return giveOwner(env, me, r.page, to, me.id);
}
async function giveOwner(env, me, page, to, oldOwner) {
  const db = env.DB;
  if (!(await db.prepare("SELECT 1 FROM page_admins WHERE page_id = ? AND user_id = ?").bind(page.id, to).first())) throw fail("choose one of the Page's admins");
  const n = await db.prepare("SELECT COUNT(*) AS n FROM pages WHERE owner = ? AND status IN ('pending', 'live')").bind(to).first();
  if (n.n >= PAGE_MAX) throw fail(`this person already owns ${PAGE_MAX} Pages`, 429);
  await db.batch([
    db.prepare("UPDATE pages SET owner = ? WHERE id = ?").bind(to, page.id),
    db.prepare("DELETE FROM page_admins WHERE page_id = ? AND user_id = ?").bind(page.id, to),
    ...(oldOwner ? [db.prepare("INSERT OR IGNORE INTO page_admins (page_id, user_id, added_by, created) VALUES (?, ?, ?, ?)").bind(page.id, oldOwner, to, now())] : []),
  ]);
  await notify(env, to, "page_owner", oldOwner || null, null, page.name_km);
  if (me) await logMod(env, me.id, "page_owner", to, null, page.handle).catch(() => {});
  return json({ ok: true });
}
// Create a Page: one short form; waits for the editor (Telegram alert at :47), not visible until approved.
async function createPage(req, env, me) {
  if (!me.adult) throw fail("posting is for people aged 18 or older", 428);
  const b = await req.json().catch(() => ({}));
  const clean = (v, n) => String(v || "").replace(/\s+/g, " ").trim().slice(0, n);
  const name_km = clean(b.name_km, 60), name_en = clean(b.name_en, 60), about = clean(b.about, 160);
  const handle = clean(b.handle, 40).replace(/^@/, "").toLowerCase(), kind = String(b.kind || ""), site = clean(b.site, 300);
  if ([...name_km].length < 2) throw fail("write the Page's name in Khmer");
  if (!/^[a-z0-9_.]{3,30}$/.test(handle) || /^[._]|[._]$/.test(handle)) throw fail("@handle: 3–30 letters a–z, numbers, _ or .");
  if (RESERVED.some((w) => handle.replace(/[._]/g, "").includes(w.replace(/_/g, "")))) throw fail("this @handle is reserved", 409);
  // 18 Dec: "other" = a type the creator writes in; the Page gets the Organisation badge
  const label = kind === "other" ? clean(b.kind_label, 30) : "";
  if (kind === "other" && ([...label].length < 2 || URL_IN_TEXT.test(label) || /[<>@]|\d{6,}/.test(label))) throw fail("write the type in 2–30 letters, no links");
  if (!PAGE_KINDS.includes(kind) && kind !== "other") throw fail("choose what kind of organisation this is");
  if (!/^https:\/\/[^\s/]+\.[^\s]+$/.test(site)) throw fail("give the website or official Facebook page (https://…)");
  if (URL_IN_TEXT.test(about) || PHONE.test(about)) throw fail("no links or phone numbers in “about”");
  const db = env.DB;
  const n = await db.prepare("SELECT COUNT(*) AS n FROM pages WHERE owner = ? AND status IN ('pending', 'live')").bind(me.id).first();
  if (n.n >= PAGE_MAX) throw fail(`one person can own at most ${PAGE_MAX} Pages`, 429);
  if (await db.prepare("SELECT 1 FROM pages WHERE handle = ?").bind(handle).first()) throw fail("this @handle is taken", 409);
  let logo = null;
  if (b.logo) {
    const up = await db.prepare("SELECT key, type FROM uploads WHERE key = ? AND user_id = ? AND post_id IS NULL").bind(String(b.logo), me.id).first();
    if (!up || up.type !== "image") throw fail("the logo must be a photo you uploaded");
    logo = up.key;
    await db.prepare("UPDATE uploads SET post_id = 0 WHERE key = ?").bind(logo).run();   // 0 = a Page logo (cannot be reused in a post)
  }
  const r = await db.prepare(`INSERT INTO pages (owner, name_km, name_en, handle, kind, logo, site, about, status, created)
      VALUES (?, ?, ?, ?, ?, ?, ?, ?, 'pending', ?) RETURNING *`).bind(me.id, name_km, name_en, handle, kind === "other" ? "organisation" : kind, logo, site, about, now()).first();
  if (label) { await db.prepare("INSERT OR REPLACE INTO page_types (page_id, label) VALUES (?, ?)").bind(r.id, label).run(); r.type_label = label; }
  return json({ page: pageOut(r, true) }, 201);
}
// The owner withdraws a request that is still waiting
async function withdrawPage(env, me, id, url) {
  const db = env.DB;
  const r = await db.prepare("DELETE FROM pages WHERE id = ? AND owner = ? AND status IN ('pending', 'declined')").bind(id, me.id).run();
  if (r.meta.changes) return json({ ok: true });
  // 18 Dec (Mak: "Delete page" like "Edit profile"): the OWNER deletes a live Page — it leaves the site at once (its posts
  // with it, as when the editor removes a Page), followers are cleared. Confirm with ?confirm=<handle>.
  const pg = await db.prepare("SELECT * FROM pages WHERE id = ? AND owner = ? AND status = 'live'").bind(id, me.id).first();
  if (!pg) throw fail("not found", 404);
  if ((url && url.searchParams.get("confirm")) !== pg.handle) throw fail("confirm with the Page's @handle");
  await db.batch([db.prepare("UPDATE pages SET status = 'removed', why = 'deleted by the owner', decided = ? WHERE id = ?").bind(now(), id),
    db.prepare("DELETE FROM page_follows WHERE page = ?").bind(pageSlug(id)), db.prepare("DELETE FROM page_admins WHERE page_id = ?").bind(id)]);
  await logMod(env, me.id, "page_deleted_by_owner", me.id, null, pg.handle);
  await cardsSoon(env);
  return json({ ok: true });
}
// 18 Dec (Mak: "Edit page"): the owner or an admin of a live Page — or the owner of a request still waiting — changes the
// Khmer/English name, about, website, logo and a written-in type. The @handle and the editor-approved type (badge) stay.
// A live Page that changes its name is written in the moderation log, so the editor sees it.
async function editPage(req, env, me, id) {
  const db = env.DB, b = await req.json().catch(() => ({}));
  const role = await pageRole(env, me, id);
  const pg = role ? role.page : await db.prepare("SELECT *, (SELECT label FROM page_types t WHERE t.page_id = pages.id) AS type_label FROM pages WHERE id = ? AND owner = ? AND status IN ('pending', 'declined')").bind(id, me.id).first();
  if (!pg) throw fail("not found", 404);
  const clean = (v, n) => String(v ?? "").replace(/\s+/g, " ").trim().slice(0, n);
  const name_km = b.name_km !== undefined ? clean(b.name_km, 60) : pg.name_km, name_en = b.name_en !== undefined ? clean(b.name_en, 60) : pg.name_en;
  const about = b.about !== undefined ? clean(b.about, 160) : pg.about, site = b.site !== undefined ? clean(b.site, 300) : pg.site;
  if ([...name_km].length < 2) throw fail("write the Page's name in Khmer");
  if (!/^https:\/\/[^\s/]+\.[^\s]+$/.test(site)) throw fail("give the website or official Facebook page (https://…)");
  if (URL_IN_TEXT.test(about || "") || PHONE.test(about || "")) throw fail("no links or phone numbers in “about”");
  let logo = pg.logo;
  if (b.logo && b.logo !== pg.logo) {
    const up = await db.prepare("SELECT key, type FROM uploads WHERE key = ? AND user_id = ? AND post_id IS NULL").bind(String(b.logo), me.id).first();
    if (!up || up.type !== "image") throw fail("the logo must be a photo you uploaded");
    logo = up.key;
    await db.prepare("UPDATE uploads SET post_id = 0 WHERE key = ?").bind(logo).run();
  }
  await db.prepare("UPDATE pages SET name_km = ?, name_en = ?, about = ?, site = ?, logo = ? WHERE id = ?").bind(name_km, name_en || "", about || "", site, logo, id).run();
  if (pg.type_label && b.kind_label !== undefined) {
    const label = clean(b.kind_label, 30);
    if ([...label].length < 2 || URL_IN_TEXT.test(label) || /[<>@]|\d{6,}/.test(label)) throw fail("write the type in 2–30 letters, no links");
    await db.prepare("UPDATE page_types SET label = ? WHERE page_id = ?").bind(label, id).run();
  }
  if (pg.status === "live" && (name_km !== pg.name_km || (name_en || "") !== (pg.name_en || ""))) await logMod(env, me.id, "page_renamed", pg.owner || me.id, null, `${pg.handle}: ${pg.name_km} → ${name_km}`);
  const r = await db.prepare("SELECT *, (SELECT label FROM page_types t WHERE t.page_id = pages.id) AS type_label FROM pages WHERE id = ?").bind(id).first();
  return json({ page: pageOut(r, true) });
}
async function modPages(env) {
  const { results } = await env.DB.prepare(`SELECT pg.*, (SELECT label FROM page_types t WHERE t.page_id = pg.id) AS type_label, u.name AS owner_name, u.username AS owner_username, u.photo AS owner_photo
      FROM pages pg LEFT JOIN users u ON u.id = pg.owner WHERE pg.status IN ('pending', 'live') ORDER BY pg.status = 'live', pg.created ASC LIMIT 200`).all();
  const out = [];
  for (const r of results) out.push({ ...pageOut(r, true), owner_name: r.owner_name, owner_username: r.owner_username, owner_photo: r.owner_photo,
    admins: r.status === "live" ? await pageAdmins(env, r.id) : [], paused: !!(await pageFrozen(env, r.id)), docs: await docAllowed(env, r.id),
    strikes: (await env.DB.prepare("SELECT COUNT(*) AS n FROM page_strikes WHERE page_id = ? AND created > ?").bind(r.id, now() - STRIKE_DAYS * DAY).first()).n });
  return json({ pages: out });
}
// Editor: approve (the badge comes with approval; the kind may be corrected), decline (with a reason), remove a live Page
async function modPageAction(req, env, me, id) {
  const db = env.DB, b = await req.json().catch(() => ({}));
  const pg = await db.prepare("SELECT * FROM pages WHERE id = ?").bind(id).first();
  if (!pg) throw fail("not found", 404);
  const a = String(b.action || ""), why = String(b.why || "").trim().slice(0, 300) || null;
  if (a === "approve") {
    const kind = PAGE_KINDS.includes(b.kind) ? b.kind : pg.kind;
    await db.prepare("UPDATE pages SET status = 'live', kind = ?, why = NULL, decided = ? WHERE id = ?").bind(kind, now(), id).run();
    // Badges (agreed 9 Dec): government/business/organisation badges are for Pages; an owner's old one moves to the Page
    if (pg.owner) await db.prepare("DELETE FROM badges WHERE user_id = ? AND kind IN ('official', 'business', 'organisation')").bind(pg.owner).run();
    await notify(env, pg.owner, "page_ok", null, null, pg.name_km);
  } else if (a === "decline" || a === "remove") {
    await db.prepare("UPDATE pages SET status = ?, why = ?, decided = ? WHERE id = ?").bind(a === "decline" ? "declined" : "removed", why, now(), id).run();
    if (a === "remove") await db.prepare("DELETE FROM page_follows WHERE page = ?").bind(pageSlug(id)).run();
    await notify(env, pg.owner, a === "decline" ? "page_no" : "page_removed", null, null, pg.name_km + (why ? " — " + why : ""));
  } else if (a === "resume") {                        // the editor lets a paused Page post again (strikes cleared)
    await db.batch([db.prepare("DELETE FROM page_freeze WHERE page_id = ?").bind(id), db.prepare("DELETE FROM page_strikes WHERE page_id = ?").bind(id)]);
    await notify(env, pg.owner, "page_resumed", null, null, pg.name_km);
  } else if (a === "docs_on" || a === "docs_off") {      // 30 Dec: the editor allows PDF documents Page by Page
    if (pg.status !== "live") throw fail("only a live Page");
    if (a === "docs_on") await db.prepare("INSERT OR IGNORE INTO page_docs (page_id, by_user, created) VALUES (?, ?, ?)").bind(id, me.id, now()).run();
    else await db.prepare("DELETE FROM page_docs WHERE page_id = ?").bind(id).run();
  } else if (a === "owner") {                         // Part 2: give a Page with no owner to one of its admins
    if (pg.status !== "live" || pg.owner) throw fail("only a live Page with no owner");
    await giveOwner(env, null, pg, Number(b.user_id), null);
  } else throw fail("action: approve, decline, remove, resume or owner");
  if (pg.owner) await logMod(env, me.id, "page_" + a, pg.owner, null, pg.handle);
  return modPages(env);
}

// ---------- Bayon (12 Dec): the editor's show/hide decisions on library videos ----------
async function bayonList(env) {
  const { results } = await env.DB.prepare("SELECT vid, action FROM bayon").all();
  return json({ show: results.filter((r) => r.action === "show").map((r) => r.vid), hide: results.filter((r) => r.action === "hide").map((r) => r.vid) },
    200, { "Cache-Control": "max-age=30" });
}
async function bayonAction(req, env, me, vid) {
  const { action } = await req.json().catch(() => ({}));
  if (action === "clear") await env.DB.prepare("DELETE FROM bayon WHERE vid = ?").bind(vid).run();
  else if (action === "show" || action === "hide")
    await env.DB.prepare("INSERT INTO bayon (vid, action, by_user, created) VALUES (?, ?, ?, ?) ON CONFLICT(vid) DO UPDATE SET action = excluded.action, by_user = excluded.by_user, created = excluded.created")
      .bind(vid, action, me.id, now()).run();
  else throw fail("action: show, hide or clear");
  await logMod(env, me.id, "bayon_" + action, me.id, null, vid).catch(() => {});
  return bayonList(env);
}

// ---------- follow and the bell (8 Dec) ----------
async function follow(req, env, me, id) {
  if (id === me.id) throw fail("you cannot follow yourself");
  const { on } = await req.json().catch(() => ({}));
  const u = await env.DB.prepare("SELECT id FROM users WHERE id = ? AND banned = 0").bind(id).first();
  if (!u) throw fail("not found", 404);
  if (on === false) await env.DB.prepare("DELETE FROM follows WHERE follower = ? AND followee = ?").bind(me.id, id).run();
  else {
    const n = await env.DB.prepare("SELECT COUNT(*) AS n FROM follows WHERE follower = ? AND created > ?").bind(me.id, now() - DAY).first();
    if (n.n >= 200) throw fail("limit: 200 follows a day", 429);
    const ins = await env.DB.prepare("INSERT OR IGNORE INTO follows (follower, followee, created) VALUES (?, ?, ?)").bind(me.id, id, now()).run();
    if (ins.meta.changes) await notify(env, id, "follow", me.id, null, null);
  }
  const c = await env.DB.prepare("SELECT COUNT(*) AS n FROM follows WHERE followee = ?").bind(id).first();
  return json({ following: on !== false, followers: c.n });
}
async function followList(env, id, which) {
  const sql = which === "followers"
    ? "SELECT u.id, u.name, u.username, u.photo, bd.kind AS badge FROM follows f JOIN users u ON u.id = f.follower LEFT JOIN badges bd ON bd.user_id = u.id WHERE f.followee = ? AND u.banned = 0 ORDER BY f.created DESC LIMIT 200"
    : "SELECT u.id, u.name, u.username, u.photo, bd.kind AS badge FROM follows f JOIN users u ON u.id = f.followee LEFT JOIN badges bd ON bd.user_id = u.id WHERE f.follower = ? AND u.banned = 0 ORDER BY f.created DESC LIMIT 200";
  const { results } = await env.DB.prepare(sql).bind(id).all();
  return json({ users: results.map((r) => ({ id: r.id, name: r.name, username: r.username, photo: r.photo, badge: r.badge || null })) });
}
async function followingFeed(url, env, me) {
  const before = Number(url.searchParams.get("before")) || now() + 1;
  const { results } = await env.DB.prepare(`${POST_SQL} WHERE p.status = 'public' AND u.banned = 0 AND p.created < ?1
      AND ((pp.page_id IS NULL AND p.user_id IN (SELECT followee FROM follows WHERE follower = ?2))
        OR (pg.status = 'live' AND 'p' || pp.page_id IN (SELECT page FROM page_follows WHERE user_id = ?2)))
      ORDER BY p.created DESC LIMIT 50`).bind(before, me.id).all();
  return json({ posts: results.map((r) => shape(r, env)) });
}

// Who should hear about something done to a story: the writer of a reader post ('u<id>').
async function storyOwner(env, story) {
  const m = /^u(\d+)$/.exec(story || "");
  if (!m) return null;
  const r = await env.DB.prepare("SELECT user_id FROM posts WHERE id = ? AND status = 'public'").bind(+m[1]).first();
  return r ? r.user_id : null;
}
async function notifyOwner(env, story, kind, actor) {
  const owner = await storyOwner(env, story);
  if (owner) await notify(env, owner, kind, actor, story, null);
}
async function notify(env, user, kind, actor, story, text) {
  if (!user || user === actor) return;
  if (actor && ["like", "repost", "follow"].includes(kind)) {     // one note per person and thing (liking again does not ring twice)
    const dup = await env.DB.prepare("SELECT 1 FROM notes WHERE user_id = ? AND kind = ? AND actor_id = ? AND IFNULL(story,'') = ?").bind(user, kind, actor, story || "").first();
    if (dup) return;
  }
  await env.DB.prepare("INSERT INTO notes (user_id, kind, actor_id, story, text, created) VALUES (?, ?, ?, ?, ?, ?)")
    .bind(user, kind, actor || null, story || null, text || null, now()).run();
}
async function announcements(env) {
  const { results } = await env.DB.prepare("SELECT id, text_km, text_en, link, created FROM announcements WHERE removed = 0 ORDER BY id DESC LIMIT 20").all();
  return json({ announcements: results }, 200, { "Cache-Control": "max-age=30" });
}
async function announce(req, env) {
  const b = await req.json().catch(() => ({}));
  const km = String(b.text_km || "").trim().slice(0, 600), en = String(b.text_en || "").trim().slice(0, 600);
  const link = String(b.link || "").trim().slice(0, 300);
  if (!km && !en) throw fail("write the announcement first");
  if (link && !/^https:\/\//.test(link)) throw fail("the link must start with https://");
  const r = await env.DB.prepare("INSERT INTO announcements (text_km, text_en, link, created) VALUES (?, ?, ?, ?)").bind(km || en, en || null, link || null, now()).run();
  return json({ id: r.meta.last_row_id }, 201);
}
async function listNotes(env, me) {
  const { results } = await env.DB.prepare(`SELECT n.id, n.kind, n.story, n.text, n.created, n.seen, u.id AS aid, u.name, u.username, u.photo
      FROM notes n LEFT JOIN users u ON u.id = n.actor_id WHERE n.user_id = ? AND (u.id IS NULL OR u.banned = 0) ORDER BY n.id DESC LIMIT 60`).bind(me.id).all();
  const ann = (await env.DB.prepare("SELECT id, text_km, text_en, link, created FROM announcements WHERE removed = 0 ORDER BY id DESC LIMIT 10").all()).results;
  const seen = await env.DB.prepare("SELECT last_id FROM ann_seen WHERE user_id = ?").bind(me.id).first();
  const last = seen ? seen.last_id : 0;
  const items = results.map((r) => ({ id: r.id, kind: r.kind, story: r.story, text: r.text, created: r.created, seen: !!r.seen,
    actor: r.aid ? { id: r.aid, name: r.name, username: r.username, photo: r.photo } : null }));
  const anns = ann.map((a) => ({ ...a, kind: "announce", seen: a.id <= last || a.created < (me.created || 0) }));
  const unread = items.filter((x) => !x.seen).length + anns.filter((x) => !x.seen).length;
  return json({ notes: items, announcements: anns, unread });
}
async function seenNotes(env, me) {
  await env.DB.prepare("UPDATE notes SET seen = 1 WHERE user_id = ? AND seen = 0").bind(me.id).run();
  const a = await env.DB.prepare("SELECT MAX(id) AS m FROM announcements").first();
  await env.DB.prepare("INSERT INTO ann_seen (user_id, last_id) VALUES (?, ?) ON CONFLICT(user_id) DO UPDATE SET last_id = excluded.last_id").bind(me.id, a.m || 0).run();
  return json({ ok: true });
}


// ---------- chat (8 Dec) — the 5 rules Mak agreed: see RULES.md "Chat" ----------
const CHAT_KEEP = 180 * DAY;            // messages are kept 6 months at most
const CHAT_WARN = 14 * DAY;             // members are told in the bell 2 weeks before
const MONEY = ["ផ្ទេរលុយ", "ផ្ទេរប្រាក់", "ខ្ចីលុយ", "កម្ចី", "បង់ប្រាក់", "ឈ្នះរង្វាន់", "លេខគណនី", "គណនីធនាគារ", "វិនិយោគ", "ចំណេញ",
  "aba pay", "aba:", "acleda:", "wing bank", "western union", "usdt", "crypto", "bitcoin", "loan", "deposit", "send money", "transfer money",
  "bank account", "account number", "otp", "prize", "investment", "profit"];
export function chatHoldReason(text) {
  const t = text.toLowerCase();
  if (PHONE.test(text)) return "phone number";
  if (anyWord(t, MONEY)) return "money words";   // 20 Dec (audit #9): whole words — "ABA Bank", "abandoned", "Kaba" are fine
  return null;
}
const pair = (x, y) => (x < y ? [x, y] : [y, x]);
async function mutual(env, x, y) {
  const r = await env.DB.prepare("SELECT (SELECT 1 FROM follows WHERE follower = ?1 AND followee = ?2) AS ab, (SELECT 1 FROM follows WHERE follower = ?2 AND followee = ?1) AS ba").bind(x, y).first();
  return !!(r.ab && r.ba);
}
async function blockedEither(env, x, y) {
  return !!(await env.DB.prepare("SELECT 1 FROM chat_blocks WHERE (blocker = ?1 AND blocked = ?2) OR (blocker = ?2 AND blocked = ?1)").bind(x, y).first());
}
async function chatAccepted(env, me) {
  return !!(await env.DB.prepare("SELECT 1 FROM chat_ok WHERE user_id = ?").bind(me.id).first());
}
async function listChats(env, me) {
  const { results } = await env.DB.prepare(`SELECT c.id, c.last_at, CASE WHEN c.a = ?1 THEN c.b ELSE c.a END AS other,
      u.name, u.username, u.photo, bd.kind AS badge,
      (SELECT text FROM messages WHERE chat_id = c.id AND (status = 'sent' OR sender = ?1) ORDER BY id DESC LIMIT 1) AS last_text,
      (SELECT COUNT(*) FROM messages WHERE chat_id = c.id AND sender != ?1 AND status = 'sent' AND seen = 0) AS unread,
      (SELECT 1 FROM chat_blocks WHERE blocker = ?1 AND blocked = (CASE WHEN c.a = ?1 THEN c.b ELSE c.a END)) AS i_blocked
    FROM chats c JOIN users u ON u.id = (CASE WHEN c.a = ?1 THEN c.b ELSE c.a END) LEFT JOIN badges bd ON bd.user_id = u.id
    WHERE (c.a = ?1 OR c.b = ?1) AND u.banned = 0 ORDER BY c.last_at DESC LIMIT 100`).bind(me.id).all();
  const chats = results.map((r) => ({ id: r.id, last_at: r.last_at, last_text: r.last_text, unread: r.unread, i_blocked: !!r.i_blocked,
    user: { id: r.other, name: r.name, username: r.username, photo: r.photo, badge: r.badge || null } }));
  return json({ chats, unread: chats.reduce((n, c) => n + c.unread, 0), accepted: await chatAccepted(env, me) });
}
async function openChat(req, env, me) {
  const { to } = await req.json().catch(() => ({}));
  const other = Number(to);
  if (!other || other === me.id) throw fail("choose someone to message");
  if (!(await chatAccepted(env, me))) throw fail("please read and accept the chat rules first", 428);
  const u = await env.DB.prepare("SELECT id FROM users WHERE id = ? AND banned = 0").bind(other).first();
  if (!u) throw fail("not found", 404);
  if (!(await mutual(env, me.id, other))) throw fail("you can message someone only when you both follow each other", 403);
  if (await blockedEither(env, me.id, other)) throw fail("you cannot message this member", 403);
  const [a, b] = pair(me.id, other);
  await env.DB.prepare("INSERT OR IGNORE INTO chats (a, b, created, last_at) VALUES (?, ?, ?, ?)").bind(a, b, now(), now()).run();
  const c = await env.DB.prepare("SELECT id FROM chats WHERE a = ? AND b = ?").bind(a, b).first();
  return json({ chat: c.id });
}
async function chatAction(req, env, me, id, what, url) {
  const c = await env.DB.prepare("SELECT * FROM chats WHERE id = ? AND (a = ?2 OR b = ?2)").bind(id, me.id).first();
  if (!c) throw fail("not found", 404);
  const other = c.a === me.id ? c.b : c.a;
  if (what === "messages" && req.method === "GET") {
    const after = Number(url.searchParams.get("after")) || 0;
    const { results } = await env.DB.prepare(`SELECT id, sender, text, created, status, seen FROM messages WHERE chat_id = ? AND id > ?
        AND (status = 'sent' OR (status = 'held' AND sender = ?)) ORDER BY id DESC LIMIT 100`).bind(id, after, me.id).all();
    const ou = await env.DB.prepare(`SELECT u.id, u.name, u.username, u.photo, bd.kind AS badge FROM users u LEFT JOIN badges bd ON bd.user_id = u.id WHERE u.id = ?`).bind(other).first();
    return json({ messages: results.reverse(), user: ou, mutual: await mutual(env, me.id, other),
      blocked: !!(await env.DB.prepare("SELECT 1 FROM chat_blocks WHERE blocker = ? AND blocked = ?").bind(me.id, other).first()),
      they_blocked: !!(await env.DB.prepare("SELECT 1 FROM chat_blocks WHERE blocker = ? AND blocked = ?").bind(other, me.id).first()) });
  }
  if (req.method !== "POST") throw fail("not found", 404);
  const b = await req.json().catch(() => ({}));
  if (what === "messages") {
    if (!(await chatAccepted(env, me))) throw fail("please read and accept the chat rules first", 428);
    const text = String(b.text || "").trim().slice(0, 1000);
    if (!text) throw fail("write a message first");
    if (b.media || b.file) throw fail("chat is text and links only");
    if (!(await mutual(env, me.id, other))) throw fail("you can message someone only when you both follow each other", 403);
    if (await blockedEither(env, me.id, other)) throw fail("you cannot message this member", 403);
    const limit = me.trusted ? 300 : 30;
    const n = await env.DB.prepare("SELECT COUNT(*) AS n FROM messages WHERE sender = ? AND created > ?").bind(me.id, now() - DAY).first();
    if (n.n >= limit) throw fail(`limit: ${limit} messages a day`, 429);
    const why = chatHoldReason(text);
    const r = await env.DB.prepare("INSERT INTO messages (chat_id, sender, text, created, status, held_why) VALUES (?, ?, ?, ?, ?, ?)")
      .bind(id, me.id, text, now(), why ? "held" : "sent", why).run();
    if (!why) await env.DB.prepare("UPDATE chats SET last_at = ? WHERE id = ?").bind(now(), id).run();
    return json({ message: { id: r.meta.last_row_id, sender: me.id, text, created: now(), status: why ? "held" : "sent", held_why: why } }, 201);
  }
  if (what === "read") {
    await env.DB.prepare("UPDATE messages SET seen = 1 WHERE chat_id = ? AND sender != ? AND seen = 0").bind(id, me.id).run();
    return json({ ok: true });
  }
  if (what === "block") {
    if (b.on === false) await env.DB.prepare("DELETE FROM chat_blocks WHERE blocker = ? AND blocked = ?").bind(me.id, other).run();
    else await env.DB.prepare("INSERT OR IGNORE INTO chat_blocks (blocker, blocked, created) VALUES (?, ?, ?)").bind(me.id, other, now()).run();
    return json({ blocked: b.on !== false });
  }
  if (what === "report") {
    await env.DB.prepare("INSERT INTO chat_reports (chat_id, reporter, reason, created) VALUES (?, ?, ?, ?)").bind(id, me.id, String(b.reason || "").slice(0, 300), now()).run();
    return json({ ok: true });
  }
  throw fail("not found", 404);
}
// Editor: only reported chats (last 30 messages) and messages held by the automatic check. Nothing else is shown.
async function modChats(env) {
  const reps = (await env.DB.prepare(`SELECT r.id, r.chat_id, r.reason, r.created, r.reporter, u.name AS reporter_name, c.a, c.b
      FROM chat_reports r JOIN chats c ON c.id = r.chat_id JOIN users u ON u.id = r.reporter WHERE r.status = 'open' ORDER BY r.id DESC LIMIT 30`).all()).results;
  const out = [];
  for (const r of reps) {
    const msgs = (await env.DB.prepare(`SELECT m.id, m.sender, u.name, m.text, m.created, m.status FROM messages m JOIN users u ON u.id = m.sender
        WHERE m.chat_id = ? ORDER BY m.id DESC LIMIT 30`).bind(r.chat_id).all()).results.reverse();
    const names = await env.DB.prepare("SELECT id, name FROM users WHERE id IN (?, ?)").bind(r.a, r.b).all();
    out.push({ ...r, people: names.results, messages: msgs });
  }
  const held = (await env.DB.prepare(`SELECT m.id, m.chat_id, m.sender, u.name, m.text, m.held_why, m.created FROM messages m JOIN users u ON u.id = m.sender
      WHERE m.status = 'held' ORDER BY m.id LIMIT 100`).all()).results;
  return json({ reports: out, held });
}
async function modChatAction(req, env, me, kind, id) {
  const { action } = await req.json().catch(() => ({}));
  if (kind === "message") {
    if (action === "approve") {
      const m = await env.DB.prepare("SELECT chat_id FROM messages WHERE id = ? AND status = 'held'").bind(id).first();
      await env.DB.prepare("UPDATE messages SET status = 'sent', held_why = NULL WHERE id = ? AND status = 'held'").bind(id).run();
      if (m) await env.DB.prepare("UPDATE chats SET last_at = ? WHERE id = ?").bind(now(), m.chat_id).run();
    } else if (action === "remove") await env.DB.prepare("UPDATE messages SET status = 'removed' WHERE id = ?").bind(id).run();
    else throw fail("action: approve or remove");
  } else {
    if (action !== "done") throw fail("action: done");
    await env.DB.prepare("UPDATE chat_reports SET status = 'done' WHERE id = ?").bind(id).run();
  }
  await logMod(env, me.id, "chat_" + kind + "_" + action, null, null, String(id));
  return json({ ok: true });
}
// Daily: tell members 2 weeks before old messages are deleted (bell), then delete messages older than 6 months.
export async function chatRetention(env, time = Date.now()) {
  const t = Math.floor(time / 1000), db = env.DB;
  const soon = (await db.prepare(`SELECT c.id, c.a, c.b, MIN(m.created) AS oldest, MAX(m.created) AS newest_due FROM chats c JOIN messages m ON m.chat_id = c.id
      WHERE m.created <= ?1 AND m.created > c.warned GROUP BY c.id`).bind(t - CHAT_KEEP + CHAT_WARN).all()).results;
  for (const c of soon) {
    const day = new Date((c.oldest + CHAT_KEEP) * 1000).toISOString().slice(0, 10);
    for (const [u, o] of [[c.a, c.b], [c.b, c.a]]) await notify(env, u, "chat_expiring", o, null, day);
    await db.prepare("UPDATE chats SET warned = ? WHERE id = ?").bind(c.newest_due, c.id).run();
  }
  const del = await db.prepare("DELETE FROM messages WHERE created <= ?").bind(t - CHAT_KEEP).run();
  await db.prepare("DELETE FROM chat_reports WHERE created <= ?").bind(t - CHAT_KEEP).run();
  return { warned: soon.length, deleted: del.meta.changes };
}

// ---------- «សួរតាព្រហ្ម / Ask Taprom» — an information desk in Khmer and English (Mak, 22 Dec 2026) ----------
// Not a trained model: Gemini answers ONLY from a library — official pages the editor approved (docs/ask-library.json,
// re-read every week by the "Ask library" workflow), checked answers the editor wrote, and Taprom's radar stories.
// Every answer shows its sources and the date they were checked; when the library does not cover a question, it says
// so and points to the official office — and the question is listed for the editor. PRIVATE: editors only for now.
const ASK_PUBLIC = false;
const ASK_PER_USER_DAY = 20, ASK_ALL_DAY = 300;
let ASKLIB = null;
// ---------- «ឯកសារកម្ពុជា / Cambodia Publications» (Mak, 25 Dec 2026) — PRIVATE: editors only for now ----------
// The list is docs/publications.json: title, author, date, our own 3–5 sentence summary, official link — never the files.
// Here: the editor's corrections of a summary, "checked" and "hidden". Ask uses the same list, with these corrections.
async function pubMarks(req, env, me, m, id) {
  if (!isEditor(me, env)) throw fail("editors only", 403);
  if (m === "GET" && !id) return json({ marks: (await env.DB.prepare("SELECT m.pub, m.state, m.sum_km, m.sum_en, m.updated, t.title_km FROM pub_marks m LEFT JOIN pub_titles t ON t.pub = m.pub").all()).results, desk: await deskOver(env, true) });
  if (m !== "POST" || !id) throw fail("not found", 404);
  const b = await req.json().catch(() => ({}));
  if (!["draft", "ok", "hide"].includes(b.state)) throw fail("state: draft, ok or hide", 400);
  const txt = (x) => (x === null || x === undefined ? null : String(x).trim().slice(0, 1500) || null);
  await deskBefore(env, id, b.state, me.id);                 // 31 Dec: an Opportunity changed here can be undone at the Desk
  await env.DB.prepare("INSERT INTO pub_marks (pub, state, sum_km, sum_en, by_user, updated) VALUES (?, ?, ?, ?, ?, ?) ON CONFLICT(pub) DO UPDATE SET state = excluded.state, sum_km = excluded.sum_km, sum_en = excluded.sum_en, by_user = excluded.by_user, updated = excluded.updated")
    .bind(id, b.state, txt(b.sum_km), txt(b.sum_en), me.id, now()).run();
  if ("title_km" in b) {                                     // 29 Dec: his Khmer title; empty = back to ours. The original title is never changed: citations need it
    const tk = String(b.title_km || "").replace(/\s+/g, " ").trim().slice(0, 400);
    if (tk) await env.DB.prepare("INSERT INTO pub_titles (pub, title_km, by_user, updated) VALUES (?, ?, ?, ?) ON CONFLICT(pub) DO UPDATE SET title_km = excluded.title_km, by_user = excluded.by_user, updated = excluded.updated").bind(id, tk, me.id, now()).run();
    else await env.DB.prepare("DELETE FROM pub_titles WHERE pub = ?").bind(id).run();
  }
  ASKLIB = null;
  return json({ ok: true });
}
let ASKPLACES = null;
async function askPlacesData(env) {
  if (ASKPLACES && Date.now() - ASKPLACES.at < 30 * 60e3) return ASKPLACES.d;
  const d = await siteJSON(env.ASK_SITE || env.SITE_URL || "https://taprom.com/", "ask-places.json");
  if (d?.P) ASKPLACES = { at: Date.now(), d };
  return ASKPLACES?.d || null;
}
let ASKHEALTH = null;                                      // 28 Dec: public hospitals and health centres (askhealth.js), read only when a question is about them
async function askHealthData(env) {
  if (ASKHEALTH && Date.now() - ASKHEALTH.at < 60 * 60e3) return ASKHEALTH.d;
  const d = await siteJSON(env.ASK_SITE || env.SITE_URL || "https://taprom.com/", "ask-health.json");
  if (d?.F) ASKHEALTH = { at: Date.now(), d };
  return ASKHEALTH?.d || null;
}
let ASKSERV = null;                                        // 26 Dec 22:43: the 262 services of the khan, city and district halls (askservices.js)
async function askServicesData(env) {
  if (ASKSERV && Date.now() - ASKSERV.at < 30 * 60e3) return ASKSERV.d;
  const d = await siteJSON(env.ASK_SITE || env.SITE_URL || "https://taprom.com/", "ask-services.json");
  if (d?.cards) ASKSERV = { at: Date.now(), d };
  return ASKSERV?.d || null;
}
async function askLibrary(env) {
  if (ASKLIB && Date.now() - ASKLIB.at < 10 * 60e3) return ASKLIB.chunks;
  const site = env.ASK_SITE || env.SITE_URL || "https://taprom.com/";
  const [lib, radar, pubs, marks] = await Promise.all([siteJSON(site, "ask-library.json"), siteJSON(site, "radar-new.json"), siteJSON(site, "publications.json"),
    env.DB.prepare("SELECT m.pub, m.state, m.sum_km, m.sum_en, m.updated, t.title_km FROM pub_marks m LEFT JOIN pub_titles t ON t.pub = m.pub").all().then((r) => Object.fromEntries(r.results.map((x) => [x.pub, x]))).catch(() => ({}))]);
  const chunks = [];
  for (const d of lib?.docs || [])
    for (const c of d.chunks || []) chunks.push({ name: d.name, url: d.url, checked: d.checked, kind: d.kind || "official", topic: d.topic, level: d.level, text: c });
  for (const r of radar?.stories || []) {
    const text = [r.title_km, r.brief_km, r.title_en || r.title, r.brief_en].filter(Boolean).join("\n");
    if (text) chunks.push({ name: "តាព្រហ្ម · Taprom radar", url: site + "s/" + r.key, checked: (r.published || r.latest || "").slice(0, 10), kind: "news", text, at: r.published || r.latest || "" });
  }
  for (const d of pubs?.items || []) {                      // 25 Dec: publications — our summary only, so an answer points to the report
    const k = marks[d.id] || {};
    if (k.state === "hide") continue;
    const text = [k.title_km || d.title_km, d.title, `${(d.authors || []).join(", ")} · ${d.publisher} · ${d.date}`, k.sum_km || d.sum_km, k.sum_en || d.sum_en].filter(Boolean).join("\n");
    chunks.push({ name: `${d.title.slice(0, 110)} (${d.publisher.split(/[,(]/)[0].trim()}, ${d.date.slice(0, 4)})`, url: d.url, checked: d.checked, kind: "pub", text, authors: d.authors || [] });
  }
  ASKLIB = { at: Date.now(), chunks };
  return chunks;
}
// 22 Dec 20:25 (Mak: "7 out of 7 could not answer"): Wikipedia (free, no key) is looked up live for places and general
// facts — never for fees, documents or deadlines (official pages and the editor's notes only).
async function askWiki(env, q, km, exact = false) {            // exact = the page with this title (a person), not a search
  const out = [], langs = km ? ["km", "en"] : ["en"];
  const latin = (q.match(/[A-Za-z][A-Za-z0-9'-]+/g) || []).join(" ");
  await Promise.all(langs.map(async (lg) => {
    const term = lg === "en" && km ? latin : km ? askCore(q) : q.replace(/^(what|who|where|when|why|how|which)\b( (is|are|was|were|did|do|does|to|can))?( the)?/i, "").replace(/[?!.]/g, " ").trim();   // the subject, not the whole sentence
    if (!term || term.length < 3) return;
    const base = env.WIKI_BASE ? `${env.WIKI_BASE}${lg}/w/api.php` : `https://${lg}.wikipedia.org/w/api.php`;
    const u = `${base}?action=query&${exact ? `titles=${encodeURIComponent(term)}&redirects=1` : `generator=search&gsrsearch=${encodeURIComponent(term)}&gsrlimit=2`}&prop=extracts%7Cinfo&inprop=url&explaintext=1&exchars=2500&format=json&origin=*`;
    try {
      const r = await fetch(u, { headers: { "User-Agent": "TapromAsk/1.0 (https://taprom.com)" }, cf: { cacheTtl: 3600, cacheEverything: true } });
      if (!r.ok) return;
      const d = await r.json();
      for (const pg of Object.values(d?.query?.pages || {})) {
        if (pg.extract && pg.extract.length > 80 && !(exact && /may (also )?refer to/.test(pg.extract.slice(0, 200))))
          out.push({ name: `Wikipedia (${lg === "km" ? "ខ្មែរ" : "English"}) · ${pg.title}`, url: pg.fullurl, checked: new Date().toISOString().slice(0, 10), kind: "wiki", text: pg.extract });
      }
    } catch (e) { console.log("ask wiki", lg, e); }
  }));
  return out;
}
// 22 Dec 20:39 (Mak chose): official matters (visa, passport, fees, tax, law…) are answered ONLY from checked sources;
// other questions without a source get a GENERAL AI answer, clearly marked «មិនបានត្រួតពិនិត្យ».
async function askNoteChunks(env) {
  const { results } = await env.DB.prepare("SELECT id, title, text, url, checked FROM ask_notes ORDER BY id DESC LIMIT 300").all();
  return results.map((n) => ({ name: n.title, url: n.url || `ask-note:${n.id}`, checked: n.checked, kind: "note", text: n.title + "\n" + n.text }));
}
// the drafts waiting for Mak's check (a note with the same title replaces a draft)
async function askDrafts(env) {
  const [lib, notes] = await Promise.all([askLibrary(env), askNoteChunks(env)]), have = new Set(notes.map((n) => n.name));
  return lib.filter((c) => c.kind === "draft" && !have.has(c.name)).map((c) => ({ title: c.name, text: c.text, url: c.url, checked: c.checked, level: c.level }));
}
async function askNotes(req, env, me, m, id) {
  if (!isEditor(me, env)) throw fail("editors only", 403);
  if (m === "GET") return json({ notes: (await env.DB.prepare("SELECT * FROM ask_notes ORDER BY id DESC").all()).results, drafts: await askDrafts(env) });
  if (m === "DELETE" && id) { await env.DB.prepare("DELETE FROM ask_notes WHERE id = ?").bind(id).run(); return json({ ok: true }); }
  if (m !== "POST") throw fail("not found", 404);
  const b = await req.json().catch(() => ({}));
  const title = String(b.title || "").trim().slice(0, 200), text = String(b.text || "").trim().slice(0, 6000);
  const url = String(b.url || "").trim().slice(0, 300), checked = /^\d{4}-\d{2}-\d{2}$/.test(b.checked || "") ? b.checked : new Date().toISOString().slice(0, 10);
  if (title.length < 3 || text.length < 10) throw fail("write a title and the checked answer", 400);
  if (url && !/^https:\/\/[^\s]+$/.test(url)) throw fail("the link must start with https://", 400);
  const lang = KHMER_RX.test(title + text) ? "km" : "en";
  if (id) await env.DB.prepare("UPDATE ask_notes SET title = ?, text = ?, lang = ?, url = ?, checked = ? WHERE id = ?").bind(title, text, lang, url || null, checked, id).run();
  else await env.DB.prepare("INSERT INTO ask_notes (title, text, lang, url, checked, by_user, created) VALUES (?, ?, ?, ?, ?, ?, ?)").bind(title, text, lang, url || null, checked, me.id, now()).run();
  return json({ ok: true }, id ? 200 : 201);
}
// 23 Dec (Mak: "AI speed and next-question chips"): ONE Gemini call per question, streamed word by word to the page.
// The model answers in a plain format (MODE / ANSWER / NEXT) so the answer can be sent while it is written:
//   sourced = from the numbered sources, with [n]; general = own knowledge, marked unchecked (never for official matters);
//   none = official matter with no checked source; refused = a topic this desk does not cover.
// 26 Dec (Mak: "free of charge first"): with GEMINI_FREE_KEY (a Google project WITHOUT billing) Ask uses only that key, never the paid one.
// Each model has its own free number of questions a day: the two good ones first (about 20 each), then the light one (about 500).
// A model whose day is used up is skipped until midnight in California (15:00 in Cambodia; 14:00 in summer), when Google counts again.
const ASK_FREE = ["gemini-3.6-flash", "gemini-3.8-flash", "gemini-3.5-flash-lite", "gemini-3.1-flash-lite"], ASK_PAID = ["gemini-3.6-flash", "gemini-3.5-flash-lite"];
// Free calls can hang for minutes (26 Dec: 137 s). So: one good model starts; if it has not begun to write in 3 s the light one starts too,
// and the first to write gives the answer. A slow model rests 10 minutes. What is slow or used up is kept in bot_settings ("ask_models"),
// because every copy of the server has its own memory (the first live check waited 5–12 s for that reason).
const ASK_HEDGE_MS = 3000, ASK_LAST_MS = 14000, askKey = (env) => env.GEMINI_FREE_KEY || env.GEMINI_API_KEY;
const within = (p, ms) => { let t; return Promise.race([p, new Promise((_, no) => { t = setTimeout(() => no(new Error("too slow")), ms); })]).finally(() => clearTimeout(t)); };
const pacificDay = () => new Date().toLocaleDateString("en-CA", { timeZone: "America/Los_Angeles" });
async function askModels(env) {
  const row = await env.DB.prepare("SELECT v FROM bot_settings WHERE k = 'ask_models'").first().catch(() => null);
  try { return { slow: {}, dry: {}, ...JSON.parse(row?.v || "{}") }; } catch (e) { return { slow: {}, dry: {} }; }
}
async function askMark(env, kind, model, value) {
  const m = await askModels(env); m[kind][model] = value;
  await env.DB.prepare("INSERT INTO bot_settings (k, v) VALUES ('ask_models', ?) ON CONFLICT(k) DO UPDATE SET v = excluded.v").bind(JSON.stringify({ slow: m.slow, dry: m.dry })).run().catch(() => {});
}
async function askTry(env, model, prompt, stream, stop) {        // → an open answer, or throws { why }
  const base = env.GEMINI_BASE || "https://generativelanguage.googleapis.com";
  const gen = { temperature: model.includes("lite") ? 0.2 : 0.4, thinkingConfig: model.startsWith("gemini-3") ? { thinkingLevel: "low" } : { thinkingBudget: 0 } };
  const r = await fetch(`${base}/v1beta/models/${model}:${stream ? "streamGenerateContent?alt=sse" : "generateContent"}`, { method: "POST", signal: stop.signal,
    headers: { "Content-Type": "application/json", "x-goog-api-key": askKey(env) },
    body: JSON.stringify({ contents: [{ parts: [{ text: prompt }] }], generationConfig: gen }) }).catch(() => null);
  if (r?.ok) {
    if (!stream) return { r, stream, model };
    const rd = r.body.getReader(); return { r, rd, first: await rd.read(), stream, model };
  }
  const body = r ? await r.text().catch(() => "") : "", why = r ? body.match(/"message":\s*"([^"]{0,120})/)?.[1] || "" : "no connection";
  console.log("ask gemini", model, r?.status, why);
  const dry = r?.status === 429 && /PerDay/i.test(body);
  if (dry) await askMark(env, "dry", model, pacificDay());
  throw Object.assign(new Error(`${r ? r.status : 0} ${why}`), { dry });
}
async function askStream(env, prompt, stream, again = false) {
  // yields text pieces; streamGenerateContent (SSE) for the page, generateContent for tests/health
  const models = env.ASK_MODELS ? env.ASK_MODELS.split(",") : env.GEMINI_FREE_KEY ? ASK_FREE : [env.GEMINI_MODEL || ASK_PAID[0], ASK_PAID[1]];
  const st = await askModels(env), day = pacificDay(), isDry = (m) => st.dry[m] === day;
  const lites = models.filter((m) => m.includes("lite")), lights = lites.length ? lites : models.slice(-1);       // 26 Dec: two light models, each with its own free questions
  const light = lights.find((m) => !isDry(m)) || lights[0], good = models.filter((m) => !lights.includes(m)).find((m) => !isDry(m) && !((st.slow[m] || 0) > Date.now()));
  const run = (m) => { const stop = new AbortController(); return { m, stop, p: askTry(env, m, prompt, stream, stop) }; };
  const a = good ? run(good) : null;
  let aErr = null;
  if (a) {
    try { return await within(a.p, ASK_HEDGE_MS); } catch (e) { aErr = e; }                     // "too slow" = still trying
  }
  const waiting = aErr?.message === "too slow";
  const b = isDry(light) ? null : run(light), other = lights.find((m) => m !== light && !isDry(m)), c = b && other ? { m: other, stop: new AbortController() } : null;
  if (c) c.p = new Promise((f) => setTimeout(f, 4000)).then(() => { if (c.stop.signal.aborted) throw new Error("not needed"); return askTry(env, other, prompt, stream, c.stop); });   // the first light one hangs or has just run out → the second
  const all = [waiting && a, b, c].filter(Boolean);
  if (!all.length) return { err: "429 the free questions of today are used up", dry: true };
  try {
    const won = await within(Promise.any(all.map((x) => x.p)), b ? ASK_LAST_MS : 9000);
    if (waiting && won.model !== good) await askMark(env, "slow", good, Date.now() + 10 * 60e3);
    for (const x of all) if (x.m !== won.model) { x.p.catch(() => {}); x.stop.abort(); }
    return won;
  } catch (e) {
    for (const x of all) { x.p.catch(() => {}); x.stop.abort(); }
    const es = e.errors || [e];
    if (waiting) await askMark(env, "slow", good, Date.now() + 10 * 60e3);
    if (es.some((x) => x.dry) && lights.some((m) => m !== light && !isDry(m)) && !again) return askStream(env, prompt, stream, true);      // this light model has just run out → the other one
    return { err: es[es.length - 1].message, dry: es.some((x) => x.dry) };                      // 25 Dec: the reason is kept (Ask was down for hours and said "no information")
  }
}
// who is the question about? → spellings of the name, or [] (nobody named)
async function askWho(env, talk, q, prompt = askNamePrompt) {
  const models = env.ASK_MODELS ? env.ASK_MODELS.split(",") : env.GEMINI_FREE_KEY ? ASK_FREE : ASK_PAID, stop = new AbortController();
  try {
    const st = await askModels(env), day = pacificDay(), lite = models.filter((m) => m.includes("lite")), m = lite.find((x) => st.dry[x] !== day) || models[models.length - 1];
    const h = await within(askTry(env, m, prompt(talk, q), false, stop), 6000);
    let t = ""; for await (const p of askPieces(h)) t += p;
    return prompt === askNamePrompt ? askNames(t) : askPlaceNames(t);
  } catch (e) { stop.abort(); return []; }
}
async function* askPieces(h) {
  const piece = (d) => (d?.candidates?.[0]?.content?.parts || []).map((x) => x.text || "").join("");
  if (!h.stream) { yield piece(await h.r.json()); return; }
  const rd = h.rd || h.r.body.getReader(), dec = new TextDecoder();
  let buf = "";
  for (;;) {
    const got = h.first || await within(rd.read(), 20000).catch(() => ({ done: true }));          // stuck in the middle: finish with what is there
    h.first = null;
    if (got.done) break;
    buf += dec.decode(got.value, { stream: true });
    let i;
    while ((i = buf.indexOf("\n")) >= 0) {
      const line = buf.slice(0, i).trim(); buf = buf.slice(i + 1);
      if (line.startsWith("data:")) { try { yield piece(JSON.parse(line.slice(5))); } catch (e) { /* keep-alive */ } }
    }
  }
}
async function askQuestion(req, env, me) {
  if (!me) throw fail("sign in first", 401);
  const editor = isEditor(me, env);
  if (!ASK_PUBLIC && !editor) throw fail("not open yet", 403);
  const b = await req.json().catch(() => ({}));
  const q = String(b.q || "").replace(/[ \t]+/g, " ").trim();
  if ([...q].length < 2 || [...q].length > 1500) throw fail("please ask in 2 to 1500 characters", 400);
  const t0 = now() - 86400;
  const mine = await env.DB.prepare("SELECT COUNT(*) AS n FROM ask_log WHERE user_id = ? AND created > ?").bind(me.id, t0).first();
  if (!editor && mine.n >= ASK_PER_USER_DAY) throw fail("you have asked 20 questions today — please come back tomorrow", 429);
  const all = await env.DB.prepare("SELECT COUNT(*) AS n FROM ask_log WHERE created > ?").bind(t0).first();
  if (all.n >= ASK_ALL_DAY) throw fail("the desk is busy today — please come back tomorrow", 429);
  const km = KHMER_RX.test(q), today = new Date(Date.now() + 7 * 3600e3).toISOString().slice(0, 10);
  const hist = (Array.isArray(b.history) ? b.history : []).slice(-6).map((h) => ({ q: String(h?.q || "").slice(0, 400), a: String(h?.a || "").slice(0, 900) })).filter((h) => h.q);
  const prevQ = hist.length ? hist[hist.length - 1].q : "";
  const make = ASK_MAKE.test(q), small = askIsSmall(q);
  // a follow-up = very short, or pointing back ("it", "that", «វា», «នោះ»…); a new question stands alone (Angkor Wat ≠ visa)
  const follow = prevQ && !make && !small && ([...q].length <= 15 || /\b(it|its|that|this|there|they|them|he|she|his|her|those|these)\b|វា|នោះ|ហ្នឹង|គាត់|ពួកគេ/i.test(q));
  const findQ = follow ? `${prevQ} ${q}` : q;
  const talk = hist.length ? "Conversation so far (use it to understand follow-up questions):\n" + hist.map((h) => `Q: ${h.q}\nA: ${h.a}`).join("\n") + "\n\n" : "";
  const sorry = km ? "សូមអភ័យទោស យើងខ្ញុំមិនទាន់មានព័ត៌មានដែលបានត្រួតពិនិត្យសម្រាប់សំណួរនេះនៅឡើយទេ។ សូមសួរការិយាល័យផ្លូវការដែលពាក់ព័ន្ធ។ សំណួររបស់អ្នកត្រូវបានកត់ទុក ដើម្បីបន្ថែមចម្លើយ។"
    : "Sorry — we do not have checked information for this question yet. Please ask the official office concerned. Your question has been noted so we can add it.";
  const down = km ? "សូមអភ័យទោស ប្រព័ន្ធ AI មិនដំណើរការមួយភ្លែត។ សំណួររបស់អ្នកមិនមានបញ្ហាទេ សូមសួរម្តងទៀតបន្តិចក្រោយ។"
    : "Sorry — the AI service is not answering right now. Your question is fine; please ask again in a moment.";
  const used = km ? "សំណួរឥតគិតថ្លៃសម្រាប់ថ្ងៃនេះអស់ហើយ។ សូមត្រឡប់មកវិញក្រោយម៉ោង ៣ រសៀល (ម៉ោងនៅកម្ពុជា)។ សំណួរអំពីសេវារដ្ឋ ដូចជាទិដ្ឋាការ និងបណ្ណបើកបរ និងសំណួរអំពីខេត្ត ខណ្ឌ សង្កាត់ នៅតែមានចម្លើយ។"
    : "Today's free questions are used up. Please come back after 3 pm (Cambodia time). Questions about official services, such as visas and driving licences, and about provinces, khans and sangkats are still answered.";
  const unknown = km ? "សូមអភ័យទោស យើងខ្ញុំមិនទាន់មានប្រភពដែលអាចទុកចិត្តបានអំពីបុគ្គលនេះទេ ដូច្នេះយើងខ្ញុំមិនទាយទេ។ បើជាអ្នកស្រាវជ្រាវ ឬអ្នកនិពន្ធ សូមសរសេរឈ្មោះជាអក្សរឡាតាំង (ដូចក្នុងលិខិតឆ្លងដែន) ដើម្បីឱ្យស្វែងរកបានត្រឹមត្រូវជាងនេះ។"
    : "Sorry, we have no reliable source about this person, so we will not guess. If this is a researcher or a writer, please write the name in Latin letters, as in a passport, so the search works better.";
  const wantStream = b.stream === true;

  // one round = pick the sources of ONE path, and ask Gemini. `topics` not empty = the official-service path.
  let service = make || small ? new Set() : askTopicsOf(findQ);
  // "which papers for the new card?" after "I lost my card" is still about the lost card (its papers are different)
  if (service.has("id-card") && prevQ && askTopicsOf(prevQ).has("id-lost") && !/លើកដំបូង|ផុត|first|renew|expire/i.test(q)) service = new Set(["id-lost"]);
  const about = !service.size && isAbout(q, prevQ);                        // 27 Dec 17:57: a question about Taprom or the assistant → one checked source (askabout.js)
  let official = false, picked = [], h = null;
  const [lib, notes] = small || make ? [[], []] : await Promise.all([askLibrary(env), askNoteChunks(env)]);
  const usable = notes.concat(editor ? lib : lib.filter((c) => c.kind !== "draft"));   // drafts (not yet checked by Mak): editors only, also after Ask opens
  let switched = false, noService = false;
  // 26 Dec: a question about a real person → the name first (one small call), then only sources about that person
  // 26 Dec 12:08: places of Cambodia, who holds an office, addresses → from data, without the AI (askplaces.js)
  let names = [], fact = null, mapLink = "", noted = false, svc = null;
  // 26 Dec 22:43 (Mak: the 262 services of the halls): fee, time and validity from the table, never from the AI. A question that also touches one of
  // our prepared services (documents, steps) goes to the AI WITH the table as its first source.
  // 27 Dec 23:20 (Mak: agreed focus): no forecasts of prices or the economy; official short numbers. Both without the AI (askfocus.js)
  if (!small && !make && !about) {
    const pdata = (await askPlacesData(env)) || { P: [], D: [], C: [] };
    fact = askForecast(q, lib, km) || (/ពេទ្យ|សុខភាព|សង្គ្រោះ|ព្យាបាល|គ្លីនិក|សុខាភិបាល|ប\.? ?ស\.? ?ស|hospital|health|ambulance|clinic|nssf/i.test(q) ? askCare(await askHealthData(env), pdata, q, prevQ && askPlace(pdata, prevQ) && [...q].length < 60 ? prevQ : "", km) : null) || askHotline(q, km, !!askPlace(pdata, q));
    if (fact) { service = new Set(); noted = true; }
  }
  if (!fact && !small && !make && !about) {
    const [sd, pd] = await Promise.all([askServicesData(env), askPlacesData(env)]);
    svc = askServices(sd, q, findQ, km, pd && askPlace(pd, findQ));
    const again = svc && hist.length && String(hist[hist.length - 1].a || "").replace(/\s+/g, "").startsWith(svc.fact.text.replace(/ ?\[\d\]/g, "").replace(/\s+/g, "").slice(0, 60));
    if (svc?.strong && !again && (!service.size || (svc.money && !svc.docs)) && !askPick(notes, findQ, new Set()).length) { fact = svc.fact; service = new Set(); }
    if (svc && !svc.chunk) svc = null;
  }
  if (!fact && !small && !make && !about && !service.size) {
    const data = await askPlacesData(env), prevs = hist.slice(-3).map((x) => x.q).reverse();
    fact = askFacts(data, q, follow || /នោះ|នេះ|ប៉ុស្ត|ប៉ុស្ដ|ផែនទី|សាលា|\b(it|there|that)\b/i.test(q) ? prevs.find((x) => askPlace(data || { P: [], D: [], C: [] }, x)) || "" : "", km);
    if (!fact && !noted && ASK_WHERE.test(q) && !ASK_PERSON.test(q) && !ASK_OFFICIAL.test(q)) {
      const places = await askWho(env, talk, q, askPlaceNamePrompt), hit = places.length ? await askOsm(env, places) : null;
      if (hit) fact = askOsmFact(hit, km);
      else if (places.length) mapLink = "https://www.google.com/maps/search/?api=1&query=" + encodeURIComponent(places[0] + ", Cambodia");
    }
    // Mak's own checked answer beats "not confirmed" (a khan governor, a phone number…): it must name the same place
    if (fact?.none) {
      const pl = data && askPlace(data, q), nm = pl ? (pl.lv === "C" ? [pl.x[1], pl.x[2]] : [pl.x.km, pl.x.en]) : [];
      if (askPick(notes, findQ, new Set()).some((n) => !nm.length || nm.some((w) => n.text.replace(/\s/g, "").toLowerCase().includes(w.replace(/\s/g, "").toLowerCase())))) { mapLink = fact.map || ""; fact = null; noted = true; }
    }
    // the same card was just given: he wants something else → let the assistant read the conversation (the map button stays)
    if (fact && hist.length && String(hist[hist.length - 1].a || "").replace(/\s+/g, "").startsWith(fact.text.replace(/\s+/g, "").slice(0, 60))) {
      if (fact.map && /ផែនទី|\bmap\b/i.test(q) && [...q].length < 100) {
        const nm = fact.text.split("\n")[0];
        fact = { text: km ? `នេះជាផែនទីទៅ${nm}។ សូមចុច «បើកផែនទី» ខាងក្រោម។` : `Here is the map to ${nm}: press “Open the map” below.`, sources: [], map: fact.map, chat: true };
      } else { mapLink = fact.map || ""; fact = null; noted = true; }
    }
    if (fact?.map) mapLink = fact.map;
  }
  if (!fact && !noted && !small && !make && !about && !service.size && (ASK_PERSON.test(q) || (prevQ && (follow || [...q].length < 60) && hist.slice(-3).some((x) => ASK_PERSON.test(x.q)) && !ASK_NEWS.test(q)))) {
    names = km ? askKnownPeople(usable, q) : [];
    const before = !names.length && km && prevQ ? askKnownPeople(usable, hist.slice(-3).map((x) => x.q).join(" ")) : [];
    if (before.length && follow) names = before;
    if (!names.length) { names = await askWho(env, talk, q); const same = askSamePerson(before, names); if (same.length) names = same; }
  }
  // 26 Dec 14:36 (Mak: yes): the web, only when our own data and checked answers have nothing, never for official matters (askweb.js)
  const webFact = fact?.office && env.TAVILY_API_KEY ? fact : null;                                          // "not confirmed" → look at this year's news first
  let webAsk = !!env.TAVILY_API_KEY && !small && !make && !about && !names.length && !service.size && (!fact || !!webFact) && !(ASK_OFFICIAL.test(findQ) && !webFact), webWords = "", webPages = null;
  if (webFact) { webWords = findQ; fact = null; }
  else if (webAsk && !noted && WEB_FRESH.test(q) && !ASK_NEWS.test(q)) webWords = findQ;
  const round = async () => {
    if (webWords && webAsk) {
      webAsk = false;                                                                                        // one search for one question
      webPages = await askWeb(env, webWords, webRange(webWords + " " + q, !!webFact));
      if (webFact && !webPages?.length) fact = webFact;
    }
    if (fact) { official = false; picked = fact.sources; h = { fixed: fact.text, mode: fact.chat ? "chat" : fact.none ? "none" : "sourced", next: fact.next }; return; }
    official = service.size > 0 || (!make && !small && !about && ASK_OFFICIAL.test(findQ));
    if (names.length) {
      picked = await askPeople(env, names, `${prevQ} ${q}`, km, usable, askPick(notes, findQ, new Set()), (n, exact) => askWiki(env, n, /[\u1780-\u17ff]/.test(n), exact));
      h = !picked.length ? { fixed: unknown } : askKey(env) ? await askStream(env, askPersonPrompt({ km, picked, talk, q, today, srcText, format: FORMAT }), wantStream) : { err: "no key" };
      return;
    }
    if (service.size) picked = [...(svc ? [svc.chunk] : []), ...askPick(usable, findQ, service)].slice(0, 5);
    else if (about) picked = [aboutChunk(km, q), ...(make ? [] : askPick(notes, findQ, service).slice(0, 2))];
    else if (small || make) picked = [];
    else {
      const wiki = webFact ? [] : await askWiki(env, findQ, km);
      const news = ASK_NEWS.test(q) ? lib.filter((c) => c.kind === "news").sort((x, y) => (x.at < y.at ? 1 : -1)).slice(0, 5) : [];
      picked = webPages?.length ? [...askPick(notes, findQ, service).slice(0, 1), ...webPages, ...(webFact ? [] : wiki.slice(0, 1))]
        : [...(svc ? [svc.chunk] : []), ...news, ...askPick(usable, findQ, service).filter((c) => !news.includes(c)), ...(isTemple(q) ? [templeChunk] : wiki.slice(0, 2))].slice(0, 6);
    }
    h = askKey(env) ? await askStream(env, askPrompt({ km, about: about ? ABOUT_RULES : "", service: service.size > 0, official, picked, talk, q, today, noService: noService || about, web: webAsk && !webPages && !official, webNote: webPages?.length ? webRules(today, !!webFact) : webPages || (webWords && !webAsk && !webFact) ? webNothing : "" }), wantStream) : { err: "no key" };
  };
  let again = 0;
  await round();

  // citations: the first source cited becomes [1], the next new one [2]… — the same numbers as the list the reader sees
  const order = [];
  const renum = (txt, keep) => askCites(txt).replace(/\[(\d+(?:\s*[,،]\s*\d+)*)\]/g, (m0, list) => {
    if (!keep) return "";
    const ns = [];
    for (const x of list.split(/\s*[,،]\s*/)) {
      const c = picked[+x - 1];
      if (!c) continue;
      let i = order.findIndex((o) => o.url === c.url);
      if (i < 0) { order.push(c); i = order.length - 1; }
      if (!ns.includes(i + 1)) ns.push(i + 1);
    }
    return ns.length ? `[${ns.join(", ")}]` : "";
  });
  const MODE = /MODE:\s*(sourced|general|none|refused|chat|service|web)/i, tidy = (x) => x.replace(/\*\*/g, "");
  let full = "", sent = 0, emitted = "";
  // the assistant says "this is an official service" → the same question again, with that service's sources only
  const switchTo = () => {
    const wb = !service.size && /MODE:\s*web:?([^\n]*)\n/i.exec(full + (h.over ? "\n" : ""));                   // the assistant asks for a look at the web
    if (wb && !webPages && !switched) { switched = noService = true; webWords = wb[1].replace(/[<>"«»]/g, " ").trim() || findQ; if (!webAsk) webWords = ""; return true; }
    const m = !service.size && /MODE:\s*service:?\s*([a-z-]+)[^a-z-]/i.exec(full + "\n"), k = m && m[1].toLowerCase();
    if (!m || !/\n/.test(full.slice(full.search(MODE)) + (h.over ? "\n" : ""))) return false;
    switched = true;
    if (!Object.hasOwn(ASK_TOPICS, k)) {                                       // "service:none", "service:history": not one of ours → a general answer
      if (!h.over || noService || (full.split(/ANSWER:\s*/)[1] || "").trim().length > 20) return false;
      return (noService = true);
    }
    service = new Set([k]); return true;
  };
  // the light model sometimes stops in the middle of a sentence: ask once more
  // …or puts Thai, Lao or Burmese letters into a Khmer word: the same (unless the person asked for those languages)
  const ODD = /[\u0590-\u0eff\u1000-\u13ff\uac00-\ud7af]/, FOREIGN = names.length ? ODD : /[\u0590-\u0eff\u1000-\u13ff\uac00-\ud7af\u0400-\u04ff\u01a0-\u01b0\u1ea0-\u1ef9\u3040-\u30ff\u4e00-\u9fff]|[\u1780-\u17d3][a-z]/, cutOff = () => (!h.err && !h.fixed && again < 2 && !(full.split(/ANSWER:\s*/)[1] || "").trim() && !/^\s*MODE:\s*(none|refused)/i.test(full) ? (noService = true, !!++again) : false)      // 26 Dec: an empty answer (twice in Mak's test) → asked again
    || !again && !h.err && !h.fixed && ((!/\n\s*NEXT/.test(full) && !/[។៕.!?)\]»"”:]\s*$/.test(full.trim()))
    || (km && FOREIGN.test(full.split(/\n\s*NEXT/)[0]) && !FOREIGN.test(q) && !/ថៃ|ឡាវ|ភូមា|មីយ៉ាន់ម៉ា|ចិន|ជប៉ុន|វៀតណាម|រុស្ស/.test(findQ))) && !!++again;
  const read = async (onPiece) => {
    if (h.fixed) { full = `MODE: ${h.mode || "none"}\nANSWER:\n${h.fixed}\nNEXT:\n${(h.next || []).map((x) => "- " + x).join("\n")}`; return; }
    if (h.err) return;
    for await (const p of askPieces(h)) { full += p; if (switchTo()) return "again"; if (onPiece) await onPiece(); }
    h.over = true; return switchTo() ? "again" : "";
  };
  const finish = async () => {
    let mode = (MODE.exec(full)?.[1] || "").toLowerCase(), ans = (full.split(/ANSWER:\s*/)[1] || "").split(/\n\s*NEXT:/)[0].trim();
    const next = ((full.split(/\n\s*NEXT:/)[1] || "").match(/^\s*[-•*]\s*(.+)$/gm) || []).map((x) => tidy(x.replace(/^\s*[-•*]\s*/, "")).trim()).filter((x) => x.length > 3 && x.length < 140 && !(km && FOREIGN.test(x))).slice(0, 3);
    const failed = !!h.err || !ans;
    order.length = 0;
    ans = tidy(renum(ans, mode === "sourced")).replace(/[ \t]+([.។,])/g, "$1").trim().slice(0, 5000);
    if (km && ODD.test(ans) && !ODD.test(q)) ans = khmerLetters(ans);
    // 26 Dec 22:43: still letters of another script after the second try (Malayalam in a Khmer closing line): that line goes, the rest stays
    if (km && ODD.test(ans) && !ODD.test(q) && !/ថៃ|ឡាវ|ភូមា|មីយ៉ាន់ម៉ា|កូរ៉េ|អារ៉ាប់|ឥណ្ឌា|សំស្ក្រឹត|បាលី/.test(findQ)) { const L = ans.split("\n").filter((x) => !ODD.test(x)).join("\n").trim(); if (L.length > 60) ans = L; }
    // 27 Dec 17:57: a single stray word ("כתובת") in an answer of one line: the word goes
    if (km && ODD.test(ans) && !ODD.test(q) && !/ថៃ|ឡាវ|ភូមា|មីយ៉ាន់ម៉ា|កូរ៉េ|អារ៉ាប់|ហេប្រឺ|ឥណ្ឌា|សំស្ក្រឹត|បាលី/.test(findQ)) ans = ans.replace(/[\u0590-\u0eff\u1000-\u13ff\uac00-\ud7af]+ ?/g, "");
    if (km) ans = ans.replace(/ ?。/g, "។");
    ans = km && !make ? tidyKhmer(ans) : oneCite(ans);                          // 27 Dec 23:20: "[1], [1]", English words, empty lines of the list
    if (km && about && /និពន្ធនាយក|បណ្ណាធិការ/.test(ans) && !/\bMak\b/.test(ans)) ans = ans.split(/(?<=។)/).filter((x) => !/និពន្ធនាយក|បណ្ណាធិការ/.test(x)).join("").trim() || sorry;   // a changed name of the editor is never shown
    let covered = mode === "sourced" && order.length > 0;
    if (covered && service.size) ans = keepChecked(ans, order, km);
    if (covered && order.some((c) => c.kind === "web")) ans = webTidy(ans, picked, today);
    if ((mode === "sourced" && !covered) || (mode === "general" && service.size)) mode = service.size ? "none" : "general";
    // Mak, 22 Dec: no guessed fees or fines in official matters — an amount of money without a source is not shown
    if (official && !covered && mode !== "refused" && /[$៛]|\b(usd|khr|riels?|dollars?)\b|រៀល|ដុល្លារ/i.test(ans)) { mode = "none"; ans = sorry; }
    // the assistant took an everyday question for a service: its answer is a general one
    if (switched && mode === "none" && ans !== sorry) mode = "general";
    if (mode === "chat" && !small && !make && !fact?.chat && !/[\d០-៩]/.test(q)) mode = "general";              // 26 Dec: an invented fact was shown without its label
    if (webFact && !covered && !failed) { ans = webFact.text; mode = "none"; order.length = 0; }                // the web had no name either: "not confirmed", never a guess
    if ((!mode || mode === "service" || mode === "web") && ans) mode = service.size ? "none" : "general";
    // AI not available, but this service has a prepared or checked answer: show it as it is — free and instant
    const ready = failed && service.size ? picked.find((c) => ["note", "draft"].includes(c.kind) && KHMER_RX.test(c.name) === km) : null;
    if (ready) { ans = ready.text.trim(); order.push(ready); covered = true; mode = "sourced"; }
    else if (failed) { ans = h.dry ? used : down; mode = "error"; covered = false; }
    const general = mode === "general", sources = covered ? order.map((c) => ({ name: c.name, url: c.url, checked: c.checked, kind: c.kind, level: c.level })) : [];
    await env.DB.prepare("INSERT INTO ask_log (user_id, q, lang, covered, sources, created) VALUES (?, ?, ?, ?, ?, ?)")
      .bind(me.id, q.slice(0, 500), km ? "km" : "en", covered || mode === "chat" ? 1 : 0, JSON.stringify(mode === "error" ? ["error", h.err || "empty"] : general ? ["general"] : mode === "chat" ? ["chat"] : sources.map((x) => x.url)), now()).run();
    return { answer: ans, covered, general, chat: mode === "chat", web: sources.some((x) => x.kind === "web"), pages: editor && webPages ? webPages.length : undefined, refused: mode === "refused", failed: mode === "error", map: mapLink, model: editor ? h.model || "" : undefined, sources, next: mode === "refused" || failed ? [] : next,
      left: editor ? null : ASK_PER_USER_DAY - mine.n - 1 };
  };
  if (!wantStream) {
    if ((await read()) === "again") { full = ""; await round(); await read(); }
    while (cutOff()) { full = ""; await round(); await read(); }
    return json(await finish());
  }
  // stream: "data: {"t": text}" while the answer is written, then "data: {"done": true, …}" with sources and next questions
  const ts = new TransformStream(), w = ts.writable.getWriter(), enc = new TextEncoder();
  const send = (o) => w.write(enc.encode(`data: ${JSON.stringify(o)}\n\n`));
  const show = async () => {
    const md = MODE.exec(full);
    if (!md || !/ANSWER:\s*/.test(full)) return;
    const mode = md[1].toLowerCase();
    if (official && mode !== "sourced") return;                               // checked at the end (no guessed amounts)
    let body = full.split(/ANSWER:\s*/)[1];
    const cut = body.search(/\n\s*N(E(X(T:?)?)?)?$|\n\s*NEXT:/);               // stop before NEXT (also a NEXT still being written)
    if (cut >= 0) body = body.slice(0, cut);
    const open = body.lastIndexOf("["), close = body.lastIndexOf("]");
    if (open > close && body.length - open < 12) body = body.slice(0, open);     // wait for "[12]" to be complete
    body = body.replace(/\*$/, "");
    if (body.length <= sent) return;
    order.length = 0;
    const shown = tidy(renum(body, mode === "sourced"));
    if (shown.startsWith(emitted)) { const add = shown.slice(emitted.length); if (add) await send({ t: add }); }
    else await send({ reset: shown });
    emitted = shown; sent = body.length;
  };
  (async () => {
    try {
      if ((await read(show)) === "again") { full = ""; sent = 0; await round(); await read(show); }
      while (cutOff()) { full = ""; sent = 0; await round(); await read(show); }
      await send({ done: true, ...(await finish()) });
    } catch (e) {
      console.log("ask stream", e);
      try { await send({ done: true, answer: down, covered: false, general: false, failed: true, sources: [], next: [] }); } catch (x) { /* closed */ }
    }
    try { await w.close(); } catch (e) { /* closed */ }
  })();
  return new Response(ts.readable, { headers: { "Content-Type": "text/event-stream; charset=utf-8", "Cache-Control": "no-cache" } });
}
// 25 Dec: is Ask able to answer right now? One tiny Gemini call, at most every 5 minutes; no question, no personal data.
let ASKOK = null;
async function askHealth(env) {
  if (!ASKOK || Date.now() - ASKOK.at > 5 * 60e3) {
    ASKOK = { at: Date.now(), ok: false };
    const h = askKey(env) ? await askStream(env, "Reply with the word ok.", false) : { err: "no key" };
    ASKOK.ok = !h.err; ASKOK.why = h.err || ""; ASKOK.model = h.model || "";
    if (!h.err) await h.r.text();
  }
  return json({ ok: ASKOK.ok, why: ASKOK.why, free: !!env.GEMINI_FREE_KEY, web: env.TAVILY_API_KEY ? { pages: ((await askWeb(env, "ម៉ោងបើកមន្ទីរពេទ្យកាល់ម៉ែត", "")) || []).length, today: await webUsed(env), limit: WEB_DAY } : null, model: ASKOK.model, seconds_ago: Math.round((Date.now() - ASKOK.at) / 1000) });
}
async function askLog(env, me) {                         // the editor: recent questions, the unanswered ones first
  if (!isEditor(me, env)) throw fail("editors only", 403);
  const { results } = await env.DB.prepare("SELECT id, q, lang, covered, sources = '[\"general\"]' AS general, created FROM ask_log ORDER BY covered ASC, id DESC LIMIT 100").all();
  const day = await env.DB.prepare("SELECT COUNT(*) AS n FROM ask_log WHERE created > ?").bind(now() - 86400).first();
  return json({ questions: results, today: day.n, limit_day: ASK_ALL_DAY });
}
